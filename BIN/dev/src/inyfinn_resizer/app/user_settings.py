"""Persystencja ustawień użytkownika (QSettings)."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QSettings

from dataclasses import replace

from inyfinn_resizer.core.job import BatchSettings
from inyfinn_resizer.core.size_presets import PRESET_ORIGINAL, PRESET_LONG_1200, PRESET_SHORT_1200, PRESET_BOX_1200, apply_size_preset
from inyfinn_resizer.core.presets import settings_to_dict

if TYPE_CHECKING:
    from inyfinn_resizer.app.main_window import MainWindow


def _settings() -> QSettings:
    return QSettings("Inyfinn", "PhotoResizer")


# 2.6.1: wygląd = dwa niezależne wybory, zapisywane osobno.
THEME_MODE_KEY = "ui/theme_mode"  # jasny / ciemny (suwak słońce-księżyc)
THEME_STYLE_KEY = "ui/theme_style"  # zielen / krem (Narzędzia → Styl kolorów)
# Klucz motywu do 2.6.0 — czytany tylko przy migracji.
LEGACY_THEME_KEY = "ui/theme"
# Jednorazowa migracja do stylu + trybu. Zachowuje to, co user widzi dziś:
# „dark” / „dobra-kaloria-ciemny” → zieleń + ciemny, „dobra-kaloria” (krem, 2.6.0) → krem + jasny,
# „dobra-kaloria-krem” → krem + ciemny, brak / „light” / cokolwiek innego → domyślnie zieleń + jasny.
THEME_MIGRATION_KEY = "ui/theme_migrated_dk3"
_OBSOLETE_THEME_KEYS = (
    LEGACY_THEME_KEY,
    "ui/theme_last_light",
    "ui/theme_migrated_dobra_kaloria",
    "ui/theme_migrated_dk2",
)


def load_theme() -> str:
    """Id motywu (dobra-kaloria-<styl>-<tryb>) z zapisanego stylu i trybu."""
    from inyfinn_resizer.app.themes import (
        DEFAULT_MODE,
        DEFAULT_STYLE,
        MODES,
        STYLES,
        resolve_theme,
        split_theme,
        theme_id,
    )

    s = _settings()
    migrated = str(s.value(THEME_MIGRATION_KEY, "false")).lower() in ("1", "true")
    if not migrated:
        legacy = s.value(LEGACY_THEME_KEY, None)
        style, mode = split_theme(resolve_theme(legacy))
        for key in _OBSOLETE_THEME_KEYS:
            s.remove(key)
        s.setValue(THEME_STYLE_KEY, style)
        s.setValue(THEME_MODE_KEY, mode)
        s.setValue(THEME_MIGRATION_KEY, True)
    style = s.value(THEME_STYLE_KEY, DEFAULT_STYLE)
    mode = s.value(THEME_MODE_KEY, DEFAULT_MODE)
    if style not in STYLES:
        style = DEFAULT_STYLE
    if mode not in MODES:
        mode = DEFAULT_MODE
    return theme_id(style, mode)


def save_theme(theme: str) -> None:
    from inyfinn_resizer.app.themes import split_theme

    style, mode = split_theme(theme)
    s = _settings()
    s.setValue(THEME_STYLE_KEY, style)
    s.setValue(THEME_MODE_KEY, mode)


def save_results_table_header(header) -> None:
    _settings().setValue("ui/results_table_header", header.saveState())


def restore_results_table_header(header) -> bool:
    raw = _settings().value("ui/results_table_header")
    if raw is None:
        return False
    try:
        return bool(header.restoreState(raw))
    except (TypeError, ValueError):
        return False


def save_results_dialog_geometry(dialog) -> None:
    _settings().setValue("ui/results_dialog_size", [dialog.width(), dialog.height()])


def restore_results_dialog_geometry(dialog) -> bool:
    raw = _settings().value("ui/results_dialog_size")
    if not raw:
        return False
    try:
        w, h = int(raw[0]), int(raw[1])
        dialog.resize(max(w, 400), max(h, 300))
        return True
    except (TypeError, ValueError, IndexError):
        return False


def _window_size_key(mode: str) -> str:
    return f"ui/window_size_{'advanced' if mode == 'advanced' else 'simple'}"


def save_window_size(mode: str, width: int, height: int) -> None:
    """Rozmiar obszaru klienta okna wybrany ręcznie przez usera (osobno dla trybu prostego i zaawansowanego)."""
    _settings().setValue(_window_size_key(mode), [int(width), int(height)])


def load_window_size(mode: str):
    """Zapisany rozmiar klienta jako QSize albo None. Czy mieści się w ekranie, rozstrzyga ``window_fit``."""
    from PySide6.QtCore import QSize

    raw = _settings().value(_window_size_key(mode))
    try:
        w, h = int(raw[0]), int(raw[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    if w < 200 or h < 200:
        return None
    return QSize(w, h)


COLLAPSED_SECTIONS_KEY = "ui/collapsed_sections"


def load_collapsed_sections() -> set[str]:
    """Klucze kart sekcji zwiniętych w trybie zaawansowanym (2.6.7). Brak wpisu = wszystkie rozwinięte."""
    raw = _settings().value(COLLAPSED_SECTIONS_KEY, [])
    if raw is None:
        return set()
    if isinstance(raw, str):  # QSettings (INI) zwraca jeden element jako zwykły napis, pustą listę jako ""
        raw = [raw]
    try:
        return {str(k) for k in raw if str(k)}
    except TypeError:
        return set()


def save_collapsed_sections(keys) -> None:
    _settings().setValue(COLLAPSED_SECTIONS_KEY, sorted(str(k) for k in keys))


def save_geometry(window: MainWindow) -> None:
    s = _settings()
    if splitter := window._main_splitter:
        s.setValue("ui/splitter", splitter.sizes())
    window.save_manual_window_size()


def restore_geometry(window: MainWindow) -> bool:
    """Zapamiętany podział lewej i prawej kolumny. Rozmiar okna dobiera osobno ``MainWindow._fit_window``.

    Zwraca, czy podział był zapisany — to NIE wyłącza dopasowania okna do ekranu (do 2.6.4 wyłączało:
    po pierwszym uruchomieniu okno zawsze miało 1280×920, niezależnie od ekranu).
    """
    from inyfinn_resizer.app.main_window import RIGHT_PANEL_ABS_MIN_WIDTH

    sizes = _settings().value("ui/splitter")
    window._saved_splitter = None
    if sizes:
        try:
            parsed = [int(x) for x in sizes]
        except (TypeError, ValueError):
            parsed = []
        # Prawa kolumna węższa niż minimum albo nie dwie liczby = zapis nieprawidłowy → podział domyślny.
        if len(parsed) == 2 and parsed[0] > 0 and parsed[1] >= RIGHT_PANEL_ABS_MIN_WIDTH:
            window._saved_splitter = parsed
    return bool(sizes)


def snapshot_from_window(window: MainWindow) -> dict[str, Any]:
    fmt = window.format_combo.first_selected()
    window._format_opts.quality = window.quality_slider.value()
    window._format_opts.png_max_colors = window.png_colors_slider.value()
    window._format_opts.png_colors_auto = window.png_colors_auto_cb.isChecked()
    window._resize = replace(
        window._resize,
        scale_percent=float(window.scale_slider.value()),
        min_longest_enabled=window.min_longest_cb.isChecked(),
        min_longest_px=window._min_longest_px_value(),
    )
    data = settings_to_dict(
        fmt,
        window._format_opts,
        window._resize,
        window._transforms,
        window._metadata,
        window._rename,
        window._batch,
    )
    data["ui"] = {
        "theme": window._theme,
        "output_dir": window.output_dir_edit.text(),
        "output_enabled": window.output_enabled_cb.isChecked(),
        "segregate": window.segregate_cb.isChecked(),
        "wiz_sequence": window.wiz_sequence_cb.isChecked(),
        "size_preset": window._current_size_preset_id(),
        "preserve_structure": window.preserve_cb.isChecked(),
        "keep_dates": window.keep_dates_cb.isChecked(),
        "overwrite_ask": window.overwrite_cb.isChecked(),
        "parallel": window.parallel_cb.isChecked(),
        "preview": window.preview_cb.isChecked(),
        "sort_mode": window.sort_combo.currentIndex(),
        "formats": window.format_combo.selected_formats(),
        "remove_background": window.remove_bg_cb.isChecked(),
        "bg_model": window.bg_model_combo.currentData() or "birefnet-general",
        "custom_format": window.custom_format_cb.isChecked(),
        "custom_format_w": window._custom_format_w(),
        "custom_format_h": window._custom_format_h(),
        "crop_anchor": window.crop_anchor_picker.value(),
        "ui_mode": getattr(window, "_ui_mode", "simple"),
    }
    return data


def restore_to_window(window: MainWindow, data: dict[str, Any]) -> None:
    from inyfinn_resizer.core.presets import apply_preset

    applied = apply_preset(data)
    window._format_opts = applied["format_opts"]
    window._resize = applied["resize"]
    window._transforms = applied["transforms"]
    window._metadata = applied["metadata"]
    window._rename = applied["rename"]
    batch = data.get("batch") or {}
    if batch:
        window._batch = BatchSettings(**{k: v for k, v in batch.items() if hasattr(BatchSettings, k)})

    ui = data.get("ui") or {}
    window._programmatic_settings = True
    try:
        window.quality_slider.setValue(window._format_opts.quality)
        window.quality_label.setText(str(window._format_opts.quality))
        window.png_colors_auto_cb.setChecked(window._format_opts.png_colors_auto)
        window.png_colors_slider.setValue(window._format_opts.png_max_colors)
        window.png_colors_slider.setEnabled(not window._format_opts.png_colors_auto)
        window.png_colors_label.setText(
            window._format_color_count_label(window._format_opts.png_max_colors)
        )
        window.scale_slider.setValue(int(round(window._resize.scale_percent)))
        window.scale_label.setText(f"{int(round(window._resize.scale_percent))}%")
        window.min_longest_cb.setChecked(window._resize.min_longest_enabled)
        window.min_longest_edit.setText(str(window._resize.min_longest_px))
        if "output_enabled" in ui:
            window.output_enabled_cb.setChecked(bool(ui["output_enabled"]))
        window._on_output_enabled_toggled(window.output_enabled_cb.isChecked())
        fmts = ui.get("formats") or [applied["output_format"]]
        window.format_combo.set_selected(fmts)
        if "output_dir" in ui:
            window.output_dir_edit.setText(ui["output_dir"])
        if "segregate" in ui:
            window.segregate_cb.setChecked(bool(ui["segregate"]))
        if "wiz_sequence" in ui:
            window.wiz_sequence_cb.setChecked(bool(ui["wiz_sequence"]))
        if "size_preset" in ui:
            sp = ui["size_preset"]
            if isinstance(sp, str):
                pid = sp
            else:
                pid = {
                    0: PRESET_ORIGINAL,
                    1: PRESET_LONG_1200,
                    2: PRESET_SHORT_1200,
                    3: PRESET_SHORT_1200,
                    4: PRESET_BOX_1200,
                }.get(int(sp), PRESET_ORIGINAL)
            window._reload_size_combo(select_id=pid)
            payload = window._custom_preset_payloads.get(pid)
            window._resize, window._transforms = apply_size_preset(pid, custom_payload=payload)
            window._last_size_preset_id = pid
        if "preserve_structure" in ui:
            window.preserve_cb.setChecked(bool(ui["preserve_structure"]))
        if "keep_dates" in ui:
            window.keep_dates_cb.setChecked(bool(ui["keep_dates"]))
        if "overwrite_ask" in ui:
            window.overwrite_cb.setChecked(bool(ui["overwrite_ask"]))
        if "parallel" in ui:
            window.parallel_cb.setChecked(bool(ui["parallel"]))
        if "preview" in ui:
            window.preview_cb.setChecked(bool(ui["preview"]))
        if "sort_mode" in ui:
            window.sort_combo.setCurrentIndex(int(ui["sort_mode"]))
        if "remove_background" in ui:
            window._transforms.remove_background = bool(ui["remove_background"])
        if "bg_model" in ui:
            window._transforms.bg_model = str(ui["bg_model"])
        if "custom_format" in ui:
            window.custom_format_cb.setChecked(bool(ui["custom_format"]))
        if "custom_format_w" in ui:
            window.custom_w_edit.setText(str(int(ui["custom_format_w"])))
        if "custom_format_h" in ui:
            window.custom_h_edit.setText(str(int(ui["custom_format_h"])))
        if "crop_anchor" in ui:
            window.crop_anchor_picker.set_value(str(ui["crop_anchor"]))
        window._sync_remove_bg_ui()
        window._sync_dimensions_ui()
        window._update_palette_controls_visibility()
    finally:
        window._programmatic_settings = False
    window._update_advanced_summary()
    if window._format_opts.png_colors_auto:
        window._sync_png_colors_from_quality()
    mode = ui.get("ui_mode")
    if mode in ("simple", "advanced") and hasattr(window, "_set_ui_mode"):
        window._set_ui_mode(mode, mark_dirty=False)


def save_session(window: MainWindow) -> None:
    s = _settings()
    s.setValue("session", snapshot_from_window(window))


KEEP_METADATA_MIGRATION_KEY = "migrations/keep_metadata_off_2613"


def migrate_keep_metadata_off() -> bool:
    """Jednorazowo (2.6.13): zapisane ustawienia i automatyczne profile dostają keep_metadata=false.

    Do 2.6.12 domyślnie zostawały dane zdjęcia, więc w starych zapisach jest ``true`` bez wyboru użytkownika.
    Flaga w QSettings: później zmiana w oknie Ustawienia rozszerzenia zostaje. Zwraca True, gdy migracja ruszyła.
    """
    s = _settings()
    if str(s.value(KEEP_METADATA_MIGRATION_KEY, "false")).lower() in ("1", "true"):
        return False
    raw = s.value("session")
    if isinstance(raw, dict) and isinstance(raw.get("format_opts"), dict):
        raw["format_opts"]["keep_metadata"] = False
        s.setValue("session", raw)
    try:
        import json

        from inyfinn_resizer.core.presets import auto_profiles_dir, save_preset

        for path in auto_profiles_dir().glob("auto-*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data.get("format_opts"), dict):
                    data["format_opts"]["keep_metadata"] = False
                    save_preset(path, data)
            except (OSError, ValueError, AttributeError):
                continue
    except Exception:
        pass
    s.setValue(KEEP_METADATA_MIGRATION_KEY, True)
    return True


def load_session(window: MainWindow) -> bool:
    migrate_keep_metadata_off()
    raw = _settings().value("session")
    if not raw:
        return False
    if isinstance(raw, dict):
        restore_to_window(window, raw)
        return True
    return False


def persist_all(window: MainWindow) -> None:
    save_geometry(window)
    save_session(window)
    save_theme(window._theme)


def load_update_auto_check() -> bool:
    val = _settings().value("update/auto_check", True)
    if val is False:
        return False
    if isinstance(val, str) and val.lower() in ("0", "false", "no"):
        return False
    return True


def save_update_auto_check(enabled: bool) -> None:
    _settings().setValue("update/auto_check", enabled)


def load_last_update_check() -> float:
    raw = _settings().value("update/last_check", 0)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def save_last_update_check(timestamp: float) -> None:
    _settings().setValue("update/last_check", timestamp)


def should_check_for_updates() -> bool:
    if not load_update_auto_check():
        return False
    from inyfinn_resizer.utils.update_config import CHECK_INTERVAL_SEC

    elapsed = time.time() - load_last_update_check()
    return elapsed >= CHECK_INTERVAL_SEC
