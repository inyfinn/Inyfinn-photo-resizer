"""Główne okno — układ FastStone, siatka wierszy/kolumn."""

from __future__ import annotations

from dataclasses import replace

import os
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QMargins, QPoint, QRect, QStandardPaths, Qt, QThread, QTimer, QSize
from PySide6.QtGui import QActionGroup, QCursor, QGuiApplication, QIcon, QIntValidator, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMenuBar,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from inyfinn_resizer.app.dialogs.message_boxes import (
    ask_confirm_delete,
    ask_yes_no,
    show_about,
    show_critical,
    show_info,
    show_warning,
)

from inyfinn_resizer import __version__
from inyfinn_resizer.app.dialogs.custom_size_preset import CustomSizePresetDialog
from inyfinn_resizer.app.dialogs.format_settings import FormatSettingsDialog
from inyfinn_resizer.app.changelog import show_changelog
from inyfinn_resizer.app.dialogs.help_guide import show_help_guide
from inyfinn_resizer.app.dialogs.simple_save_dialog import ask_save_conflict
from inyfinn_resizer.app.save_conflicts import (
    OVERWRITE,
    SUFFIX,
    advanced_save_info,
    conflicting_indices,
    same_as_source,
    simple_save_info,
    with_suffix_names,
)
from inyfinn_resizer.app.update_manager import UpdateManager
from inyfinn_resizer.app.widgets.update_status_bar import UpdateStatusBar
from inyfinn_resizer.app.dialogs.rename_dialog import RenameDialog
from inyfinn_resizer.app.i18n_tooltips import FORMAT_EXTENSION_TIPS, UI_TOOLTIPS
from inyfinn_resizer.app.dialogs.results_dialog import ResultsDialog, WizResultsDialog
from inyfinn_resizer.core.wiz_sequence import discover_wiz_folders
from inyfinn_resizer.app.widgets.conversion_overlay import ConversionOverlay
from inyfinn_resizer.app.widgets.progress_simulator import FileProgressSimulator
from inyfinn_resizer.app.widgets.form_grid import ActionRow, FormGrid
from inyfinn_resizer.app.widgets.pills import FormatPills, PillGroup
from inyfinn_resizer.app.widgets.section_card import SectionCard
from inyfinn_resizer.app.widgets.input_file_tree import InputFileTree
from inyfinn_resizer.app.themes import (
    MODE_DARK,
    MODE_LABELS,
    MODE_LIGHT,
    MODES,
    STYLE_LABELS,
    STYLES,
    is_dark_theme,
    split_theme,
    theme_id,
)
from inyfinn_resizer.app.widgets.startup_splash import pulse as _splash_pulse
from inyfinn_resizer.app.widgets.theme_toggle import ThemeToggle
from inyfinn_resizer.app.widgets.removable_items import install_remove_support
from inyfinn_resizer.utils.reveal import reveal_in_explorer
from inyfinn_resizer.app.widgets.layout_helpers import (
    ACTION_H,
    BTN_H,
    CARD_GAP,
    CONTROL_H,
    COMPACT_LABEL_W,
    LIST_MIN_H,
    LIST_MIN_H_TIGHT,
    TILE_PADDING,
    TILE_PADDING_TOP,
    apply_tile_density,
    browse_button,
    apply_button_icon,
    refresh_themed_icons,
    set_themed_icon,
    mark_large,
    mark_quiet,
    field_label,
    footer_button,
    make_tile,
    slider_control,
    style_dropdown,
    arrange_tool_grid,
    breakable_path,
    fit_title_heights,
    group_separator,
    pin_button_min_widths,
    tool_button_grid,
    tool_button_row,
)
from inyfinn_resizer.app.widgets.section_icons import (
    action_icon_folder_orange,
    action_icon_refresh_path,
    action_icon_restore,
)
from inyfinn_resizer.app.widgets.tool_icons import (
    icon_clear_gray,
    icon_folder_green,
    icon_image_file,
    icon_video_file,
    icon_minus_red,
    icon_plus_green,
)
from inyfinn_resizer.app.user_settings import (
    load_collapsed_sections,
    load_session,
    load_theme,
    load_window_size,
    persist_all,
    restore_geometry,
    save_collapsed_sections,
    save_theme,
    save_window_size,
    snapshot_from_window,
)
from inyfinn_resizer.app.window_fit import DENSITIES, fit_window_size, frame_margins
from inyfinn_resizer.core.formats.registry import (
    is_image_file,
    is_video_file,
    output_extension,
    output_format_for_input,
)
from inyfinn_resizer.core.job import (
    CONVERTED_FOLDER_NAME,
    BatchSettings,
    DEFAULT_QUALITY,
    FormatOptions,
    JobSpec,
    MetadataPolicy,
    RenameRule,
    ResizeMode,
    ResizeOptions,
    TransformOptions,
)
from inyfinn_resizer.core.pipeline import build_output_path
from inyfinn_resizer.core.presets import (
    apply_preset,
    auto_save_profile_rotating,
    load_preset,
    save_preset,
    settings_to_dict,
)
from inyfinn_resizer.app.widgets.removable_items import OWN_REMOVE_ROLE
from inyfinn_resizer.app.widgets.retail_names import RetailNamesPanel, file_row
from inyfinn_resizer.core.retail_export import needs_background_removal
from inyfinn_resizer.core.ean import (
    ROLE_LABELS,
    SKIP_ROLE,
    resolve_roles,
    detect_ean,
    ean13_valid,
    find_product_dir,
    output_name,
    role_collisions,
    role_from_name,
)
from inyfinn_resizer.core.retail_presets import (
    RETAIL_NONE,
    RETAIL_PRESETS,
    retail_preset_by_id,
    retail_snapshot_from_preset,
)
from inyfinn_resizer.core.size_presets import (
    BUILTIN_PRESETS,
    PRESET_ORIGINAL,
    PRESET_SAVE_CUSTOM,
    PRESET_TOOLTIPS,
    apply_size_preset,
    delete_custom_preset,
    is_custom_preset,
    load_custom_presets,
    preset_summary,
    save_custom_preset,
)
from inyfinn_resizer.utils.app_log import log_event
from inyfinn_resizer.core.rename.templates import preview_rename
from inyfinn_resizer.app.widgets.crop_anchor_picker import CropAnchorPicker
from inyfinn_resizer.app.widgets.wheel_controls import WheelIntLineEdit, WheelSlider
from inyfinn_resizer.workers.batch_worker import BatchThread, BatchWorker
from inyfinn_resizer.workers.wiz_worker import WizThread, WizWorker


DEFAULT_WINDOW_WIDTH = 1280  # preferowana szerokość startowa (przycinana do ekranu)
DEFAULT_WINDOW_HEIGHT = 920  # tymczasowa wysokość z konstruktora i skryptów zrzutów; prawdziwą wylicza _fit_window
def _plural(n: int, one: str, few: str, many: str) -> str:
    if n == 1:
        return one
    return few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


HEADER_CONTROL_H = 32  # 2.6.11: pasek górny niższy i równy (jak DAM): lista sieci i przyciski tej samej wysokości
MIN_WINDOW_WIDTH = 900  # 2.6.7: okno da się zwęzić do ~900 px (siatki się przestawiają); minimum wynika z treści
MIN_WINDOW_HEIGHT = 700  # j.w. (2.6.5: nigdy większe niż dostępna wysokość ekranu)
RIGHT_PANEL_MIN_WIDTH = 700  # start przed pomiarem; 2.6.7: prawdziwe minimum liczy się z treści kart (siatki się zwężają)
# Najmniej, na ile prawy panel można zwęzić, gdy ekran jest węższy niż układ z 700 px (2.6.5).
RIGHT_PANEL_ABS_MIN_WIDTH = 480
VERTICAL_SCROLLBAR_W = 12
ROW_ICON_PX = 20  # ikony wierszy plików (drzewo i lista trybu prostego); wzorzec ma większe ikony niż 16 px
RETAIL_COMBO_MIN_W = 200  # najmniej, do ilu pasek u góry zwęża listę sieci: napis „— wybierz sieć —” mieści się w całości (S37)
DEFAULT_SPLITTER_SIZES = (560, 720)
SIMPLE_MAX_WIDTH = 1040  # 2.6.7: kolumna trybu prostego (makieta D); wcześniej 860
SIMPLE_LABEL_W = 110  # kolumna etykiet trybu prostego (Folder, Format, Jakość, Film → GIF)
SIMPLE_FORMAT_ORIGINAL = "original"  # pigułka „Jak oryginał” (format zostaje taki jak w pliku)
# 2.6.8 (S80, więcej oddechu): odstęp między wierszami formularzy trybu prostego wg gęstości okna 0 / 1 / 2 (było 12 px).
SIMPLE_ROW_GAP = (20, 16, 12)
SAVE_INFO_GAP = 8  # pole „Folder” → zdanie o zapisie pod nim
DROP_FIELD_PAD = 10  # wypełnienie białego pola na pliki (od jego przerywanej ramki do wierszy listy)
SIMPLE_VIDEO_SPIN_W = 132  # pole liczbowe filmu (z „ kl/s” po liczbie)


class MainWindow(QMainWindow):
    DEFAULT_STATUS_MESSAGE = "Przeciągnij zdjęcia albo filmy na listę"
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Inyfinn Photo Resizer {__version__}")
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.setAcceptDrops(True)
        self._ui_mode = "simple"
        self._syncing_quality = False
        self._initial_size_applied = False
        self._settings_body: QWidget | None = None
        self._main_splitter: QSplitter | None = None
        self._show_colors_tile = False
        self._show_crop_tile = True
        # 2.6.5 (G7): dopasowanie okna do ekranu — stan.
        self._density = DENSITIES[0]
        self._density_scroll = False  # prawy panel przewija się, bo nawet poziom 2 się nie mieści
        self._gap_layouts: list = []  # układy, których odstęp = odstęp między kartami
        self._gap_grids: list = []
        self._section_layouts: list = []  # tryb prosty (S60): układy, których odstęp = odstęp między częściami ekranu (~70 px)
        self._cards: dict[str, SectionCard] = {}  # karty sekcji trybu zaawansowanego (zwijane)
        self._fit_ready = False  # po konstruktorze; wcześniej tryb/format nie zmieniają okna
        self._fitting = False
        self._measure_w: int | None = None  # szerokość okna, przy której ``_measure_needed`` liczy zawijanie (tryb prosty)
        self._refit_pending = False
        self._density_size: QSize | None = None  # rozmiar, dla którego ostatnio dobrano gęstość po zmianie rozmiaru
        self._fit_size: QSize | None = None  # ostatni rozmiar klienta ustawiony przez program (nie przez usera)
        self._saved_splitter: list[int] | None = None
        self._last_fit = None  # ostatni FitResult (diagnostyka, testy)

        self._queue: list[Path] = []
        self._file_roots: dict[Path, Path] = {}
        self._base_root: Path | None = None
        self._output_dir_manual = False
        self._format_opts = FormatOptions()
        self._resize = ResizeOptions()
        self._transforms = TransformOptions()
        self._metadata = MetadataPolicy()
        self._rename = RenameRule()
        self._batch = BatchSettings()
        self._batch_thread: BatchThread | None = None
        self._active_jobs: list[JobSpec] = []
        self._wiz_thread: WizThread | None = None
        # Anulowany wątek potrafi jeszcze pracować — bez referencji ~QThread ubija EXE.
        self._retired_threads: list[QThread] = []
        # Tryb prosty: folder tylko z „Wybierz folder…” w tej sesji (nie z pola zaawansowanego).
        self._simple_output_dir: Path | None = None
        self._folder_queue: list[Path] = []
        self._theme = load_theme()
        self._output_settings_locked = False
        self._auto_format_pending = True
        self._programmatic_settings = False
        self._settings_dirty = False
        self._size_preset_ids: list[str] = []
        self._custom_preset_payloads: dict[str, dict] = {}
        self._last_size_preset_id = PRESET_ORIGINAL
        self._output_layout = "beside"
        self._retail_preset_snapshot: dict | None = None
        self._active_retail_preset_id = RETAIL_NONE

        self._build_menu()
        _splash_pulse()  # plansza startowa żyje w trakcie budowy okna
        self._build_ui()
        _splash_pulse()
        self._sync_png_colors_from_quality()
        self._update_advanced_summary()
        self._apply_saved_theme()
        load_session(self)
        self._finalize_checkbox_indicators()
        self._sync_remove_bg_ui()
        if self.output_dir_edit.text().strip():
            self._output_dir_manual = True
        self._geometry_restored = restore_geometry(self)  # tylko podział kolumn; okno dobiera _fit_window
        self._app_footer = QLabel(f"Inyfinn Photo Resizer · v{__version__}")
        self._app_footer.setObjectName("appFooter")
        self.statusBar().addPermanentWidget(self._app_footer)

        self._update_status = UpdateStatusBar()
        self._update_status.hide()
        self.statusBar().addWidget(self._update_status, 0)
        self.statusBar().showMessage(self.DEFAULT_STATUS_MESSAGE)

        self._update_manager = UpdateManager(self, self._update_status)
        self._update_attach_done = False

        # Okno ma od początku rozmiar i miejsce dopasowane do ekranu (przed pokazaniem — bez migotania).
        self._fit_ready = True
        self._fit_window(initial=True)

    def restore_default_status_message(self) -> None:
        self.statusBar().showMessage(self.DEFAULT_STATUS_MESSAGE)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_preset_label()
        if hasattr(self, "_conversion_overlay") and self.centralWidget():
            self._conversion_overlay.setGeometry(self.centralWidget().rect())
        if hasattr(self, "_update_manager"):
            self._update_manager.reposition_toast()
        if getattr(self, "_fit_ready", False) and not self._fitting:
            QTimer.singleShot(60, self._density_for_current_size)

    def _density_for_current_size(self) -> None:
        """2.6.12: okno zmniejszone ręcznie (przeciągnięcie, przyciąganie do krawędzi) — odstępy maleją, zanim treść
        trafi pod przewijanie. Wcześniej gęstość liczyła się tylko przy starcie i zmianie trybu, więc dół widoku
        (rząd Jakość) był ucinany przy odstępach 70 px."""
        if self._fitting or not self._fit_ready or not self.isVisible() or self.size() == self._density_size:
            return
        self._fitting = True
        try:
            self._measure_w = self.width()
            level = len(DENSITIES) - 1
            for lv in range(len(DENSITIES)):
                if self._measure_needed(lv).height() <= self.height():
                    level = lv
                    break
            self._apply_density(level)
            self._flush_layouts()
            self._density_size = QSize(self.size())
        finally:
            self._measure_w = None
            self._fitting = False

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if hasattr(self, "_conversion_overlay") and self.centralWidget():
            self._conversion_overlay.setGeometry(self.centralWidget().rect())
        if hasattr(self, "_update_manager") and not self._update_attach_done:
            self._update_attach_done = True
            self._update_manager.attach()
        if not self._initial_size_applied:
            self._initial_size_applied = True
            # Po pokazaniu system zna prawdziwą ramkę i pasek tytułu: jedna korekta (rozmiar liczony wcześniej
            # z oszacowaną ramką), w razie potrzeby okno się zmniejsza albo przesuwa na ekran.
            QTimer.singleShot(0, lambda: self._fit_window(initial=False, first_show=True))

    # ————————————————————————————————————————————————————————————————
    #  Okno dopasowane do ekranu (2.6.5, reguła G7)
    # ————————————————————————————————————————————————————————————————
    def _target_screen(self):
        """Ekran, na którym okno jest (przed pokazaniem: ekran pod kursorem, inaczej główny)."""
        if self.isVisible():
            return self.screen() or QGuiApplication.primaryScreen()
        return QGuiApplication.screenAt(QCursor.pos()) or self.screen() or QGuiApplication.primaryScreen()

    def _available_geometry(self) -> QRect:
        """Obszar ekranu bez paska zadań, na którym okno ma się zmieścić (testy i skrypty mogą to podmienić)."""
        return self._target_screen().availableGeometry()

    def _layout_scope(self) -> list[QWidget]:
        """Widżety, których układy dopasowanie okna naprawdę mierzy: pasek u góry, widok BIEŻĄCEGO trybu, pasek stanu.

        Pomijamy wszystko, co ukryte (druga strona stosu, kafelki spoza układu, przyciski aktualizacji w pasku stanu)
        i nakładkę konwersji. Układ ukrytego, jeszcze pustego widżetu „aktywowany na zapas” zapisywał w jego
        ``QScrollArea`` rozmiar 0×0 (``sizeHint`` jest cache'owany do następnego LayoutRequest, który do ukrytego
        widżetu nie dociera) — lista kart nakładki zostawała przy minimum 54 px mimo 3 plików.
        """
        out: list[QWidget] = []
        overlay = getattr(self, "_conversion_overlay", None)

        def walk(widget: QWidget) -> None:
            if widget is overlay or widget.isHidden():
                return
            out.append(widget)
            for child in widget.children():
                if isinstance(child, QWidget) and not child.isWindow():
                    walk(child)

        for root in (self.menuWidget(), self.centralWidget(), self.statusBar()):
            if root is not None:
                walk(root)
        return out

    def _flush_layouts(self) -> None:
        """Rozmiary podpowiedzi po zmianie odstępów/stanu liczymy od świeżych układów.

        Qt przekazuje unieważnienie przez granice widżetów zdarzeniem LayoutRequest (u okna jeszcze niepokazanego
        nie dochodzi do skutku), więc unieważniamy układy od najgłębszych, a na końcu aktywujemy główny.
        Tylko w zakresie ``_layout_scope`` (to, co mierzymy) — nie ruszamy nakładki ani ukrytych stron.
        """
        self.ensurePolished()
        scope = self._layout_scope()
        pin_button_min_widths(self, skip=getattr(self, "_left_tool_box", None), only=scope)
        fit_title_heights(scope)  # tytuły Mindset: wysokość z metryk po nałożeniu stylu (akcenty wersalików)
        # Lista modelu usuwania tła stoi w wierszu obok pola wyboru: jej minimum = napis w całości (S37), inaczej przy
        # wąskim oknie „Najlepsza jakość” bywało ucięte.
        bg_hint = self.bg_model_combo.sizeHint().width()
        if self.bg_model_combo.minimumWidth() < bg_hint:
            self.bg_model_combo.setMinimumWidth(bg_hint)
        # Lista sieci to pole z uciętym tekstem — ona ustępuje pierwsza, gdy pasek u góry jest za wąski
        # (styl ustawia jej min-width na ~244 px; ustawiamy po każdym nałożeniu stylu).
        self.retail_preset_combo.setMinimumWidth(RETAIL_COMBO_MIN_W)
        for widget in reversed(scope):
            lay = widget.layout()
            if lay is not None:
                lay.invalidate()
                lay.activate()
        for lay in (self.centralWidget().layout(), self.layout()):
            if lay is not None:
                lay.invalidate()
                lay.activate()

    def _apply_density(self, level: int) -> None:
        """Poziom zagęszczenia odstępów 0–2 (window_fit.DENSITIES). Wysokości kontrolek zostają."""
        d = DENSITIES[max(0, min(level, len(DENSITIES) - 1))]
        self._density = d
        for lay in self._gap_layouts:
            lay.setSpacing(d.card_gap)
        for lay in self._section_layouts:
            lay.setSpacing(d.section_gap)  # tryb prosty: ~70 px między częściami (S60), na niskim ekranie mniej
        row_gap = SIMPLE_ROW_GAP[max(0, min(d.level, len(SIMPLE_ROW_GAP) - 1))]  # S80: formularze trybu prostego
        for grid in (getattr(self, "_simple_folder_grid", None), getattr(self, "_simple_format_grid", None),
                     getattr(self, "simple_video_tile", None)):
            if grid is not None:
                grid.set_gaps(vgap=row_gap)
        if getattr(self, "_simple_format_lay", None) is not None:
            self._simple_format_lay.setSpacing(row_gap)
        for grid in self._gap_grids:
            grid.setHorizontalSpacing(d.col_gap)  # kolumny: nie mniej niż 12 px (2.6.6), pion = odstęp kart
            grid.setVerticalSpacing(d.card_gap)
        if self._main_splitter is not None:
            self._main_splitter.setHandleWidth(d.col_gap)  # jawna szerokość wygrywa z metryką stylu
        self._central_layout.setContentsMargins(20, d.view_margin_v, 20, d.view_margin_v)
        for tile in self.findChildren(QFrame, "bentoTile"):
            apply_tile_density(tile, d)
        # Karty sekcji (tryb zaawansowany): wypełnienie panelu i kart oraz odstęp wierszy siatki wg gęstości
        panel_pad = d.tile_pad - 4
        if getattr(self, "_card_panel_layout", None) is not None:
            self._card_panel_layout.setContentsMargins(panel_pad, panel_pad, panel_pad, panel_pad)
        for card in self._cards.values():
            card.apply_padding(d.tile_pad + 4, d.tile_pad_top + 2, d.tile_pad, d.tile_header_gap)
            card.body_layout.setSpacing(d.tile_inner_gap + 2)
            for grid in card.findChildren(FormGrid):
                grid.set_gaps(vgap=d.tile_inner_gap + (2 if d.level == 0 else 0))

    def _right_min_width(self) -> int:
        return self._right_column.minimumWidth()

    def _set_right_min_width(self, width: int) -> None:
        if self._right_column.minimumWidth() != width:
            self._right_column.setMinimumWidth(width)

    def _measure_needed(self, level: int) -> QSize:
        """Rozmiar klienta okna, przy którym widok BIEŻĄCEGO trybu mieści się bez przewijania, dla poziomu ``level``."""
        self._apply_density(level)
        self._flush_layouts()
        margins = self._central_layout.contentsMargins()
        chrome_h = self.menuWidget().sizeHint().height() + self.statusBar().sizeHint().height()
        if self._ui_mode == "advanced":
            body = self._settings_body
            # Wysokość prawej kolumny = cała treść ustawień + postęp + rząd Konwertuj (poza obszarem przewijania).
            right_extra = (
                self._right_column.layout().sizeHint().height() - self._settings_scroll.sizeHint().height()
            )
            right_h = body.sizeHint().height() + right_extra
            left_h = self._left_column.minimumSizeHint().height()
            view_h = max(right_h, left_h)
            # Minimum prawego panelu = żywe minimum jego treści (nie stałe 700 px): szersze przyciski nie zostaną ucięte,
            # a wąski ekran nie dostaje zbędnego zapasu.
            vbar_w = self._settings_scroll.verticalScrollBar().sizeHint().width() + 2
            self._set_right_min_width(
                max(RIGHT_PANEL_ABS_MIN_WIDTH, body.minimumSizeHint().width() + max(vbar_w, 12))
            )
            view_w = (
                self._left_column.minimumSizeHint().width()
                + self._main_splitter.handleWidth()
                + self._right_min_width()
            )
        else:
            inner = self._simple_inner
            center = self._simple_center
            view_w = max(center.minimumSizeHint().width(), self._simple_footer.minimumSizeHint().width())
            width = max(
                view_w,
                min(center.maximumWidth(), (self._measure_w or DEFAULT_WINDOW_WIDTH) - margins.left() - margins.right()),
            )
            lay = inner.layout()
            hfw = lay.totalHeightForWidth(width) if lay.hasHeightForWidth() else inner.sizeHint().height()
            # QScrollArea przewija, gdy okno jest niższe niż minimumSizeHint widżetu (liczony przy węższym zawijaniu).
            view_h = (
                max(hfw, inner.minimumSizeHint().height())
                + self._simple_page_lay.spacing()
                + self._simple_footer.sizeHint().height()
            )
        # Pasek menu u góry też ma minimum szerokości (tytuł, menu, preset, przyciski): okno nie może być węższe.
        strip_w = self._strip_min_width()
        return QSize(
            max(margins.left() + view_w + margins.right(), strip_w),
            chrome_h + margins.top() + view_h + margins.bottom(),
        )

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.Type.Resize and obj is getattr(self, "_left_tool_box", None):
            if self._fit_ready:
                self._update_tool_buttons_for_width()
        return super().eventFilter(obj, event)

    def _set_tool_mode(self, icons_only: bool) -> None:
        """Przyciski nad listą: z napisem (``toolBtn``) albo same ikony (``iconBtn``, S7: kwadrat), z odstępem ikony."""
        for b, text in self._left_tool_btns:
            if icons_only != (b.text() == ""):
                b.setText("" if icons_only else text)
            b.setAccessibleName(text)
            name = "iconBtn" if icons_only else "toolBtn"
            if b.objectName() != name:
                b.setObjectName(name)
                b.style().unpolish(b)
                b.style().polish(b)
            apply_button_icon(b)
            if icons_only:
                side = getattr(self, "_tool_h", BTN_H)  # kwadrat o boku = wysokość przycisku z napisem (bez założeń o obrysie)
                b.setFixedSize(side, side)
            else:
                b.setMinimumSize(0, BTN_H)
                b.setMaximumSize(16777215, 16777215)

    def _measure_tool_hints(self) -> list[int]:
        """Szerokości przycisków z napisami (sizeHint), odświeżane po zmianie czcionki (np. wersaliki 2.0)."""
        btns = self._left_tool_btns
        key = tuple(b.font().key() for b, _ in btns)
        if key != self._tool_hint_key:
            was_icons = self._tool_state == "icons"
            if was_icons:
                self._set_tool_mode(False)
            self._tool_hints = [b.sizeHint().width() for b, _ in btns]
            self._tool_h = max([BTN_H] + [b.sizeHint().height() for b, _ in btns])
            self._tool_hint_key = key
            if was_icons:
                self._set_tool_mode(True)
        return self._tool_hints

    def _tool_row_widths(self) -> tuple[int, int]:
        """(szerokość jednego rzędu, szerokość rzędu z dwoma przyciskami) — z żywych sizeHint-ów."""
        h = self._measure_tool_hints()
        sp = self._left_tool_box.layout().spacing()
        one = sum(h) + sp * (len(h) - 1)
        two = max(h[i] + h[i + 1] + sp for i in range(0, len(h) - 1, 2)) if len(h) > 1 else h[0]
        return one, two

    def _update_tool_buttons_for_width(self) -> None:
        """Przyciski nad listą plików: siatka 2×2 (od 2.6.7 zawsze, wariant B) → same ikony (ostateczność), wg szerokości.

        Napisy nigdy nie są skracane ani ucinane. Kontener ma poziomy rozmiar ``Ignored``, więc rząd nie
        wymusza szerszej kolumny — minimum lewej kolumny wynika z reszty jej treści.
        """
        box = getattr(self, "_left_tool_box", None)
        if box is None or not box.isVisible():
            return
        _one, two = self._tool_row_widths()
        width = box.width()
        state = "grid" if width >= two else "icons"
        if state == self._tool_state:
            return
        self._tool_state = state
        btns = self._left_tool_btns
        self._set_tool_mode(state == "icons")
        arrange_tool_grid(box, [b for b, _ in btns], 2, equal=state == "grid")
        box.updateGeometry()

    def _apply_splitter_sizes(self, client_w: int) -> None:
        """Zapisany podział (jeśli poprawny), inaczej domyślny: prawa kolumna ≥ minimum, lewa lista użyteczna."""
        splitter = self._main_splitter
        if splitter is None:
            return
        margins = self._central_layout.contentsMargins()
        total = client_w - margins.left() - margins.right() - splitter.handleWidth()
        right_min = self._right_min_width()
        saved = self._saved_splitter
        if saved and saved[1] >= right_min:
            splitter.setSizes(list(saved))
            return
        right = max(right_min, int(total * 0.56))
        # Lewa kolumna ma dostać tyle, żeby przyciski nad listą zmieściły się w siatce 2×2 (z napisami),
        # o ile prawy panel nadal ma swoje minimum.
        left_pref = self._tool_row_widths()[1] + 2 * self._density.tile_pad
        if total - right < left_pref <= total - right_min:
            right = total - left_pref
        splitter.setSizes([max(0, total - right), right])

    def _square_icon_buttons(self) -> None:
        """DS 2.0 (S7): przycisk samą ikoną jest kwadratem o boku równym wysokości pola obok (tu: lista wymiarów)."""
        # Bezwarunkowo: każde ponowne nałożenie arkusza (zmiana motywu) wpisuje w przycisk min/max z QSS
        # (#iconBtn: min 0, max-height bez limitu) i kasuje stały rozmiar z kodu — sam size() bywa wtedy jeszcze stary.
        side = max(self.size_combo.sizeHint().height(), BTN_H)
        self.delete_preset_btn.setFixedSize(side, side)
        self.simple_output_clear.setFixedSize(CONTROL_H, CONTROL_H)
        if getattr(self, "_tool_state", "") == "icons":
            self._set_tool_mode(True)

    def _fit_window(self, *, initial: bool, mode_switch: bool = False, first_show: bool = False) -> None:
        """Rozmiar, poziom zagęszczenia i położenie okna wg ekranu (G7). Wołane: start, po pokazaniu, zmiana trybu."""
        if self._fitting or not self._fit_ready:
            return
        if not initial and (self.isMaximized() or self.isFullScreen()):
            return
        self._fitting = True
        try:
            self._square_icon_buttons()
            avail = self._available_geometry()
            frame = frame_margins(self)
            mode = self._ui_mode
            if initial:
                saved, pos = load_window_size(mode), None
            else:
                # Zmiana trybu / korekta po pokazaniu / zmiana formatu: nie zmniejszamy okna poniżej potrzeb nowego widoku,
                # ale też nie kurczymy go, gdy user powiększył.
                saved = self.size()
                pos = self.frameGeometry().topLeft() if self.isVisible() else None

            before = QSize(self.size())
            # 2.6.8: wysokość trybu prostego liczymy przy szerokości, jaką okno naprawdę dostanie (węższe okno zawija opisy
            # i zdania pod polami — przy szerokości domyślnej wysokość wychodziła za mała i dół się przewijał).
            self._measure_w = saved.width() if saved is not None and saved.width() > 0 else None
            # Zaczynamy od układu pełnego (lista ≥ 5 wierszy, miniatura podglądu) — zwężenie tylko w razie potrzeby.
            self.input_tree.setMinimumHeight(LIST_MIN_H)
            self._preview_body.setVisible(self.preview_cb.isChecked())
            result = fit_window_size(
                self._measure_needed,
                avail,
                frame,
                saved=saved,
                preferred_w=DEFAULT_WINDOW_WIDTH,
                min_client=QSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT),
                pos=pos,
            )
            self._apply_density(result.level)
            self._density_scroll = result.scroll
            self._last_fit = result
            self.setMinimumSize(result.min_client)
            self.resize(result.client)
            self._flush_layouts()
            # Podział kolumn ustawiamy przy starcie i gdy zmieniła się szerokość okna — nie przy każdej zmianie
            # formatu, żeby nie cofać tego, co user przeciągnął.
            if initial or first_show or self.width() != before.width():
                self._apply_splitter_sizes(self.width())
            self._update_tool_buttons_for_width()
            self._flush_layouts()
            if result.scroll:
                # Ekran niższy niż układ potrzebuje nawet przy najmniejszych odstępach: lewa kolumna też ustępuje —
                # najpierw lista (do ~2 wierszy), w ostateczności miniatura podglądu. Nic nie jest ucięte.
                if self.minimumSizeHint().height() > result.client.height():
                    self.input_tree.setMinimumHeight(LIST_MIN_H_TIGHT)
                    self._flush_layouts()
                if self.minimumSizeHint().height() > result.client.height() and self.preview_cb.isChecked():
                    self._preview_body.setVisible(False)
                    self._flush_layouts()
            self.move(result.pos)
            self._density_size = QSize(self.size())
            if initial or mode_switch or self.size() != before:
                self._fit_size = QSize(self.size())  # baza dla „user zmienił rozmiar ręcznie”
        finally:
            self._fitting = False
            self._measure_w = None

    def _schedule_refit(self) -> None:
        """Format albo kadr zmieniły układ kafelków (a z nim wysokość) — dopasuj okno raz, po zakończeniu obsługi."""
        if not self._fit_ready or self._refit_pending or not self.isVisible():
            return
        self._refit_pending = True

        def _run() -> None:
            self._refit_pending = False
            self._fit_window(initial=False)

        QTimer.singleShot(0, _run)

    def save_manual_window_size(self) -> None:
        """Przy zamknięciu: rozmiar, który user ustawił sam (różny od ostatnio ustawionego przez program)."""
        if self._fit_size is None or self.isMaximized() or self.isFullScreen() or not self.isVisible():
            return
        if self.size() != self._fit_size:
            save_window_size(self._ui_mode, self.width(), self.height())

    @staticmethod
    def _make_panel(
        title: str,
        object_name: str = "panel",
        *,
        titled: bool = True,
        margins: tuple[int, int, int, int] = (20, 16, 20, 16),
    ) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setObjectName(object_name)
        frame.setFrameShape(QFrame.StyledPanel)
        outer = QVBoxLayout(frame)
        outer.setContentsMargins(*margins)
        outer.setSpacing(8)
        if titled:
            lbl = QLabel(title)
            lbl.setObjectName("panelTitle")
            outer.addWidget(lbl)
        return frame, outer

    def _build_menu(self) -> None:
        menubar = QMenuBar()
        menubar.setNativeMenuBar(False)
        file_menu = menubar.addMenu("&Plik")
        file_menu.addAction("Wczytaj ustawienia…", self._load_preset)
        file_menu.addAction("Zapisz ustawienia…", self._save_preset)
        file_menu.addSeparator()
        file_menu.addAction("W&yjście", self.close)

        tools_menu = menubar.addMenu("&Narzędzia")
        tools_menu.addAction("Zmiana nazw…", self._open_rename_dialog)
        tools_menu.addSeparator()
        # Dwa niezależne wybory: styl kolorów (zieleń / krem) i tryb (jasny / ciemny).
        self._style_actions: dict[str, object] = {}
        self._mode_actions: dict[str, object] = {}
        style_menu = tools_menu.addMenu("Styl kolorów")
        style_group = QActionGroup(self)
        for style_key in STYLES:
            act = style_menu.addAction(STYLE_LABELS[style_key])
            act.setCheckable(True)
            style_group.addAction(act)
            act.triggered.connect(lambda _=False, k=style_key: self._set_color_style(k))
            self._style_actions[style_key] = act
        mode_menu = tools_menu.addMenu("Tryb")
        mode_group = QActionGroup(self)
        for mode_key in MODES:
            act = mode_menu.addAction(MODE_LABELS[mode_key])
            act.setCheckable(True)
            mode_group.addAction(act)
            act.triggered.connect(lambda _=False, k=mode_key: self._set_theme_mode(k))
            self._mode_actions[mode_key] = act
        self._sync_theme_actions()
        tools_menu.addSeparator()
        tools_menu.addAction("Wczytaj ustawienia…", self._load_preset)
        tools_menu.addAction("Zapisz ustawienia…", self._save_preset)

        help_menu = menubar.addMenu("Pomo&c")
        help_menu.addAction("Changelog…", lambda: show_changelog(self))
        help_menu.addAction("Przewodnik użytkownika…", lambda: show_help_guide(self))
        help_menu.addSeparator()
        help_menu.addAction("Sprawdź aktualizacje…", self._check_updates_manual)
        help_menu.addAction("O programie", self._about)

        self._theme_toggle = ThemeToggle(dark=is_dark_theme(self._theme))
        self._theme_toggle.toggled.connect(self._on_theme_toggle)

        self._menubar = menubar

        menu_strip = QWidget()
        menu_strip.setObjectName("menuStrip")
        menu_strip.setMinimumHeight(32)
        strip_lay = QHBoxLayout(menu_strip)
        strip_lay.setContentsMargins(0, 0, 12, 0)
        strip_lay.setSpacing(8)
        self._app_title_label = QLabel(f"Inyfinn Photo Resizer {__version__}")
        self._app_title_label.setObjectName("appTitleLabel")
        self._app_title_label.setToolTip("Tryb prosty — wrzuć zdjęcia, wybierz jakość i folder")
        strip_lay.addWidget(self._app_title_label, 0, Qt.AlignLeft | Qt.AlignVCenter)
        strip_lay.addWidget(menubar)
        strip_lay.addStretch(1)
        strip_lay.addSpacing(12)
        preset_lbl = QLabel("Presety")
        preset_lbl.setObjectName("menuPresetLabel")
        preset_lbl.setToolTip("Preset sieci handlowej — ustawia format, wymiary i tło")
        self._preset_lbl = preset_lbl
        strip_lay.addWidget(preset_lbl, 0, Qt.AlignRight | Qt.AlignVCenter)
        self.retail_preset_combo = style_dropdown(QComboBox())
        self.retail_preset_combo.setObjectName("retailPresetCombo")
        self.retail_preset_combo.setMinimumWidth(200)
        self.retail_preset_combo.addItem("— wybierz sieć —", RETAIL_NONE)
        for preset in RETAIL_PRESETS:
            idx = self.retail_preset_combo.count()
            self.retail_preset_combo.addItem(preset.label, preset.id)
            self.retail_preset_combo.setItemData(idx, preset.tooltip, Qt.ToolTipRole)
        self.retail_preset_combo.currentIndexChanged.connect(self._on_retail_preset_changed)
        self.retail_preset_combo.setFixedHeight(HEADER_CONTROL_H)
        strip_lay.addWidget(self.retail_preset_combo, 0, Qt.AlignRight | Qt.AlignVCenter)
        self.restore_retail_btn = QPushButton("Przywróć preset")
        self.restore_retail_btn.setObjectName("btnSecondary")
        set_themed_icon(self.restore_retail_btn, action_icon_restore)
        self.restore_retail_btn.setToolTip("Przywraca ustawienia wybranej sieci po ręcznych zmianach")
        self.restore_retail_btn.setEnabled(False)
        # 2.6.5: napis (wersalikami) nigdy nie jest ściskany — przy braku miejsca ustępuje lista sieci, nie przycisk.
        self.restore_retail_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        mark_quiet(self.restore_retail_btn)  # S13: obok jest „Tryb prosty” — jedyny przycisk z obrysem w pasku
        self.restore_retail_btn.setFixedHeight(HEADER_CONTROL_H)
        self.restore_retail_btn.clicked.connect(self._restore_retail_preset)
        strip_lay.addWidget(self.restore_retail_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        self._mode_btn = QPushButton("Zaawansowany tryb")
        self._mode_btn.setObjectName("btnSecondary")
        self._mode_btn.setToolTip("Przełącz między trybem prostym a zaawansowanym")
        self._mode_btn.setFixedHeight(HEADER_CONTROL_H)
        self._mode_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._mode_btn.clicked.connect(self._toggle_ui_mode)
        strip_lay.addWidget(self._mode_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        # 2.6.10: napis „Ciemny motyw” rysuje sam przełącznik (SwitchBox), bez osobnej etykiety „Motyw”.
        strip_lay.addSpacing(8)
        strip_lay.addWidget(self._theme_toggle, 0, Qt.AlignRight | Qt.AlignVCenter)
        self.setMenuWidget(menu_strip)
        self._apply_header_for_mode()

    def _on_theme_toggle(self, dark: bool) -> None:
        # Suwak zmienia tylko tryb; styl kolorów (zieleń / krem) zostaje.
        self._set_theme_mode(MODE_DARK if dark else MODE_LIGHT)

    def _set_color_style(self, style: str) -> None:
        self._set_theme(theme_id(style, split_theme(self._theme)[1]))

    def _set_theme_mode(self, mode: str) -> None:
        self._set_theme(theme_id(split_theme(self._theme)[0], mode))

    def _sync_theme_actions(self) -> None:
        style, mode = split_theme(self._theme)
        for key, act in getattr(self, "_style_actions", {}).items():
            act.setChecked(key == style)
        for key, act in getattr(self, "_mode_actions", {}).items():
            act.setChecked(key == mode)

    def _on_simple_retail_changed(self, _index: int) -> None:
        idx = self.retail_preset_combo.findData(self.simple_retail_combo.currentData())
        self.retail_preset_combo.setCurrentIndex(max(0, idx))  # reszta w _on_retail_preset_changed

    def _refresh_simple_retail_rows(self) -> None:
        """Tryb prosty: przy presecie z eksportem wg specyfikacji zamiast formatu i jakości opis i panel EAN."""
        if not hasattr(self, "_simple_quality_row"):
            return
        combo = self.simple_retail_combo
        idx = combo.findData(self._active_retail_preset_id)
        if combo.currentIndex() != max(0, idx):
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, idx))
            combo.blockSignals(False)
        preset = retail_preset_by_id(self._active_retail_preset_id)
        grid = self._simple_format_grid
        grid.set_row_visible(self.simple_format_pills, preset is None)
        grid.set_row_visible(self._simple_quality_row, preset is None)
        grid.set_row_visible(self._simple_retail_box, preset is not None)
        if preset is not None:  # opis z presetu (jedno źródło), bez nazwy pliku specyfikacji
            self._simple_retail_hint.setText(preset.tooltip.split(" Źródło:")[0])

    def _build_ui(self) -> None:
        self._build_retail_panel()
        central = QWidget()
        central.setObjectName("centralRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, DENSITIES[0].view_margin_v, 20, DENSITIES[0].view_margin_v)
        root.setSpacing(0)
        self._central_layout = root
        self._view_stack = QStackedWidget()
        self._view_stack.setObjectName("viewStack")
        self._view_stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        advanced_body = self._build_convert_body()
        _splash_pulse()
        self._simple_view = self._build_simple_view()
        _splash_pulse()
        self._view_stack.addWidget(self._simple_view)   # index 0 — tryb prosty
        self._view_stack.addWidget(advanced_body)         # index 1 — tryb zaawansowany
        self._view_stack.setCurrentIndex(0 if self._ui_mode == "simple" else 1)
        root.addWidget(self._view_stack, stretch=1)
        self._place_retail_panel()
        self._conversion_overlay = ConversionOverlay(central)
        self._conversion_overlay.hide()
        self._conversion_overlay.abort_requested.connect(self._on_overlay_abort)
        self._progress_simulator = FileProgressSimulator(self)
        self._progress_simulator.tick.connect(self._on_simulated_progress)
        self._batch_cancelled = False

    # ————————————————————————————————————————————————————————————————
    #  Tryb prosty (Simple mode)
    # ————————————————————————————————————————————————————————————————
    def _build_simple_view(self) -> QWidget:
        """Prosty widok (wariant D, 2.6.7): pliki → folder → format i jakość → Konwertuj.

        Cztery części oddziela ~70 px (S60; na niskim ekranie 48 → 28 px). Format wybierasz pigułkami PRZED „Konwertuj”
        (dawne pastelowe kafle PNG / JPG / AVIF konwertowały od razu). Jakość ma własny rząd (etykieta, suwak, liczba),
        „Wybierz folder…” to zwykły przycisk drugorzędny obok pola, także w wąskim oknie.
        """
        outer = QWidget()
        outer.setObjectName("simpleView")
        outer_lay = QVBoxLayout(outer)
        outer_lay.setContentsMargins(0, 8, 0, 8)
        outer_lay.setSpacing(CARD_GAP)
        self._simple_inner = outer
        self._gap_layouts.append(outer_lay)

        center = QWidget()
        # Bez stałego minimum szerokości: minimum wynika z zawartości (napisy przycisków wersalikami są szersze).
        center.setMaximumWidth(SIMPLE_MAX_WIDTH)
        self._simple_center = center
        center.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        col = QVBoxLayout(center)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(DENSITIES[0].section_gap)
        self._section_layouts.append(col)

        # 1 — pliki (S79). Panel L1 trzyma nagłówek, przyciski i licznik; miejsce na pliki to BIAŁE pole (``dropField``,
        # cienka przerywana ramka) z pustym stanem albo listą. Upuszczanie plików obsługuje okno (``dropEvent``) —
        # etykiety, przyciski, pole ani lista nie przechwytują zdarzeń.
        files_tools = QWidget()
        files_tools.setLayout(tool_button_row([
            ("Dodaj pliki", self._add_files_dialog, icon_plus_green),
            ("Dodaj folder", self._add_folder_dialog, icon_folder_green),
            ("Wyczyść", self._clear_queue, icon_clear_gray),
        ], large=True))
        files_tile, files_lay = make_tile(
            "Wrzuć zdjęcia albo filmy",
            "Przeciągnij pliki tutaj lub dodaj z dysku. Film (MP4, MOV, WebM) zamieni się w GIF-a.",
            fill=True,
            header_right=files_tools,
        )
        self.simple_queue_label = QLabel("0 plików")
        self.simple_queue_label.setObjectName("queueCount")
        files_lay.addWidget(self.simple_queue_label)
        drop_field = QFrame()
        drop_field.setObjectName("dropField")
        drop_field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        field_lay = QVBoxLayout(drop_field)
        field_lay.setContentsMargins(DROP_FIELD_PAD, DROP_FIELD_PAD, DROP_FIELD_PAD, DROP_FIELD_PAD)
        field_lay.setSpacing(0)
        self._drop_field = drop_field
        self.simple_file_list = QListWidget()
        self.simple_file_list.setObjectName("simpleFileList")
        self.simple_file_list.setMinimumHeight(160)
        self.simple_file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.simple_file_list.setIconSize(QSize(ROW_ICON_PX, ROW_ICON_PX))
        self.simple_file_list.setSpacing(0)  # wiersze na bieli rozdziela linia 1 px (S10), nie odstęp
        self.simple_file_list.setToolTip(
            "Kliknij, aby zaznaczyć. Ctrl — kilka plików, Shift — zakres.\n"
            "Delete albo ✕ przy pliku usuwa go z listy (pliku na dysku nie rusza)."
        )
        install_remove_support(
            self.simple_file_list,
            on_remove_index=self._remove_simple_index,
            on_remove_selected=self._remove_simple_selected,
        )
        self.simple_file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.simple_file_list.customContextMenuRequested.connect(self._show_simple_context_menu)
        field_lay.addWidget(self.simple_file_list, stretch=1)
        # Pusty stan (tylko gdy lista jest pusta): ikona, tytuł, podpowiedź — wyśrodkowane jak we wzorcu.
        self._simple_empty = self._build_drop_empty_state()
        field_lay.addWidget(self._simple_empty, stretch=1)
        files_lay.addWidget(drop_field, stretch=1)
        self.simple_file_list.setVisible(False)
        self.simple_queue_label.setVisible(False)
        col.addWidget(files_tile, stretch=1)

        # 2 — folder zapisu: etykieta | pole + zwykły przycisk drugorzędny (szerokość napisu)
        folder_grid = FormGrid(label_w=SIMPLE_LABEL_W, label_name="simpleLabel", vgap=SIMPLE_ROW_GAP[0])
        self._simple_folder_grid = folder_grid
        out_row = QWidget()
        out_lay = QHBoxLayout(out_row)
        out_lay.setContentsMargins(0, 0, 0, 0)
        out_lay.setSpacing(8)
        self.simple_output_edit = QLineEdit()
        self.simple_output_edit.setObjectName("outputDirEdit")
        self.simple_output_edit.setReadOnly(True)
        self.simple_output_edit.setPlaceholderText("Nie wybrano — zapis obok oryginałów")
        self.simple_output_edit.setMinimumWidth(120)
        self.simple_output_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        mark_large(self.simple_output_edit)
        self.simple_output_clear = QPushButton()  # krzyżyk rysowany (glif ✕ nie ma we wszystkich czcionkach)
        self.simple_output_clear.setObjectName("iconBtn")  # S7: przycisk samą ikoną, kwadrat (CONTROL_H × CONTROL_H)
        set_themed_icon(self.simple_output_clear, icon_clear_gray)
        self.simple_output_clear.setToolTip("Nie zapisuj do tego folderu — zapis obok oryginałów")
        self.simple_output_clear.clicked.connect(self._clear_simple_output)
        mark_large(self.simple_output_clear)
        self.simple_output_clear.setFixedWidth(CONTROL_H)
        simple_browse = browse_button(
            "Wybierz folder…",
            tooltip="Wybierz folder na gotowe zdjęcia. Bez folderu program zapisze obok oryginałów.",
            slot=self._browse_output_simple,
        )
        set_themed_icon(simple_browse, action_icon_folder_orange)
        mark_large(simple_browse)
        out_lay.addWidget(self.simple_output_edit, stretch=1)
        out_lay.addWidget(self.simple_output_clear)
        out_lay.addWidget(simple_browse)
        # S82: pod polem jedno zdanie o tym, gdzie program zapisze i co zrobi z zajętymi nazwami
        folder_block = QWidget()
        folder_block_lay = QVBoxLayout(folder_block)
        folder_block_lay.setContentsMargins(0, 0, 0, 0)
        folder_block_lay.setSpacing(SAVE_INFO_GAP)
        folder_block_lay.addWidget(out_row)
        self.simple_save_info_label = self._make_save_info_label()
        folder_block_lay.addWidget(self.simple_save_info_label)
        folder_grid.add_row("Folder", folder_block, top_pad=(CONTROL_H - 18) // 2)  # napis stoi na wysokości pola
        col.addWidget(folder_grid)

        # 3 — format i jakość: pigułki (jeden wybór), suwak jakości w SWOIM rzędzie, ustawienia filmu tylko przy filmie
        fmt_part = QWidget()
        fmt_lay = QVBoxLayout(fmt_part)
        fmt_lay.setContentsMargins(0, 0, 0, 0)
        fmt_lay.setSpacing(SIMPLE_ROW_GAP[0])
        self._simple_format_lay = fmt_lay
        fmt_grid = FormGrid(label_w=SIMPLE_LABEL_W, label_name="simpleLabel", vgap=SIMPLE_ROW_GAP[0])
        self._simple_format_grid = fmt_grid
        # Sieć handlowa (ten sam wybór co lista w pasku trybu zaawansowanego). Preset z eksportem wg specyfikacji
        # (Rossmann) sam ustala format i wymiary, więc pigułki formatu i suwak jakości wtedy znikają.
        self.simple_retail_combo = style_dropdown(QComboBox())
        self.simple_retail_combo.setObjectName("simpleRetailCombo")
        mark_large(self.simple_retail_combo)
        self.simple_retail_combo.addItem("Bez sieci: zwykła konwersja", RETAIL_NONE)
        for preset in RETAIL_PRESETS:
            idx = self.simple_retail_combo.count()
            self.simple_retail_combo.addItem(preset.label, preset.id)
            self.simple_retail_combo.setItemData(idx, preset.tooltip, Qt.ToolTipRole)
        self.simple_retail_combo.setToolTip("Zdjęcia dla sieci handlowej: program sam ustawi format, wymiary i nazwy")
        self.simple_retail_combo.currentIndexChanged.connect(self._on_simple_retail_changed)
        fmt_grid.add_row("Sieć", self.simple_retail_combo)
        retail_box = QWidget()
        retail_lay = QVBoxLayout(retail_box)
        retail_lay.setContentsMargins(0, 0, 0, 0)
        retail_lay.setSpacing(12)
        self._simple_retail_hint = QLabel()
        self._simple_retail_hint.setObjectName("hintLabel")
        self._simple_retail_hint.setWordWrap(True)
        retail_lay.addWidget(self._simple_retail_hint)
        self._retail_slot_simple = QVBoxLayout()
        self._retail_slot_simple.setContentsMargins(0, 0, 0, 0)
        retail_lay.addLayout(self._retail_slot_simple)
        self._simple_retail_box = retail_box
        fmt_grid.add_row("", retail_box)  # bez etykiety: opis stoi pod listą „Sieć”, EAN i nazwy pod nim
        video_note = "\nFilm z listy i tak zapisze się jako GIF."
        self.simple_format_pills = PillGroup([[
            (SIMPLE_FORMAT_ORIGINAL, "Jak oryginał", "Ten sam format co oryginał. PNG bez tła zostaje PNG bez tła." + video_note),
            ("png", "PNG", "Zapisz jako PNG — przezroczystość zostaje." + video_note),
            ("jpeg", "JPG", "Zapisz jako JPG. JPG nie zachowuje przezroczystości (białe tło)." + video_note),
            ("avif", "AVIF", "Zapisz jako AVIF — mniejszy plik, przezroczystość zostaje." + video_note),
            ("webp", "WebP", "Zapisz jako WebP — mały plik, przezroczystość zostaje." + video_note),
        ]], multi=False)
        self.simple_format_pills.set_value(SIMPLE_FORMAT_ORIGINAL)
        fmt_grid.add_row("Format", self.simple_format_pills)
        self.simple_quality_slider = WheelSlider(Qt.Horizontal)
        self.simple_quality_slider.setRange(1, 100)
        start_q = self.quality_slider.value() if hasattr(self, "quality_slider") else DEFAULT_QUALITY
        self.simple_quality_slider.setValue(start_q)
        self.simple_quality_label = QLabel(str(start_q))
        self.simple_quality_slider.valueChanged.connect(self._on_simple_quality_changed)
        self._simple_quality_row = slider_control(
            self.simple_quality_slider, self.simple_quality_label,
            value_width=44,
            tooltip="Jakość kompresji (1–100). Im niżej, tym mniejszy plik. Poniżej 70% PNG schodzi na PNG-8, "
                    "przezroczystość zostaje.",
        )
        fmt_grid.add_row("Jakość", self._simple_quality_row)
        fmt_lay.addWidget(fmt_grid)
        self._refresh_simple_retail_rows()

        # Film → GIF — rząd pojawia się dopiero, gdy na liście jest film
        video_grid = FormGrid(label_w=SIMPLE_LABEL_W, label_name="simpleLabel", vgap=SIMPLE_ROW_GAP[0])
        self.simple_video_tile = video_grid
        # Dwie drogi (pigułki, jak format) i JEDNO pole liczbowe z jawną etykietą (S81): płynnie → klatki na sekundę,
        # ULTRA → liczba zatrzymań. Klucz pigułki = wartość ``FormatOptions.video_mode``.
        self.simple_video_mode = PillGroup([[
            ("smooth", "Płynnie", "Klatki rozłożone równo w czasie. Im więcej klatek na sekundę, tym płynniejszy i większy GIF."),
            ("ultra", "ULTRA", "Zostaje kadr początkowy i miejsca, w których obraz stoi najdłużej.\n"
                               "GIF trwa tyle co film, a plik jest wielokrotnie mniejszy."),
        ]], multi=False)
        self.simple_video_mode.set_value(self._format_opts.video_mode if self._format_opts.video_mode in ("smooth", "ultra") else "smooth")
        self.simple_video_fps = QSpinBox()
        self.simple_video_fps.setRange(1, 30)
        self.simple_video_fps.setSuffix(" kl/s")
        self.simple_video_fps.setValue(int(round(self._format_opts.video_fps)))
        self.simple_video_fps.setToolTip("Tempo gotowego GIF-a. Mniej klatek na sekundę = mniejszy plik.")
        self.simple_video_fps.setFixedWidth(SIMPLE_VIDEO_SPIN_W)
        mark_large(self.simple_video_fps)
        self.simple_video_frames = QSpinBox()
        self.simple_video_frames.setRange(2, 300)
        self.simple_video_frames.setValue(self._format_opts.video_ultra_frames)
        self.simple_video_frames.setToolTip("Ile zatrzymań zostanie w gotowym GIF-ie.")
        self.simple_video_frames.setFixedWidth(SIMPLE_VIDEO_SPIN_W)
        mark_large(self.simple_video_frames)
        self.simple_video_num_label = QLabel()
        self.simple_video_num_label.setObjectName("fieldLabel")
        video_row = QWidget()
        video_lay = QHBoxLayout(video_row)
        video_lay.setContentsMargins(0, 0, 0, 0)
        video_lay.setSpacing(16)
        video_lay.addWidget(self.simple_video_mode)
        video_lay.addWidget(self.simple_video_num_label)
        video_lay.addWidget(self.simple_video_fps)
        video_lay.addWidget(self.simple_video_frames)
        video_lay.addStretch(1)
        video_grid.add_row(
            "Film → GIF", video_row,
            tooltip="Zdjęcia zostają bez zmian. To ustawienie dotyczy tylko filmów z listy.",
        )
        self.simple_video_mode.changed.connect(self._refresh_simple_video_controls)
        self._refresh_simple_video_controls()
        video_grid.setVisible(False)
        fmt_lay.addWidget(video_grid)
        col.addWidget(fmt_part)

        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.addStretch(1)
        h.addWidget(center, stretch=100)  # kolumna wypełnia szerokość aż do maxWidth, potem centruje
        h.addStretch(1)
        outer_lay.addLayout(h, stretch=1)
        # 2.6.4: większe napisy i odstępy — na niskim ekranie (1366×768) widok się przewija zamiast ściskać listę
        scroll = QScrollArea()
        scroll.setObjectName("simpleScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll.setWidget(outer)
        self._simple_scroll = scroll

        # 4 — Konwertuj: jeden żółty przycisk, pod obszarem przewijania, zawsze widoczny (jak stopka prawego panelu
        # w trybie zaawansowanym); przy niskim ekranie przewijają się tylko części powyżej.
        self.simple_convert_btn = footer_button(
            "Konwertuj", primary=True, slot=lambda: self._start_simple_convert(),
        )
        self.simple_convert_btn.setObjectName("footerConvert")
        self.simple_convert_btn.setFixedHeight(ACTION_H)
        self.simple_convert_btn.setToolTip(
            "Zapisuje zdjęcia w formacie wybranym wyżej („Jak oryginał” = ten sam format). Film zamienia się w GIF-a."
        )
        footer = ActionRow(self.simple_convert_btn)
        footer.setMaximumWidth(SIMPLE_MAX_WIDTH)
        self._simple_footer = footer
        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(0, 0, 0, 0)
        footer_row.addStretch(1)
        footer_row.addWidget(footer, stretch=100)
        footer_row.addStretch(1)
        page = QWidget()
        page.setObjectName("simplePage")
        page_lay = QVBoxLayout(page)
        page_lay.setContentsMargins(0, 0, 0, 0)
        page_lay.setSpacing(DENSITIES[0].section_gap)  # i Konwertuj jest oddzielony od reszty o ~70 px
        page_lay.addWidget(scroll, 1)
        page_lay.addLayout(footer_row)
        self._section_layouts.append(page_lay)
        self._simple_page_lay = page_lay
        return page

    def _apply_header_for_mode(self) -> None:
        """Widoczność elementów paska górnego zależnie od trybu."""
        simple = self._ui_mode == "simple"
        for w in (
            getattr(self, "retail_preset_combo", None),
            getattr(self, "restore_retail_btn", None),
        ):
            if w is not None:
                w.setVisible(not simple)
        if getattr(self, "_app_title_label", None) is not None:
            self._app_title_label.setVisible(simple)
        if getattr(self, "_mode_btn", None) is not None:
            self._mode_btn.setText("Zaawansowany tryb" if simple else "Tryb prosty")
            if self._fit_ready:
                pin_button_min_widths(self.menuWidget())
        self._update_preset_label()  # etykieta „Presety”: tylko tryb zaawansowany i tylko gdy jest miejsce

    def _strip_min_width(self) -> int:
        """Minimum szerokości paska u góry BEZ etykiety „Presety” (ta ustępuje pierwsza, gdy brakuje miejsca)."""
        strip = self.menuWidget()
        width = strip.minimumSizeHint().width()
        lbl = getattr(self, "_preset_lbl", None)
        if lbl is not None and not lbl.isHidden():
            width -= lbl.minimumSizeHint().width() + strip.layout().spacing()
        return width

    def _update_preset_label(self) -> None:
        """Etykieta „Presety” jest tylko podpisem listy sieci (lista ma swój napis) — przy wąskim oknie znika,
        żeby pasek nie wymuszał szerszego okna i nic się w nim nie ucinało."""
        lbl = getattr(self, "_preset_lbl", None)
        if lbl is None:
            return
        if self._ui_mode != "advanced":
            lbl.setVisible(False)
            return
        full = self._strip_min_width() + lbl.minimumSizeHint().width() + self.menuWidget().layout().spacing()
        lbl.setVisible(self.width() >= full)

    def _toggle_ui_mode(self) -> None:
        self._set_ui_mode("advanced" if self._ui_mode == "simple" else "simple")

    def _set_ui_mode(self, mode: str, *, mark_dirty: bool = True) -> None:
        new_mode = "advanced" if mode == "advanced" else "simple"
        switching = new_mode != self._ui_mode
        if switching and self._fit_ready and self.isVisible():
            self.save_manual_window_size()  # rozmiar ręczny trybu, który opuszczamy
        self._ui_mode = new_mode
        simple = self._ui_mode == "simple"
        self._apply_header_for_mode()
        if hasattr(self, "_view_stack"):
            self._view_stack.setCurrentIndex(0 if simple else 1)
            self._place_retail_panel()
        if simple:
            self._sync_simple_from_state()
        if mark_dirty:
            self._mark_dirty()
        if switching and self._fit_ready and self.isVisible():
            self._fit_window(initial=False, mode_switch=True)

    def _sync_simple_from_state(self) -> None:
        """Odśwież kontrolki trybu prostego na podstawie wspólnego stanu."""
        if hasattr(self, "simple_quality_slider") and hasattr(self, "quality_slider"):
            self._syncing_quality = True
            try:
                self.simple_quality_slider.setValue(self.quality_slider.value())
                self.simple_quality_label.setText(str(self.quality_slider.value()))
            finally:
                self._syncing_quality = False
        self._refresh_simple_file_list()
        self._refresh_simple_output()

    def _refresh_simple_file_list(self) -> None:
        if not hasattr(self, "simple_file_list"):
            return
        self.simple_file_list.clear()
        foto_icon = self._row_icon(icon_image_file)
        film_icon = self._row_icon(icon_video_file)
        # Preset sieci z nazwami EAN_rola: w wierszu pliku rola do wyboru i gotowa nazwa (jedna lista, S30)
        rows = getattr(self, "_retail_rows", {}) if self._ean_naming_preset() is not None else {}
        order = list(self._queue)
        if rows:  # najpierw pliki, które zapiszemy, pominięte duplikaty na końcu
            order.sort(key=lambda q: rows.get(q, (q, ""))[1] == SKIP_ROLE)
        for p in order:
            row = rows.get(p)
            item = QListWidgetItem(film_icon if is_video_file(p) else foto_icon, "" if row else p.name)
            item.setData(Qt.UserRole, str(p))
            item.setToolTip(str(p))
            self.simple_file_list.addItem(item)
            if row is not None:
                item.setIcon(QIcon())
                item.setData(OWN_REMOVE_ROLE, True)
                widget = file_row(
                    *row, on_role=self._on_role_changed, compact=True,
                    on_remove=lambda q: QTimer.singleShot(0, lambda: self._remove_paths([q])),
                )
                widget.ensurePolished()  # wysokość listy rozwijanej z QSS, inaczej wiersz ucina jej dół
                for child in widget.findChildren(QWidget):
                    child.ensurePolished()
                hint = widget.sizeHint()
                # + 14 px: QSS simpleFileList::item ma padding 7 px góra i dół, który zjada wysokość widżetu wiersza
                item.setSizeHint(QSize(hint.width(), max(hint.height(), BTN_H + 14) + 14))
                self.simple_file_list.setItemWidget(item, widget)
        self.simple_queue_label.setText(self.queue_label.text())
        empty = not self._queue
        self._simple_empty.setVisible(empty)
        self.simple_file_list.setVisible(not empty)
        self.simple_queue_label.setVisible(not empty)
        self._refresh_simple_video_tile()
        self._refresh_simple_save_info()

    @staticmethod
    def _row_icon(factory, size: int = ROW_ICON_PX) -> QIcon:
        """Ikona z fabryki motywu w żądanym rozmiarze (jeśli fabryka przyjmuje rozmiar), inaczej jej domyślna."""
        try:
            return factory(size)
        except TypeError:
            return factory()

    def _build_drop_empty_state(self) -> QWidget:
        """Pusty stan strefy upuszczania (tryb prosty, lista pusta): ikona folderu, tytuł i podpowiedź, wyśrodkowane."""
        box = QWidget()
        box.setObjectName("dropEmpty")
        box.setMinimumHeight(160)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        lay.addStretch(1)
        icon = QLabel()
        icon.setObjectName("dropEmptyIcon")
        icon.setFixedSize(44, 44)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._drop_empty_icon = icon
        self._refresh_drop_empty_icon()
        lay.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)
        title = QLabel("Upuść tu zdjęcia albo filmy")
        title.setObjectName("dropEmptyTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
        title.setWordWrap(True)
        lay.addWidget(title)
        hint = QLabel("…albo dodaj je przyciskiem")
        hint.setObjectName("dropEmptyHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        hint.setWordWrap(True)
        lay.addWidget(hint)
        lay.addStretch(1)
        return box

    def _refresh_drop_empty_icon(self) -> None:
        icon = getattr(self, "_drop_empty_icon", None)
        if icon is not None:
            icon.setPixmap(self._row_icon(icon_folder_green, 24).pixmap(QSize(24, 24)))

    def _refresh_simple_video_controls(self) -> None:
        """Jedno pole liczbowe, zależne od trybu: płynnie → klatki na sekundę, ULTRA → liczba zatrzymań."""
        ultra = self.simple_video_mode.value() == "ultra"
        self.simple_video_fps.setVisible(not ultra)
        self.simple_video_frames.setVisible(ultra)
        self.simple_video_num_label.setText("Liczba zatrzymań" if ultra else "Klatki na sekundę")

    def _refresh_simple_video_tile(self) -> None:
        """Ustawienia filmu pokazujemy tylko wtedy, gdy na liście naprawdę jest film."""
        tile = getattr(self, "simple_video_tile", None)
        if tile is None:
            return
        show = any(is_video_file(p) for p in self._queue)
        if tile.isHidden() == show:  # zmiana widoczności → wysokość widoku prostego się zmienia
            tile.setVisible(show)
            self._schedule_refit()
        else:
            tile.setVisible(show)

    def _refresh_simple_output(self) -> None:
        """Tryb prosty ma własny folder — nie dziedziczy pola „Wyjście” z zaawansowanego ani z sesji.

        Wcześniej przywracał folder z poprzedniej sesji i po cichu zapisywał tam wyniki.
        """
        if not hasattr(self, "simple_output_edit"):
            return
        folder = self._simple_output_dir
        text = str(folder) if folder else ""
        self.simple_output_edit.setText(text)
        self.simple_output_edit.setCursorPosition(0)
        self.simple_output_edit.setToolTip(text or "Nie wybrano folderu — zapis obok oryginałów.")
        self.simple_output_clear.setVisible(folder is not None)
        self._refresh_simple_save_info()

    @staticmethod
    def _make_save_info_label() -> QLabel:
        """Zdanie o zapisie (S82): wyciszone jak podpowiedź, zawijane."""
        lbl = QLabel()
        lbl.setObjectName("saveInfo")
        lbl.setWordWrap(True)
        lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        return lbl

    def _refresh_simple_save_info(self) -> None:
        """Pod polem „Folder” (tryb prosty): gdzie zapisze i co zrobi z zajętymi nazwami; wołane po zmianie folderu i kolejki."""
        lbl = getattr(self, "simple_save_info_label", None)
        if lbl is not None:
            lbl.setText(simple_save_info(self._simple_output_dir, self._queue))

    def _refresh_advanced_save_info(self, *_args) -> None:
        """To samo w karcie „Zapis plików” (tryb zaawansowany): zależy od przełącznika folderu i „Pytaj przed nadpisaniem”."""
        lbl = getattr(self, "advanced_save_info_label", None)
        if lbl is not None:
            lbl.setText(advanced_save_info(self.output_enabled_cb.isChecked(), self.overwrite_cb.isChecked()))

    def _clear_simple_output(self) -> None:
        self._simple_output_dir = None
        self._refresh_simple_output()

    def _default_browse_dir(self, current: str = "") -> str:
        """Start okna wyboru folderu: bieżący folder → folder pierwszego zdjęcia → Obrazy."""
        for candidate in (current, str(self._queue[0].parent) if self._queue else ""):
            if candidate and Path(candidate).is_dir():
                return candidate
        pictures = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        return pictures or str(Path.home())

    def _on_simple_quality_changed(self, v: int) -> None:
        self.simple_quality_label.setText(str(v))
        if self._syncing_quality:
            return
        # jedno źródło prawdy — suwak zaawansowany (aktualizuje _format_opts)
        self._syncing_quality = True
        try:
            self.quality_slider.setValue(v)
        finally:
            self._syncing_quality = False

    def _browse_output_simple(self) -> None:
        start = self._default_browse_dir(str(self._simple_output_dir or ""))
        folder = QFileDialog.getExistingDirectory(self, "Folder na gotowe zdjęcia", start)
        if folder:
            self._simple_output_dir = Path(folder)
            log_event("Folder wyjściowy (tryb prosty)", folder)
        self._refresh_simple_output()

    def _simple_format_opts(self) -> FormatOptions:
        quality = self.simple_quality_slider.value()
        video_mode = self._format_opts.video_mode
        video_frames = self._format_opts.video_ultra_frames
        video_fps = self._format_opts.video_fps
        if hasattr(self, "simple_video_mode"):
            video_mode = self.simple_video_mode.value()
            video_frames = self.simple_video_frames.value()
            video_fps = float(self.simple_video_fps.value())
        return replace(
            self._format_opts,
            quality=quality,
            video_mode=video_mode,
            video_ultra_frames=video_frames,
            video_fps=video_fps,
            png_mode="auto",
            png_colors_auto=True,
            lossless=False,
            rgb_bitmap_only=False,
        )

    def _simple_output_path(self, inp: Path, fmt: str, dest_dir: Path | None) -> Path:
        """Cel zapisu: wskazany folder albo obok oryginału (z rozszerzeniem formatu wyjściowego)."""
        if dest_dir is not None:
            return build_output_path(inp, dest_dir, fmt, preserve_structure=False)
        return inp.with_suffix(output_extension(fmt))

    def _resolve_save_conflicts(self, jobs: list[JobSpec], *, ask: bool = True) -> list[JobSpec] | None:
        """Zajęte nazwy (S82): pytanie „zapisz obok z dopiskiem czy nadpisz”. ``None`` = anulowano (nic nie zapisujemy).

        Bez zajętych nazw nie pytamy. ``ask=False`` (tryb zaawansowany z folderem i bez „Pytaj przed nadpisaniem”):
        nadpisujemy bez pytania, jak wcześniej.
        """
        clash = conflicting_indices(jobs)
        if not clash or not ask:
            return jobs
        choice = ask_save_conflict(
            self,
            conflicts=[jobs[i].output_path for i in clash],
            total=len(jobs),
            same_as_source=same_as_source(jobs, clash),
        )
        if choice == SUFFIX:
            return with_suffix_names(jobs, clash)
        if choice == OVERWRITE:
            return jobs
        return None

    def _simple_target_format(self) -> str | None:
        """Format wybrany pigułkami trybu prostego; ``None`` = „Jak oryginał” (format wg pliku wejściowego)."""
        value = self.simple_format_pills.value()
        return None if value == SIMPLE_FORMAT_ORIGINAL else value

    def _start_simple_convert(self) -> None:
        output_format = self._simple_target_format()
        if not self._queue:
            show_warning(self, "Konwersja", "Najpierw dodaj zdjęcia.")
            return
        dest_dir: Path | None = self._simple_output_dir
        if dest_dir is not None:
            try:
                dest_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                show_critical(self, "Błąd", f"Nie można utworzyć folderu:\n{exc}")
                return

        fmt_opts = self._simple_format_opts()
        resize = ResizeOptions(mode=ResizeMode.NONE, scale_percent=100.0, min_longest_enabled=False)
        transforms = TransformOptions()
        spec = self._export_preset()
        snap = self._retail_preset_snapshot
        if spec is not None:
            if not self._check_ean_naming(self._queue) or not self._retail_bg_ready(self._queue):
                return
            output_format = spec.output_format
            transforms = TransformOptions(bg_model=spec.bg_model)  # tło tylko dla plików bez przezroczystości
        elif snap is not None:  # preset sieci bez eksportu wg specyfikacji: jego format, wymiar i jakość
            output_format = snap["output_format"]
            resize = snap["resize"]
            transforms = snap["transforms"]
            fmt_opts = replace(fmt_opts, quality=snap["quality"], jpeg_matte_mode=snap["jpeg_matte_mode"])

        jobs: list[JobSpec] = []
        skipped = 0
        for inp in self._queue:
            fmt = output_format or output_format_for_input(inp)
            if is_video_file(inp):
                if spec is not None:
                    continue  # film nie jest zdjęciem produktu dla sieci
                fmt = "gif"  # film zapisujemy jako animację, niezależnie od wybranej pigułki
            if self._ean_naming_preset() is not None and self._role_for(inp) == SKIP_ROLE:
                skipped += 1
                continue  # duplikat tej samej strony produktu
            out = self._simple_output_path(inp, fmt, dest_dir)
            if self._ean_naming_preset() is not None:
                out = out.with_name(self._retail_output_name(inp, fmt))
            jobs.append(JobSpec(
                input_path=inp,
                output_path=out,
                output_format=fmt,
                resize=resize,
                transforms=transforms,
                metadata=self._metadata,
                format_opts=fmt_opts,
                retail_id=spec.id if spec is not None else "",
            ))
        self._skipped_dupes = skipped
        jobs = self._resolve_save_conflicts(jobs)
        if jobs is None:
            return
        label = f"tryb prosty {output_format}" if output_format else "tryb prosty"
        self._run_jobs(jobs, overwrite=True, log_label=label)

    def _set_convert_controls_enabled(self, enabled: bool) -> None:
        if hasattr(self, "convert_btn"):
            self.convert_btn.setEnabled(enabled)
        if hasattr(self, "simple_convert_btn"):
            self.simple_convert_btn.setEnabled(enabled)
        if hasattr(self, "simple_format_pills"):
            self.simple_format_pills.setEnabled(enabled)

    def _set_progress_visible(self, visible: bool) -> None:
        self._progress_wrap.setVisible(visible)
        self.progress.setVisible(visible)
        self.progress_label.setVisible(visible)

    def _run_jobs(self, jobs: list[JobSpec], *, overwrite: bool, log_label: str | None = None) -> None:
        """Wspólny silnik uruchamiania zadań (overlay + worker + wątek)."""
        if not jobs:
            return
        self._set_convert_controls_enabled(False)
        self._set_progress_visible(False)
        self._batch_cancelled = False
        self._convert_start = time.time()
        self._active_jobs = jobs
        fmts = log_label or "+".join(sorted({j.output_format for j in jobs}))
        log_event("Start konwersji", f"{len(jobs)} zadań, formaty: {fmts}")

        overlay_items = [(j.input_path.name, j.output_format) for j in jobs]
        bg_fast = any(
            j.transforms.remove_background
            and (j.transforms.bg_model or "birefnet-general") == "birefnet-general-lite"
            for j in jobs
        )
        self._conversion_overlay.start_batch(overlay_items, bg_fast_hint=bg_fast)

        parallel = self.parallel_cb.isChecked() if hasattr(self, "parallel_cb") else True
        worker = BatchWorker(jobs, parallel=parallel, overwrite=overwrite)
        worker.progress.connect(self._on_progress)
        worker.file_started.connect(self._on_file_started)
        worker.file_finished.connect(self._on_file_finished)
        worker.finished.connect(self._on_finished)
        worker.error.connect(self._on_batch_error)
        worker.cancelled.connect(self._on_batch_cancelled)
        self._progress_simulator.tick.connect(self._on_simulated_progress)
        self._retire_worker_thread(self._batch_thread)
        self._batch_thread = BatchThread(worker)
        self._batch_thread.start()

    def _retire_worker_thread(self, thread) -> None:
        """Stary wątek (np. po anulowaniu) musi mieć referencję, dopóki nie skończy pracy."""
        if thread is None or not thread.isRunning():
            return
        self._retired_threads.append(thread)
        thread.finished.connect(lambda t=thread: self._drop_retired_thread(t))

    def _drop_retired_thread(self, thread) -> None:
        if thread in self._retired_threads and thread.wait(5000):
            self._retired_threads.remove(thread)
            thread.deleteLater()

    def _build_convert_body(self) -> QWidget:
        splitter = QSplitter(Qt.Horizontal)
        splitter.setObjectName("mainSplitter")
        splitter.setChildrenCollapsible(False)
        self._main_splitter = splitter

        # —— Lewy panel: dwa kafelki na kanwie ——
        left_column = QWidget()
        left_column.setObjectName("leftColumn")
        left_column.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_layout = QVBoxLayout(left_column)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(CARD_GAP)
        self._gap_layouts.append(left_layout)
        self._left_column = left_column

        list_tile, list_layout = make_tile("Lista plików", fill=True)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)
        self.queue_label = QLabel("0 plików")
        self.queue_label.setObjectName("queueCount")
        meta_row.addWidget(self.queue_label)
        meta_row.addStretch()
        sort_lbl = QLabel("Sortuj:")
        sort_lbl.setObjectName("formLabelInline")
        self.sort_combo = style_dropdown(QComboBox())
        self.sort_combo.setMinimumWidth(160)
        self.sort_combo.addItems(["Bez sortowania", "Nazwa A→Z", "Nazwa Z→A", "Rozmiar"])
        self.sort_combo.currentIndexChanged.connect(self._sort_queue)
        meta_row.addWidget(sort_lbl)
        meta_row.addWidget(self.sort_combo)
        list_layout.addLayout(meta_row)


        # 2.6.5: przyciski mają napisy wersalikami (szersze) — jeden rząd, a gdy lewa kolumna jest za wąska,
        # dwa rzędy po dwa; ikony bez napisów dopiero w ostateczności (_update_tool_buttons_for_width).
        tool_box, tool_btns = tool_button_grid([
            ("Dodaj pliki", self._add_files_dialog, icon_plus_green),
            ("Dodaj folder", self._add_folder_dialog, icon_folder_green),
            ("Usuń", self._remove_selected, icon_minus_red),
            ("Wyczyść", self._clear_queue, icon_clear_gray),
        ])
        list_layout.addWidget(tool_box)
        self._left_tool_box = tool_box
        self._left_tool_btns = [(b, b.text()) for b in tool_btns]
        # 2.6.7 (wariant B): cztery przyciski w siatce 2×2, równe kolumny (S48); same ikony tylko w ostateczności.
        arrange_tool_grid(tool_box, tool_btns, 2, equal=True)
        self._tool_state = "grid"
        self._tool_hint_key: tuple | None = None
        self._tool_hints: list[int] = []
        tool_box.installEventFilter(self)

        self.input_tree = InputFileTree(self)
        self.input_tree.setObjectName("inputList")
        self.input_tree.setHeaderLabels(["Nazwa pliku", "Rozmiar"])
        self.input_tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.input_tree.setRootIsDecorated(True)
        self.input_tree.setIconSize(QSize(ROW_ICON_PX, ROW_ICON_PX))
        self.input_tree.setAlternatingRowColors(True)
        hdr = self.input_tree.header()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(0, QHeaderView.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        # Zaznaczony wiersz jest pogrubiony (styl), a szerokość „Rozmiar” liczy się dla zwykłego tekstu — minimum 88 px
        # (dawna szerokość kolumny), inaczej „11 KB” zamieniało się w „11 …” po zaznaczeniu.
        hdr.setMinimumSectionSize(88)
        self.input_tree.setColumnWidth(1, 88)
        self.input_tree.currentItemChanged.connect(self._on_selection_changed)
        self.input_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.input_tree.customContextMenuRequested.connect(self._show_file_context_menu)
        install_remove_support(
            self.input_tree,
            on_remove_index=self._remove_tree_index,
            on_remove_selected=self._remove_selected,
            column=1,
        )
        self.input_tree.setToolTip(
            "Ctrl — zaznacz kilka, Shift — zakres. Delete albo ✕ usuwa z listy (pliku na dysku nie rusza)."
        )
        self.input_tree.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        list_layout.addWidget(self.input_tree, stretch=1)
        # Podgląd to część panelu listy (pod listą, za linią) — wzorzec ma jeden szary blok na ekran, nie dwa.
        list_layout.addWidget(group_separator())
        list_layout.addWidget(self._build_preview_panel())

        left_layout.addWidget(list_tile, stretch=1)

        _splash_pulse()
        splitter.addWidget(left_column)
        _splash_pulse()

        # —— Prawy panel: ustawienia na kanwie ——
        right_column = QWidget()
        right_column.setMinimumWidth(RIGHT_PANEL_MIN_WIDTH)
        right_column.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_layout = QVBoxLayout(right_column)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(CARD_GAP)
        self._gap_layouts.append(right_layout)
        self._right_column = right_column

        settings_scroll = QScrollArea()
        settings_scroll.setObjectName("settingsScroll")
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        settings_body = self._build_settings_panel()
        settings_scroll.setWidget(settings_body)
        self._settings_scroll = settings_scroll
        right_layout.addWidget(settings_scroll, stretch=1)

        progress_wrap = QWidget()
        progress_col = QVBoxLayout(progress_wrap)
        progress_col.setContentsMargins(0, 0, 0, 0)
        progress_col.setSpacing(4)
        self.progress_label = QLabel("")
        self.progress_label.setObjectName("progressStatus")
        self.progress_label.setVisible(False)
        self.progress = QProgressBar()
        self.progress.setObjectName("mainProgress")
        self.progress.setVisible(False)
        self.progress.setFixedHeight(18)
        self.progress.setTextVisible(False)
        self.progress.setFormat("")
        progress_col.addWidget(self.progress_label)
        progress_col.addWidget(self.progress)
        # 2.6.5: bez paska postępu nie ma też pustego wiersza (dodatkowy odstęp 16 px nad „Konwertuj”).
        progress_wrap.setVisible(False)
        self._progress_wrap = progress_wrap
        right_layout.addWidget(progress_wrap)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(8)
        action_row.addStretch(1)
        self.convert_btn = footer_button("Konwertuj", primary=True, slot=self._start_convert)
        self.convert_btn.setObjectName("footerConvert")
        self.convert_btn.setMinimumWidth(200)
        self.convert_btn.setFixedHeight(ACTION_H)
        # 2.6.7 (wariant B): „Zamknij” i „Konwertuj” w jednym rzędzie, ta sama wysokość (S48); Zamknij = przycisk
        # drugorzędny z obrysem (nie link), jedyny z obrysem w tej grupie.
        close_btn = footer_button("Zamknij", primary=False, slot=self.close)
        close_btn.setObjectName("footerOutline")
        close_btn.setMinimumWidth(112)
        close_btn.setFixedHeight(ACTION_H)
        self.close_btn = close_btn
        action_row.addWidget(close_btn)
        action_row.addWidget(self.convert_btn)
        right_layout.addLayout(action_row)

        _splash_pulse()
        splitter.addWidget(right_column)
        _splash_pulse()
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 3)
        splitter.splitterMoved.connect(lambda *_: self._update_tool_buttons_for_width())
        splitter.setSizes(list(DEFAULT_SPLITTER_SIZES))
        splitter.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return splitter

    def _build_preview_panel(self) -> QWidget:
        """Blok podglądu zaznaczonego pliku (bez własnego tła — leży w panelu „Lista plików”)."""
        panel = QWidget()
        panel.setObjectName("previewBlock")
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)

        self.preview_cb = QCheckBox("Podgląd zaznaczonego pliku")
        self.preview_cb.setObjectName("previewToggle")
        self.preview_cb.setChecked(True)
        self.preview_cb.setToolTip(UI_TOOLTIPS["preview"])
        self.preview_cb.toggled.connect(self._on_preview_toggled)
        outer.addWidget(self.preview_cb)

        body = QWidget()
        body.setObjectName("previewBody")
        self._preview_body = body
        body_row = QHBoxLayout(body)
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(10)

        self.preview_label = QLabel()
        self.preview_label.setObjectName("previewBox")
        self.preview_label.setFixedSize(112, 112)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setScaledContents(False)
        body_row.addWidget(self.preview_label, 0, Qt.AlignmentFlag.AlignTop)

        meta_col = QVBoxLayout()
        meta_col.setContentsMargins(0, 0, 0, 0)
        meta_col.setSpacing(4)
        meta_hint = QLabel("Nazwa, rozmiar i folder źródłowy")
        meta_hint.setObjectName("previewHint")
        meta_hint.setWordWrap(True)
        self.size_info = QLabel("Zaznacz plik na liście")
        self.size_info.setObjectName("previewMeta")
        self.size_info.setWordWrap(True)
        self.size_info.setAlignment(Qt.AlignmentFlag.AlignTop)
        meta_col.addWidget(meta_hint)
        meta_col.addWidget(self.size_info, stretch=1)
        body_row.addLayout(meta_col, stretch=1)

        outer.addWidget(body)
        return panel

    def _on_preview_toggled(self, checked: bool) -> None:
        self._mark_dirty()
        self._preview_body.setVisible(checked)
        self._schedule_refit()
        if checked:
            self._on_selection_changed(self.input_tree.currentItem(), None)
        else:
            self.preview_label.clear()
            self.size_info.setText("Podgląd wyłączony")

    def _build_settings_panel(self) -> QWidget:
        """Prawa kolumna trybu zaawansowanego (warianty B + C, 2.6.7): szary panel z białymi kartami sekcji.

        Karty: Format i jakość | Tło i warianty | Wymiary | Zapis plików. Każda ma siatkę etykieta | pole (przy wąskiej
        szerokości etykieta nad polem) i da się ją zwinąć do tytułu i jednej linii podsumowania; stan zwinięcia jest
        zapamiętany w ustawieniach (``ui/collapsed_sections``). Kolory (liczba kolorów PNG/GIF) i Kadr to wiersze
        w kartach Format i jakość / Wymiary, widoczne tylko wtedy, gdy mają sens (jak dawne kafelki).
        """
        body = QFrame()
        body.setObjectName("cardPanel")
        self._settings_body = body
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        root = QVBoxLayout(body)
        root.setSpacing(CARD_GAP)
        root.setContentsMargins(16, 16, 16, 16)
        self._gap_layouts.append(root)
        self._card_panel_layout = root
        collapsed = load_collapsed_sections()

        def make_card(key: str, title: str, tooltip: str) -> tuple[SectionCard, FormGrid]:
            card = SectionCard(key, title, tooltip=tooltip)
            card.set_collapsed(key in collapsed, emit=False)
            card.collapsedChanged.connect(self._on_card_collapsed)
            grid = FormGrid()
            card.body_layout.addWidget(grid)
            self._cards[key] = card
            root.addWidget(card)
            return card, grid

        # —— EAN i nazwy plików (tylko preset sieci z nazwami EAN_rola, np. Rossmann) ——
        # Panel wspólny z trybem prostym (_place_retail_panel); prawa kolumna, bo lewa jest za wąska na role plików.
        self._retail_card = SectionCard(
            "retail_names", "EAN i nazwy plików", tooltip="EAN produktu i rola każdego zdjęcia: z nich powstają nazwy plików",
        )
        self._retail_slot_adv = QVBoxLayout()
        self._retail_slot_adv.setContentsMargins(0, 0, 0, 0)
        self._retail_card.body_layout.addLayout(self._retail_slot_adv)
        self._retail_card.setVisible(False)
        root.addWidget(self._retail_card)

        # —— Format i jakość ——
        card_fmt, self._format_grid = make_card(
            "format", "Format i jakość", "Rozszerzenie, jakość i — dla PNG / GIF — liczba kolorów",
        )
        self.format_combo = FormatPills()
        self.format_combo.selectionChanged.connect(self._on_formats_changed)
        self.fmt_wrap = self.format_combo  # wyłączany razem z ustawieniami przy trybie wizek
        self._format_grid.add_row(
            "Rozszerzenie", self.format_combo, tooltip=UI_TOOLTIPS["extension"], top_pad=11,  # równo ze środkiem 1. rzędu pigułek
        )
        self.settings_btn = QPushButton("Ustawienia…")
        self.settings_btn.setObjectName("btnSecondary")
        self.settings_btn.setMinimumHeight(BTN_H)
        self.settings_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.settings_btn.setToolTip(
            "Szczegóły rozszerzenia: PNG-8/24, tło JPG, kompresja GIF, kadrowanie i opcje zaawansowane."
        )
        self.settings_btn.clicked.connect(self._open_format_settings)
        card_fmt.add_header_action(self.settings_btn)

        self.quality_slider = WheelSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(0, 100)
        self.quality_slider.setValue(DEFAULT_QUALITY)
        self.quality_slider.valueChanged.connect(self._on_quality_changed)
        self.quality_label = QLabel(str(DEFAULT_QUALITY))
        self._format_grid.add_row(
            "Jakość",
            slider_control(self.quality_slider, self.quality_label, value_width=44, tooltip=UI_TOOLTIPS["quality"]),
            tooltip=UI_TOOLTIPS["quality"],
        )

        self.png_colors_slider = WheelSlider(Qt.Orientation.Horizontal)
        self.png_colors_slider.setRange(24, 256)
        self.png_colors_slider.setValue(256)
        self.png_colors_slider.valueChanged.connect(self._on_png_colors_changed)
        self.png_colors_label = QLabel("256")
        colors_slider_row = slider_control(
            self.png_colors_slider,
            self.png_colors_label,
            value_width=44,
            tooltip=UI_TOOLTIPS["color_count"],
        )
        colors_extras = QHBoxLayout()
        colors_extras.setContentsMargins(0, 0, 0, 0)
        colors_extras.setSpacing(8)
        colors_extras.addWidget(colors_slider_row, stretch=1)
        self.png_colors_auto_cb = QCheckBox("Z jakości")
        self.png_colors_auto_cb.setToolTip(UI_TOOLTIPS["color_count"])
        self.png_colors_auto_cb.toggled.connect(self._on_png_colors_auto)
        self.png_colors_slider.setEnabled(False)
        colors_extras.addWidget(self.png_colors_auto_cb)
        colors_wrap = QWidget()
        colors_wrap.setLayout(colors_extras)
        self._colors_row = colors_wrap
        self._format_grid.add_row("Liczba kolorów", colors_wrap, tooltip=UI_TOOLTIPS["color_count"])

        # —— Tło i warianty ——
        _card_bg, bg_grid = make_card("background", "Tło i warianty", "Usuwanie tła, segregowanie i sekwencja wizek")
        self.remove_bg_cb = QCheckBox("Usuń tło")
        self.remove_bg_cb.setToolTip(UI_TOOLTIPS["remove_background"])
        self.remove_bg_cb.toggled.connect(self._on_remove_bg_toggled)
        self.bg_model_combo = QComboBox()
        self.bg_model_combo.setObjectName("bgModelCombo")
        self.bg_model_combo.setMinimumWidth(150)
        self.bg_model_combo.addItem("Najlepsza jakość", "birefnet-general")
        self.bg_model_combo.setItemData(0, UI_TOOLTIPS["bg_model_general"], Qt.ItemDataRole.ToolTipRole)
        self.bg_model_combo.addItem("Szybko", "birefnet-general-lite")
        self.bg_model_combo.setItemData(1, UI_TOOLTIPS["bg_model_lite"], Qt.ItemDataRole.ToolTipRole)
        self.bg_model_combo.setToolTip(UI_TOOLTIPS["bg_model_combo"])
        self.bg_model_combo.setCurrentIndex(0)
        self.bg_model_combo.currentIndexChanged.connect(self._on_bg_model_changed)
        style_dropdown(self.bg_model_combo)
        remove_row = QWidget()
        remove_lay = QHBoxLayout(remove_row)
        remove_lay.setContentsMargins(0, 0, 0, 0)
        remove_lay.setSpacing(12)
        remove_lay.addWidget(self.remove_bg_cb)
        remove_lay.addWidget(self.bg_model_combo, stretch=1)
        bg_grid.add_row("Usuwanie tła", remove_row, tooltip=UI_TOOLTIPS["remove_background"])
        self.segregate_cb = QCheckBox("Segreguj do podfolderów")
        self.segregate_cb.setChecked(False)
        self.segregate_cb.setToolTip(UI_TOOLTIPS["segregate"])
        self.wiz_sequence_cb = QCheckBox("Sekwencja wizek (XL/L/S/SKLEP)")
        self.wiz_sequence_cb.setToolTip(UI_TOOLTIPS["wiz"])
        self.wiz_sequence_cb.toggled.connect(self._on_wiz_mode_changed)
        variants = QWidget()
        variants_lay = QVBoxLayout(variants)
        variants_lay.setContentsMargins(0, 0, 0, 0)
        variants_lay.setSpacing(6)
        variants_lay.addWidget(self.segregate_cb)
        variants_lay.addWidget(self.wiz_sequence_cb)
        bg_grid.add_row("Warianty", variants)

        # —— Wymiary ——
        _card_dims, self._dims_grid = make_card("dimensions", "Wymiary", "Skala, własny format i kadr przycięcia")
        self.size_combo = style_dropdown(QComboBox())
        self.size_combo.setToolTip(UI_TOOLTIPS["dimension_format"])
        self.size_combo.currentIndexChanged.connect(self._on_size_preset_changed)
        self.delete_preset_btn = QPushButton()
        self.delete_preset_btn.setObjectName("iconBtn")  # S7: przycisk samą ikoną, kwadrat jak pole obok
        set_themed_icon(self.delete_preset_btn, icon_minus_red)
        self.delete_preset_btn.setFixedSize(BTN_H, BTN_H)
        self.delete_preset_btn.setToolTip("Usuń własny preset wymiarów")
        self.delete_preset_btn.clicked.connect(self._delete_custom_size_preset)
        self.delete_preset_btn.setEnabled(False)
        format_row = QWidget()
        format_row_layout = QHBoxLayout(format_row)
        format_row_layout.setContentsMargins(0, 0, 0, 0)
        format_row_layout.setSpacing(6)
        format_row_layout.addWidget(self.size_combo, stretch=1)
        format_row_layout.addWidget(self.delete_preset_btn)
        self._dims_grid.add_row("Format", format_row, tooltip=UI_TOOLTIPS["dimension_format"])

        self.scale_slider = WheelSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(1, 100)
        self.scale_slider.setValue(100)
        self.scale_slider.valueChanged.connect(self._on_scale_changed)
        self.scale_label = QLabel("100%")
        self._dims_grid.add_row(
            "Skala",
            slider_control(self.scale_slider, self.scale_label, value_width=52, tooltip=UI_TOOLTIPS["scale"]),
            tooltip=UI_TOOLTIPS["scale"],
        )

        min_control = QWidget()
        min_row = QHBoxLayout(min_control)
        min_row.setContentsMargins(0, 0, 0, 0)
        min_row.setSpacing(6)
        self.min_longest_cb = QCheckBox("Min. najdłuższa krawędź")
        self.min_longest_cb.setChecked(False)
        self.min_longest_cb.setToolTip(UI_TOOLTIPS["min_longest"])
        self.min_longest_cb.toggled.connect(self._on_min_longest_toggled)
        min_row.addWidget(self.min_longest_cb)
        self.min_longest_edit = WheelIntLineEdit("1080", min_val=1, max_val=16384, step=10)
        self.min_longest_edit.setObjectName("minLongestEdit")
        self.min_longest_edit.setValidator(QIntValidator(1, 16384, self))
        self.min_longest_edit.setPlaceholderText("1080 px")
        self.min_longest_edit.setToolTip(UI_TOOLTIPS["min_longest_px"])
        self.min_longest_edit.setMaximumWidth(72)
        self.min_longest_edit.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.min_longest_edit.textChanged.connect(self._on_min_longest_text_changed)
        min_row.addWidget(self.min_longest_edit)
        px_lbl = QLabel("px")
        px_lbl.setObjectName("hintLabel")
        min_row.addWidget(px_lbl)
        min_row.addStretch(1)

        custom_control = QWidget()
        custom_row = QHBoxLayout(custom_control)
        custom_row.setContentsMargins(0, 0, 0, 0)
        custom_row.setSpacing(6)
        self.custom_format_cb = QCheckBox("Własny format")
        self.custom_format_cb.setChecked(False)
        self.custom_format_cb.setToolTip(UI_TOOLTIPS["custom_format"])
        self.custom_format_cb.toggled.connect(self._on_custom_format_toggled)
        custom_row.addWidget(self.custom_format_cb)
        self.custom_w_edit = WheelIntLineEdit("1200", min_val=1, max_val=16384, step=10)
        self.custom_w_edit.setObjectName("customFormatW")
        self.custom_w_edit.setValidator(QIntValidator(1, 16384, self))
        self.custom_w_edit.setMaximumWidth(64)
        self.custom_w_edit.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.custom_w_edit.setToolTip(UI_TOOLTIPS["custom_format_dims"])
        self.custom_w_edit.textChanged.connect(self._on_custom_format_dims_changed)
        custom_row.addWidget(self.custom_w_edit)
        custom_row.addWidget(QLabel("×"))
        self.custom_h_edit = WheelIntLineEdit("1200", min_val=1, max_val=16384, step=10)
        self.custom_h_edit.setObjectName("customFormatH")
        self.custom_h_edit.setValidator(QIntValidator(1, 16384, self))
        self.custom_h_edit.setMaximumWidth(64)
        self.custom_h_edit.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.custom_h_edit.setToolTip(UI_TOOLTIPS["custom_format_dims"])
        self.custom_h_edit.textChanged.connect(self._on_custom_format_dims_changed)
        custom_row.addWidget(self.custom_h_edit)
        custom_row.addWidget(QLabel("px"))
        custom_row.addStretch(1)

        limits = QWidget()
        limits_col = QVBoxLayout(limits)
        limits_col.setContentsMargins(0, 0, 0, 0)
        limits_col.setSpacing(6)
        limits_col.addWidget(min_control)
        limits_col.addWidget(custom_control)
        self._dims_grid.add_row("Ograniczenia", limits)

        self.crop_anchor_picker = CropAnchorPicker()
        self.crop_anchor_picker.setToolTip(UI_TOOLTIPS["crop_anchor"])
        self.crop_anchor_picker.anchorChanged.connect(self._on_crop_anchor_changed)
        self._dims_grid.add_row("Kadr", self.crop_anchor_picker, tooltip=UI_TOOLTIPS["crop_anchor"])

        # —— Zapis plików ——
        _card_save, save_grid = make_card("save", "Zapis plików", "Folder wyjściowy i opcje wsadowe")
        out_section = QWidget()
        out_section.setToolTip(UI_TOOLTIPS["output_dir"])
        out_section_layout = QVBoxLayout(out_section)
        out_section_layout.setContentsMargins(0, 0, 0, 0)
        out_section_layout.setSpacing(8)

        self.output_enabled_cb = QCheckBox("Zapisz do folderu wyjściowego")
        self.output_enabled_cb.setChecked(False)
        self.output_enabled_cb.setToolTip(UI_TOOLTIPS["output_enabled"])
        self.output_enabled_cb.toggled.connect(self._on_output_enabled_toggled)
        out_section_layout.addWidget(self.output_enabled_cb)

        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setObjectName("outputDirEdit")
        self.output_dir_edit.setPlaceholderText(
            "Dodaj zdjęcia, potem kliknij „Aktualizuj ścieżkę”"
        )
        self.output_dir_edit.setToolTip(UI_TOOLTIPS["output_dir"])
        self.output_dir_edit.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.output_dir_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.output_dir_edit.setMinimumHeight(BTN_H)
        self.output_dir_edit.setReadOnly(True)
        self.output_dir_edit.setEnabled(False)
        out_section_layout.addWidget(self.output_dir_edit)

        path_btn_row = QHBoxLayout()
        path_btn_row.setContentsMargins(0, 0, 0, 0)
        path_btn_row.setSpacing(8)
        self.update_output_btn = QPushButton("Aktualizuj ścieżkę")
        self.update_output_btn.setObjectName("btnUpdatePath")
        set_themed_icon(self.update_output_btn, action_icon_refresh_path)
        self.update_output_btn.setToolTip(UI_TOOLTIPS["output_update_path"])
        self.update_output_btn.setMinimumHeight(BTN_H)
        mark_quiet(self.update_output_btn)  # S13: oba przyciski pary („Aktualizuj ścieżkę”, „Przeglądaj”) są ciche
        self.update_output_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.update_output_btn.clicked.connect(self._update_output_path)
        path_btn_row.addWidget(self.update_output_btn, stretch=1)
        browse_out = browse_button(
            "Przeglądaj",
            tooltip="Wybierz inny folder na gotowe zdjęcia",
            slot=self._browse_output,
        )
        set_themed_icon(browse_out, action_icon_folder_orange)
        browse_out.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        mark_quiet(browse_out)
        path_btn_row.addWidget(browse_out, stretch=1)
        out_section_layout.addLayout(path_btn_row)
        # S82: zdanie o zapisie pod przyciskami folderu (zależy od przełącznika folderu i „Pytaj przed nadpisaniem”)
        self.advanced_save_info_label = self._make_save_info_label()
        out_section_layout.addWidget(self.advanced_save_info_label)

        self._out_row = out_section
        self._out_control = out_section
        save_grid.add_row("Folder", out_section, tooltip=UI_TOOLTIPS["output_dir"])
        self.output_dir_edit.textChanged.connect(self._sync_output_tooltip)
        self._sync_output_tooltip()

        options = QWidget()
        cb_grid = QGridLayout(options)
        cb_grid.setHorizontalSpacing(16)
        cb_grid.setVerticalSpacing(8)
        cb_grid.setContentsMargins(0, 0, 0, 0)
        cb_grid.setColumnStretch(0, 1)
        cb_grid.setColumnStretch(1, 1)
        for i, (text, attr, tip_key, checked) in enumerate([
            ("Zachowaj strukturę folderów", "preserve_cb", "preserve_structure", True),
            ("Zachowaj datę i godzinę", "keep_dates_cb", "keep_dates", True),
            ("Pytaj przed nadpisaniem", "overwrite_cb", "overwrite", True),
            ("Wiele plików naraz", "parallel_cb", "parallel", True),
        ]):
            cb = QCheckBox(text)
            cb.setChecked(checked)
            cb.setToolTip(UI_TOOLTIPS[tip_key])
            cb.toggled.connect(lambda _v: self._mark_dirty())
            setattr(self, attr, cb)
            cb_grid.addWidget(cb, i // 2, i % 2)
        save_grid.add_row("Opcje", options)
        self.output_enabled_cb.toggled.connect(self._refresh_advanced_save_info)
        self.overwrite_cb.toggled.connect(self._refresh_advanced_save_info)
        self._refresh_advanced_save_info()
        root.addStretch(1)

        self._reload_size_combo(select_id=PRESET_ORIGINAL)
        self._sync_dimensions_ui()
        self._update_palette_controls_visibility()
        self._connect_card_summaries()
        self._refresh_card_summaries()

        self.segregate_cb.toggled.connect(lambda _v: self._mark_dirty())
        self.wiz_sequence_cb.toggled.connect(lambda _v: self._mark_dirty())
        self.output_dir_edit.textChanged.connect(lambda _v: self._mark_dirty())

        self._finalize_checkbox_indicators()

        return body

    # ——— karty sekcji: zwijanie i podsumowania ———
    def _on_card_collapsed(self, _collapsed: bool) -> None:
        """Stan zwinięcia kart zapisujemy od razu (nie dopiero przy zamknięciu — wyłączenie programu nie gubi wyboru)."""
        save_collapsed_sections([k for k, c in self._cards.items() if c.is_collapsed()])
        self._schedule_refit()

    def _connect_card_summaries(self) -> None:
        """Podsumowanie zwiniętej karty odświeża się przy każdej zmianie kontrolek, które opisuje."""
        refresh = self._refresh_card_summaries
        self.format_combo.selectionChanged.connect(refresh)
        self.quality_slider.valueChanged.connect(refresh)
        self.png_colors_slider.valueChanged.connect(refresh)
        self.png_colors_auto_cb.toggled.connect(refresh)
        for cb in (self.remove_bg_cb, self.segregate_cb, self.wiz_sequence_cb, self.min_longest_cb,
                   self.custom_format_cb, self.output_enabled_cb, self.preserve_cb, self.keep_dates_cb,
                   self.overwrite_cb, self.parallel_cb):
            cb.toggled.connect(refresh)
        self.bg_model_combo.currentIndexChanged.connect(refresh)
        self.size_combo.currentIndexChanged.connect(refresh)
        self.scale_slider.valueChanged.connect(refresh)
        self.min_longest_edit.textChanged.connect(refresh)
        self.custom_w_edit.textChanged.connect(refresh)
        self.custom_h_edit.textChanged.connect(refresh)
        self.output_dir_edit.textChanged.connect(refresh)

    def _refresh_card_summaries(self, *_args) -> None:
        """Jedna linia podsumowania na kartę (widoczna tylko po zwinięciu karty)."""
        if not self._cards:
            return
        from inyfinn_resizer.app.widgets.pills import FORMAT_PILL_LABELS

        fmts = " + ".join(FORMAT_PILL_LABELS.get(f, f.upper()) for f in self._selected_formats())
        parts = [fmts, f"jakość {self.quality_slider.value()}"]
        if self._show_colors_tile and not self.png_colors_auto_cb.isChecked():
            parts.append(f"{self.png_colors_slider.value()} kolorów")
        self._cards["format"].set_summary(" · ".join(parts))

        bg = ["Usuwanie tła: " + str(self.bg_model_combo.currentText()).lower()] if self.remove_bg_cb.isChecked() \
            else ["Tło zostaje"]
        bg.append("segreguj do podfolderów" if self.segregate_cb.isChecked() else "bez segregowania")
        bg.append("sekwencja wizek" if self.wiz_sequence_cb.isChecked() else "bez sekwencji wizek")
        self._cards["background"].set_summary(" · ".join(bg))

        if self.custom_format_cb.isChecked():
            dims = [f"własny format {self._custom_format_w()} × {self._custom_format_h()} px"]
        else:
            dims = [str(self.size_combo.currentText() or "Oryginalny")]
        dims.append(f"skala {self.scale_slider.value()}%")
        if self.min_longest_cb.isChecked() and self.min_longest_cb.isEnabled():
            dims.append(f"min. {self._min_longest_px_value()} px")
        self._cards["dimensions"].set_summary(" · ".join(dims))

        out = ["Do folderu wyjściowego" if self.output_enabled_cb.isChecked() else "Obok oryginałów"]
        flags = [
            text for cb, text in (
                (self.preserve_cb, "struktura folderów"),
                (self.keep_dates_cb, "data i godzina"),
                (self.overwrite_cb, "pytanie przed nadpisaniem"),
                (self.parallel_cb, "wiele plików naraz"),
            ) if cb.isChecked()
        ]
        if flags:
            out.append(", ".join(flags))
        self._cards["save"].set_summary(" · ".join(out))

    def _finalize_checkbox_indicators(self) -> None:
        """Odśwież styl wskaźników QCheckBox po zbudowaniu layoutu i nałożeniu motywu."""
        if not hasattr(self, "png_colors_auto_cb"):
            return
        if not self.png_colors_auto_cb.isChecked():
            self.png_colors_auto_cb.setChecked(True)
        for cb in (
            self.png_colors_auto_cb,
            self.min_longest_cb,
            self.custom_format_cb,
            self.remove_bg_cb,
            getattr(self, "preserve_cb", None),
        ):
            if cb is None:
                continue
            style = cb.style()
            style.unpolish(cb)
            style.polish(cb)
            cb.update()

    def _sync_conditional_rows(self) -> None:
        """Wiersze warunkowe kart: „Liczba kolorów” (PNG / GIF) w karcie Format i jakość, „Kadr” w karcie Wymiary.

        Do 2.6.6 były to osobne kafelki przestawiane między dwiema kolumnami (Bento); od 2.6.7 karty stoją w jednej
        kolumnie, a te dwie rzeczy są wierszami siatki — pokazujemy je tylko wtedy, gdy mają sens.
        """
        self._format_grid.set_row_visible(self._colors_row, self._show_colors_tile)
        self._dims_grid.set_row_visible(self.crop_anchor_picker, self._show_crop_tile)
        self._refresh_card_summaries()
        self._schedule_refit()  # liczba wierszy zmienia wysokość panelu (np. PNG ↔ AVIF)

    def _open_rename_dialog(self) -> None:
        dlg = RenameDialog(self._rename, self._queue, self)
        if dlg.exec():
            self._rename = dlg.get_rule()

    def _mark_dirty(self) -> None:
        if not self._programmatic_settings:
            self._settings_dirty = True

    def _on_retail_preset_changed(self, _index: int) -> None:
        preset_id = self.retail_preset_combo.currentData()
        if not preset_id or preset_id == RETAIL_NONE:
            self._active_retail_preset_id = RETAIL_NONE
            self._retail_preset_snapshot = None
            self.restore_retail_btn.setEnabled(False)
            self._refresh_ean(force=True)
            return
        preset = retail_preset_by_id(str(preset_id))
        if preset is None:
            return
        self._active_retail_preset_id = preset.id
        self._retail_preset_snapshot = retail_snapshot_from_preset(preset)
        self._apply_settings_snapshot(self._retail_preset_snapshot)
        self.restore_retail_btn.setEnabled(True)
        self._refresh_ean(force=True)
        self._refresh_simple_save_info()
        log_event("Preset sieci", preset.label)
        self.statusBar().showMessage(f"Preset: {preset.label}", 4000)

    def _ean_naming_preset(self):
        preset = retail_preset_by_id(self._active_retail_preset_id)
        return preset if preset is not None and preset.naming == "ean_role" else None

    def _export_preset(self):
        """Preset sieci z eksportem wg specyfikacji (kadr do treści, limity) albo ``None``."""
        preset = retail_preset_by_id(self._active_retail_preset_id)
        return preset if preset is not None and preset.trim_to_content else None

    def _build_retail_panel(self) -> None:
        self._ean_product_dir: Path | None = None
        self._ean_value = ""
        self._ean_verdict = ("", "ok", [])
        self._file_roles: dict[Path, str] = {}
        panel = RetailNamesPanel()
        panel.ean_edited.connect(self._on_ean_edited)
        panel.ean_chosen.connect(self._on_ean_chosen)
        panel.role_changed.connect(self._on_role_changed)
        panel.setVisible(False)
        self._retail_panel = panel

    def _place_retail_panel(self) -> None:
        """Jeden panel EAN: w trybie prostym pod presetem sieci, w zaawansowanym w karcie „Lista plików”."""
        panel = getattr(self, "_retail_panel", None)
        if panel is None:
            return
        slot = self._retail_slot_simple if self._ui_mode == "simple" else self._retail_slot_adv
        slot.addWidget(panel)
        panel.set_rows_visible(self._ui_mode != "simple")  # tryb prosty: role w wierszach listy plików u góry
        self._show_retail_panel(self._ean_naming_preset() is not None)

    def _show_retail_panel(self, active: bool) -> None:
        self._retail_panel.setVisible(active)
        if hasattr(self, "_retail_card"):  # karta powstaje razem z prawą kolumną
            self._retail_card.setVisible(active)
        if active and self._ui_mode == "simple" and hasattr(self, "_simple_scroll"):
            # Tryb prosty: po wyborze sieci pokaż EAN i nazwy plików (na niskim ekranie są poniżej listy plików)
            QTimer.singleShot(60, lambda: self._simple_scroll.ensureWidgetVisible(self._retail_panel, 0, 24))

    def _image_queue(self) -> list[Path]:
        return [p for p in self._queue if not is_video_file(p)]

    def _resolved_roles(self) -> dict[Path, tuple[str, str]]:
        """Rola i notka każdego zdjęcia z listy: ręczne role zostają, duplikaty tej samej strony program rozstrzyga sam."""
        images = self._image_queue()
        key = (tuple(images), tuple(sorted((str(p), r) for p, r in self._file_roles.items())))
        if getattr(self, "_roles_cache_key", None) != key:
            self._roles_cache_key = key
            self._roles_cache = resolve_roles(images, self._file_roles)
        return self._roles_cache

    def _role_for(self, path: Path) -> str:
        hit = self._resolved_roles().get(path)
        return hit[0] if hit else self._file_roles.get(path, role_from_name(path.name))

    def _refresh_ean(self, *, force: bool = False) -> None:
        """Wpisuje EAN z folderu produktu (karta Excel, plik z EAN, kod kreskowy) i odświeża nazwy plików."""
        panel = getattr(self, "_retail_panel", None)
        if panel is None:
            return
        active = self._ean_naming_preset() is not None
        self._show_retail_panel(active)
        if hasattr(self, "_simple_retail_hint"):
            self._refresh_simple_retail_rows()
        if not active:
            return
        images = self._image_queue()
        product = find_product_dir(images[0]) if images else None
        if force or product != self._ean_product_dir:
            self._ean_product_dir = product
            if images:
                self._apply_ean_result(detect_ean(images))
        self._refresh_retail_files()

    def _apply_ean_result(self, res) -> None:
        self._ean_value = res.ean
        if res.conflict:
            other = next(f for f in res.findings if f.ean != res.ean)
            text = (f"Sprawdź EAN: {res.source} wychodzi {res.ean}, a {other.source} {other.ean}. "
                    "Wybierz właściwy albo wpisz go ręcznie.")
            self._ean_verdict = (text, "warn", [(res.ean, f"Użyj {res.ean}"), (other.ean, f"Użyj {other.ean}")])
        elif res.ean:
            self._ean_verdict = (f"Dobrze: EAN {res.source.split(' (')[0]}.", "ok", [])
        else:
            self._ean_verdict = ("Nie znalazłem EAN w folderze produktu: wpisz go ręcznie.", "bad", [])
        self._retail_panel.verdict.setToolTip("\n".join([f"{f.ean} {f.source}" for f in res.findings] + res.notes))
        self._retail_panel.set_ean(self._ean_value, *self._ean_verdict)

    def _on_ean_chosen(self, ean: str) -> None:
        self._ean_value = ean
        self._ean_verdict = ("Dobrze: EAN wybrany przez Ciebie.", "ok", [])
        self._retail_panel.set_ean(ean, *self._ean_verdict)
        self._refresh_retail_files()

    def _on_ean_edited(self, text: str) -> None:
        self._ean_value = text.strip()
        if ean13_valid(self._ean_value):
            self._ean_verdict = ("Dobrze: EAN wpisany ręcznie.", "ok", [])
        elif len(self._ean_value) < 13:
            self._ean_verdict = (f"EAN ma 13 cyfr, wpisano {len(self._ean_value)}.", "bad", [])
        else:
            self._ean_verdict = ("Źle: ostatnia cyfra (kontrolna) się nie zgadza. Sprawdź numer z kodu kreskowego.",
                                 "bad", [])
        self._retail_panel.set_ean(self._ean_value, *self._ean_verdict)
        self._refresh_retail_files()

    def _on_role_changed(self, path: Path, role: str) -> None:
        self._file_roles[path] = role
        # odśwież po powrocie do pętli zdarzeń: lista rozwijana, która wysłała sygnał, zostanie usunięta
        QTimer.singleShot(0, self._refresh_retail_files)

    def _retail_problems(self, inputs: list[Path]) -> dict[Path, str]:
        """Problem przy pliku: brak roli albo ta sama rola co inny plik (puste = dobrze)."""
        roles = {p: self._role_for(p) for p in inputs}
        problems: dict[Path, str] = {}
        for role, paths in role_collisions(roles).items():
            for p in paths:
                if not role:
                    problems[p] = "Wybierz, co pokazuje to zdjęcie (front, tył...)."
                else:
                    label = ROLE_LABELS.get(role, role)
                    n = len(paths)
                    many = f"{n} pliki mają" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else f"{n} plików ma"
                    problems[p] = f"{many} rolę „{label[:1].upper() + label[1:]}”: zmień rolę jednego z nich."
        return problems

    def _refresh_retail_files(self) -> None:
        images = self._image_queue()
        self._file_roles = {p: r for p, r in self._file_roles.items() if p in images}
        problems = self._retail_problems(images)
        resolved = self._resolved_roles()
        ean = self._ean_value if ean13_valid(self._ean_value) else "EAN"
        rows = []
        for p in images:
            role, note = resolved.get(p, ("", ""))
            target = "nie zapiszę" if role == SKIP_ROLE else output_name(ean, role or "?")
            rows.append((p, role, target, problems.get(p, ""), note))
        rows.sort(key=lambda r: r[1] == SKIP_ROLE)  # najpierw pliki do zapisu, pominięte duplikaty na końcu
        skipped = sum(1 for r in rows if r[1] == SKIP_ROLE)
        saved = len(rows) - skipped
        summary = f"Zapiszę {saved} {_plural(saved, 'plik', 'pliki', 'plików')}"
        if skipped:
            summary += (f", pominę {skipped} {_plural(skipped, 'duplikat', 'duplikaty', 'duplikatów')} "
                        "(mniejsze kopie tych samych stron).")
        else:
            summary += "."
        self._retail_rows = {r[0]: r for r in rows}
        self._retail_panel.set_files(rows, summary if rows else "")
        if self._ui_mode == "simple":
            self._refresh_simple_file_list()

    def _check_ean_naming(self, inputs: list[Path]) -> bool:
        """Przed konwersją: poprawny EAN i każdy plik z inną rolą (bez cichego nadpisywania)."""
        if self._ean_naming_preset() is None:
            return True
        if not ean13_valid(self._ean_value):
            show_warning(self, "EAN", "Wpisz poprawny EAN (13 cyfr) w polu „EAN produktu”.")
            return False
        problems = self._retail_problems([p for p in inputs if not is_video_file(p)])
        if problems:
            lines = [f"{p.name}: {msg}" for p, msg in problems.items()]
            show_warning(self, "Nazwy plików", "\n".join(lines))
            return False
        return True

    def _retail_bg_ready(self, inputs: list[Path]) -> bool:
        """Preset sieci bez tła + plik bez przezroczystości (np. JPG): model usuwania tła musi być pobrany
        PRZED konwersją (pytanie z przyciskiem pobrania, jak „Usuń tło” w trybie zaawansowanym)."""
        spec = self._export_preset()
        if spec is None or spec.output_format == "jpeg":
            return True
        naming = self._ean_naming_preset() is not None
        need = [p for p in inputs if not is_video_file(p) and not (naming and self._role_for(p) == SKIP_ROLE)
                and needs_background_removal(p)]
        if not need:
            return True
        names = ", ".join(p.name for p in need[:3]) + (" …" if len(need) > 3 else "")
        reason = (f"{_plural(len(need), 'Plik', 'Pliki', 'Pliki')} {names} "
                  f"{'nie ma' if len(need) == 1 else 'nie mają'} przezroczystego tła, a {spec.label} chce zdjęć bez tła.\n\n")
        return self._validate_bg_removal_ready(spec.bg_model, reason)

    def _retail_output_name(self, inp: Path, fmt: str) -> str:
        return output_name(self._ean_value, self._role_for(inp), output_extension(fmt))

    def _restore_retail_preset(self) -> None:
        if not self._retail_preset_snapshot:
            return
        self._apply_settings_snapshot(self._retail_preset_snapshot)
        preset = retail_preset_by_id(self._active_retail_preset_id)
        if preset:
            self.statusBar().showMessage(f"Przywrócono preset: {preset.label}", 4000)

    def _apply_settings_snapshot(self, snapshot: dict) -> None:
        self._lock_output_settings()
        self._format_opts = snapshot["format_opts"]
        self._resize = snapshot["resize"]
        self._transforms = snapshot["transforms"]
        self._programmatic_settings = True
        self.format_combo.blockSignals(True)
        self.size_combo.blockSignals(True)
        try:
            fmt_keys = snapshot.get("formats") or [snapshot["output_format"]]
            self.format_combo.apply_format_state(
                fmt_keys,
                alpha_only=bool(snapshot["remove_background"]),
            )
            self.quality_slider.setValue(int(snapshot["quality"]))
            self.quality_label.setText(str(snapshot["quality"]))
            self.png_colors_auto_cb.setChecked(bool(snapshot["png_colors_auto"]))
            self.png_colors_slider.setValue(int(snapshot["png_max_colors"]))
            self.png_colors_slider.setEnabled(not snapshot["png_colors_auto"])
            self.png_colors_label.setText(self._format_color_count_label(int(snapshot["png_max_colors"])))
            self.scale_slider.setValue(int(round(float(snapshot["scale_percent"]))))
            self.scale_label.setText(f"{int(round(float(snapshot['scale_percent'])))}%")
            self.min_longest_cb.setChecked(bool(snapshot["min_longest_enabled"]))
            self.min_longest_edit.setText(str(snapshot["min_longest_px"]))
            self.remove_bg_cb.setChecked(bool(snapshot["remove_background"]))
            model = snapshot.get("bg_model") or "birefnet-general"
            idx = self.bg_model_combo.findData(model)
            if idx >= 0:
                self.bg_model_combo.setCurrentIndex(idx)
            self.segregate_cb.setChecked(bool(snapshot.get("segregate", False)))
            self.wiz_sequence_cb.setChecked(bool(snapshot.get("wiz_sequence", False)))
            self.output_enabled_cb.setChecked(bool(snapshot.get("output_enabled", False)))
            self.preserve_cb.setChecked(bool(snapshot.get("preserve_structure", True)))
            self.keep_dates_cb.setChecked(bool(snapshot.get("keep_dates", True)))
            self.overwrite_cb.setChecked(bool(snapshot.get("overwrite_prompt", True)))
            self.parallel_cb.setChecked(bool(snapshot.get("parallel", True)))
            size_id = snapshot.get("size_preset", PRESET_ORIGINAL)
            self._last_size_preset_id = size_id
            if size_id in self._size_preset_ids:
                self.size_combo.setCurrentIndex(self._size_preset_ids.index(size_id))
            else:
                self._reload_size_combo(select_id=size_id)
            self._format_opts.jpeg_matte_mode = snapshot.get(
                "jpeg_matte_mode", self._format_opts.jpeg_matte_mode
            )
        finally:
            self.format_combo.blockSignals(False)
            self.size_combo.blockSignals(False)
            self._programmatic_settings = False
        self._on_wiz_mode_changed(self.wiz_sequence_cb.isChecked())
        self._on_output_enabled_toggled(self.output_enabled_cb.isChecked())
        self._update_delete_preset_btn()
        self._settings_dirty = False

    def _apply_saved_theme(self) -> None:
        from PySide6.QtWidgets import QApplication

        from inyfinn_resizer.app.themes import apply_theme

        apply_theme(QApplication.instance(), self._theme)
        self._finalize_checkbox_indicators()
        refresh_themed_icons(self)
        self._refresh_item_icons()

    def _refresh_item_icons(self) -> None:
        """Ikony wierszy (drzewo plików i lista trybu prostego) rysujemy od nowa z kolorów aktualnego motywu.

        Powstają raz, przy dodaniu pliku, a ``refresh_themed_icons`` obejmuje tylko przyciski — po przełączeniu
        jasny↔ciemny ikony wierszy zostawały w kolorach poprzedniego motywu.
        """
        foto, film, folder = (self._row_icon(f) for f in (icon_image_file, icon_video_file, icon_folder_green))
        self._refresh_drop_empty_icon()

        def walk(item: QTreeWidgetItem) -> None:
            item.setIcon(0, folder if item.data(0, Qt.UserRole + 1) == "folder" else foto)
            for i in range(item.childCount()):
                walk(item.child(i))

        tree = getattr(self, "input_tree", None)
        if tree is not None:
            for i in range(tree.topLevelItemCount()):
                walk(tree.topLevelItem(i))
        lst = getattr(self, "simple_file_list", None)
        if lst is not None:
            for row in range(lst.count()):
                item = lst.item(row)
                path = item.data(Qt.UserRole)
                item.setIcon(film if path and is_video_file(Path(path)) else foto)

    def _set_theme(self, theme: str) -> None:
        from PySide6.QtWidgets import QApplication

        from inyfinn_resizer.app.themes import apply_theme

        self._theme = theme
        apply_theme(QApplication.instance(), theme)
        save_theme(theme)
        self._finalize_checkbox_indicators()
        refresh_themed_icons(self)
        self._refresh_item_icons()
        self._square_icon_buttons()  # arkusz nałożony od nowa skasował stałe rozmiary przycisków-ikon
        fit_title_heights(self.findChildren(QWidget))
        if hasattr(self, "_theme_toggle"):
            self._theme_toggle.blockSignals(True)
            self._theme_toggle.set_dark(is_dark_theme(theme))
            self._theme_toggle.blockSignals(False)
            self._theme_toggle.update()
        self._sync_theme_actions()
        self._mark_dirty()

    def _reload_size_combo(self, *, select_id: str | None = None) -> None:
        self.size_combo.blockSignals(True)
        self.size_combo.clear()
        self._size_preset_ids = []
        self._custom_preset_payloads = {}
        for label, pid in BUILTIN_PRESETS:
            self.size_combo.addItem(label)
            idx = self.size_combo.count() - 1
            tip = PRESET_TOOLTIPS.get(pid, "")
            if tip:
                self.size_combo.setItemData(idx, tip, Qt.ItemDataRole.ToolTipRole)
            self._size_preset_ids.append(pid)
        for name, pid, payload in load_custom_presets():
            self.size_combo.addItem(f"★ {name}")
            self._size_preset_ids.append(pid)
            self._custom_preset_payloads[pid] = payload
        self.size_combo.addItem("＋ Zapisz własny preset…")
        self._size_preset_ids.append(PRESET_SAVE_CUSTOM)
        target = select_id or self._last_size_preset_id or PRESET_ORIGINAL
        if target in self._size_preset_ids:
            self.size_combo.setCurrentIndex(self._size_preset_ids.index(target))
        self.size_combo.blockSignals(False)
        self._update_delete_preset_btn()

    def _update_delete_preset_btn(self) -> None:
        pid = self._current_size_preset_id()
        self.delete_preset_btn.setEnabled(is_custom_preset(pid))

    def _delete_custom_size_preset(self) -> None:
        pid = self._current_size_preset_id()
        if not is_custom_preset(pid):
            return
        payload = self._custom_preset_payloads.get(pid, {})
        name = str(payload.get("name", pid))
        if not ask_confirm_delete(
            self,
            "Usuń preset",
            f"Czy na pewno usunąć własny preset „{name}”?",
        ):
            return
        if delete_custom_preset(pid):
            log_event("Usunięto preset wymiarów", name)
            self._last_size_preset_id = PRESET_ORIGINAL
            self._reload_size_combo(select_id=PRESET_ORIGINAL)
            self._apply_resize_preset()
            self._mark_dirty()

    def _current_size_preset_id(self) -> str:
        idx = self.size_combo.currentIndex()
        if 0 <= idx < len(self._size_preset_ids):
            return self._size_preset_ids[idx]
        return PRESET_ORIGINAL

    def _sync_output_tooltip(self) -> None:
        text = self.output_dir_edit.text().strip()
        tip = text if text else UI_TOOLTIPS["output_dir"]
        self.output_dir_edit.setToolTip(tip)
        self._out_control.setToolTip(tip)
        self._out_row.setToolTip(tip)

    def _save_custom_size_preset(self) -> None:
        dlg = CustomSizePresetDialog(self._resize, self._transforms, self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            self._reload_size_combo(select_id=self._last_size_preset_id)
            return
        name = dlg.preset_name()
        if not name:
            self._reload_size_combo(select_id=self._last_size_preset_id)
            return
        resize = dlg.get_resize()
        transforms = dlg.get_transforms()
        self._resize = resize
        self._transforms = transforms
        pid = save_custom_preset(name, resize, transforms)
        self._last_size_preset_id = pid
        self._reload_size_combo(select_id=pid)
        self._mark_dirty()
        log_event("Zapis presetu wymiarów", f"{name} — {preset_summary(resize)}")

    def _on_wiz_mode_changed(self, enabled: bool) -> None:
        self.format_combo.setEnabled(not enabled)
        self.settings_btn.setEnabled(not enabled)
        self.fmt_wrap.setEnabled(not enabled)
        self.remove_bg_cb.setEnabled(not enabled)
        self.bg_model_combo.setEnabled(not enabled)
        if enabled:
            self.segregate_cb.setChecked(False)
            self.segregate_cb.setEnabled(False)
            self.remove_bg_cb.setChecked(False)
            self.output_enabled_cb.setEnabled(False)
            self.output_dir_edit.setEnabled(False)
            if hasattr(self, "update_output_btn"):
                self.update_output_btn.setEnabled(False)
            self.convert_btn.setText("Konwertuj wizek")
        else:
            self.segregate_cb.setEnabled(True)
            self.output_enabled_cb.setEnabled(True)
            self._on_output_enabled_toggled(self.output_enabled_cb.isChecked())
            self.convert_btn.setText("Konwertuj")

    def _on_remove_bg_toggled(self, enabled: bool) -> None:
        self._transforms.remove_background = enabled
        self._programmatic_settings = True
        try:
            if enabled:
                current = self.format_combo.selected_formats()
                if not any(f in ("png", "webp", "avif") for f in current):
                    current = ["png"]
                self.format_combo.apply_format_state(current, alpha_only=True)
            else:
                current = self.format_combo.selected_formats()
                if not current or all(f in ("png", "webp", "avif") for f in current):
                    current = ["jpeg"]
                self.format_combo.apply_format_state(current, alpha_only=False)
        finally:
            self._programmatic_settings = False
        self._mark_dirty()

    def _on_bg_model_changed(self, _index: int) -> None:
        data = self.bg_model_combo.currentData()
        if data:
            self._transforms.bg_model = str(data)
            tip = self.bg_model_combo.currentData(Qt.ToolTipRole)
            if tip:
                self.bg_model_combo.setToolTip(str(tip))
        self._mark_dirty()

    def _sync_remove_bg_ui(self) -> None:
        enabled = self._transforms.remove_background
        self.remove_bg_cb.setChecked(enabled)
        model = self._transforms.bg_model or "birefnet-general"
        idx = self.bg_model_combo.findData(model)
        if idx >= 0:
            self.bg_model_combo.setCurrentIndex(idx)
        self.format_combo.apply_format_state(
            self.format_combo.selected_formats() or ["webp"],
            alpha_only=enabled,
        )

    def _on_output_enabled_toggled(self, enabled: bool) -> None:
        if not self._programmatic_settings:
            self._mark_dirty()
        can_edit = enabled and not self.wiz_sequence_cb.isChecked()
        self.output_dir_edit.setEnabled(can_edit)
        self.output_dir_edit.setReadOnly(not can_edit)
        if hasattr(self, "update_output_btn"):
            self.update_output_btn.setEnabled(bool(self._queue or self._folder_queue))

    def _output_path_active(self) -> bool:
        return self.output_enabled_cb.isChecked() and not self.wiz_sequence_cb.isChecked()

    def _lock_output_settings(self) -> None:
        self._output_settings_locked = True
        self._auto_format_pending = False

    def _set_output_format_programmatically(self, fmt: str) -> None:
        self._programmatic_settings = True
        try:
            self.format_combo.set_selected([fmt])
        finally:
            self._programmatic_settings = False

    def _maybe_auto_format_from_first_file(self, path: Path) -> None:
        if self._output_settings_locked or not self._auto_format_pending:
            return
        if len(self._queue) != 1:
            return
        fmt = output_format_for_input(path)
        self._set_output_format_programmatically(fmt)
        self._auto_format_pending = False

    def _on_formats_changed(self) -> None:
        self._update_palette_controls_visibility()
        if not self._programmatic_settings:
            self._lock_output_settings()
            self._mark_dirty()

    def _selected_formats(self) -> list[str]:
        fmts = self.format_combo.selected_formats()
        if not fmts:
            fmts = ["webp"]
        if self._transforms.remove_background:
            from inyfinn_resizer.app.i18n_tooltips import ALPHA_OUTPUT_FORMATS

            fmts = [f for f in fmts if f in ALPHA_OUTPUT_FORMATS] or ["png"]
        return fmts

    def _validate_bg_removal_ready(self, model: str | None = None, reason: str = "") -> bool:
        """``model`` podany = sprawdź ten model bez względu na „Usuń tło” (preset sieci wycina tło sam)."""
        if model is None and not self._transforms.remove_background:
            return True
        from inyfinn_resizer.core.transforms import rmbg_models

        model = model or self._transforms.bg_model or "birefnet-general"
        if model not in rmbg_models.MODELS:
            show_warning(self, "Usuń tło", f"Nieobsługiwany model usuwania tła: {model}")
            return False
        if rmbg_models.is_ready(model):
            return True

        # Od 2.4.8 modele nie są w instalatorze (~200 MB zamiast 2 GB) — pobieramy przy pierwszym użyciu.
        spec = rmbg_models.get_spec(model)
        if not ask_yes_no(
            self,
            "Usuń tło — pobranie modelu",
            reason + f"Usuwanie tła w trybie „{spec.label}” potrzebuje modelu, "
            f"który trzeba jednorazowo pobrać ({spec.size_mb} MB).\n\n"
            "Pobrać teraz? Po pobraniu konwersja ruszy automatycznie.",
        ):
            return False

        from inyfinn_resizer.app.dialogs.model_download_dialog import ModelDownloadDialog

        dialog = ModelDownloadDialog(model, self)
        dialog.exec()
        if rmbg_models.is_ready(model):
            log_event("Model usuwania tła", f"pobrano {model}")
            return True
        if dialog.error:
            log_event("Model usuwania tła", f"{model}: {dialog.error}", status="ERROR")
            show_critical(
                self,
                "Usuń tło",
                "Nie udało się pobrać modelu usuwania tła.\n\n"
                f"{dialog.error}\n\n"
                "Sprawdź połączenie z internetem i spróbuj ponownie.",
            )
        return False

    def _on_quality_changed(self, v: int) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self.quality_label.setText(str(v))
        self._format_opts.quality = v
        if self.png_colors_auto_cb.isChecked():
            self._sync_png_colors_from_quality()
        if self._format_opts.gif_from_quality:
            from inyfinn_resizer.core.quality_map import apply_quality_to_format_opts

            apply_quality_to_format_opts(self._format_opts)

    def _on_scale_changed(self, v: int) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self.scale_label.setText(f"{v}%")
        self._resize.scale_percent = float(v)

    def _on_min_longest_toggled(self, enabled: bool) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self._resize.min_longest_enabled = enabled
        self.min_longest_edit.setEnabled(enabled and self._min_longest_applicable())

    def _on_min_longest_px_changed(self, v: int) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self._resize.min_longest_px = v

    def _min_longest_px_value(self) -> int:
        try:
            return max(1, min(16384, int(self.min_longest_edit.text() or "1080")))
        except ValueError:
            return 1080

    def _on_min_longest_text_changed(self, text: str) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        if text.strip().isdigit():
            self._resize.min_longest_px = int(text)

    def _format_color_count_label(self, value: int) -> str:
        if value >= 256:
            return "Pełna"
        return str(value)

    def _update_palette_controls_visibility(self) -> None:
        fmts = self._selected_formats()
        self._show_colors_tile = any(fmt in ("png", "gif") for fmt in fmts)
        self._sync_conditional_rows()

    def _resize_uses_crop_anchor(self, resize: ResizeOptions | None = None) -> bool:
        opts = resize or self._effective_resize_options()
        return opts.mode in (ResizeMode.FIT_BOX, ResizeMode.CROP_SMART)

    def _min_longest_applicable(self, resize: ResizeOptions | None = None) -> bool:
        if self.custom_format_cb.isChecked():
            return False
        opts = resize or self._resize
        if opts.mode in (ResizeMode.FIT_BOX, ResizeMode.CROP_SMART):
            return False
        if opts.mode == ResizeMode.NONE:
            return True
        return opts.mode == ResizeMode.ONE_SIDE

    def _custom_format_w(self) -> int:
        try:
            return max(1, min(16384, int(self.custom_w_edit.text() or "1200")))
        except ValueError:
            return 1200

    def _custom_format_h(self) -> int:
        try:
            return max(1, min(16384, int(self.custom_h_edit.text() or "1200")))
        except ValueError:
            return 1200

    def _effective_resize_options(self) -> ResizeOptions:
        if self.custom_format_cb.isChecked():
            return ResizeOptions(
                mode=ResizeMode.FIT_BOX,
                box_w=self._custom_format_w(),
                box_h=self._custom_format_h(),
                crop_anchor=self.crop_anchor_picker.value(),
            )
        return self._resize

    def _sync_dimensions_ui(self) -> None:
        custom_on = self.custom_format_cb.isChecked()
        self.custom_w_edit.setEnabled(custom_on)
        self.custom_h_edit.setEnabled(custom_on)
        self.size_combo.setEnabled(not custom_on)
        self.delete_preset_btn.setEnabled(not custom_on and is_custom_preset(self._current_size_preset_id()))

        min_applicable = self._min_longest_applicable()
        self.min_longest_cb.setEnabled(min_applicable)
        self.min_longest_edit.setEnabled(min_applicable and self.min_longest_cb.isChecked())
        if not min_applicable:
            self.min_longest_cb.setToolTip(UI_TOOLTIPS["min_longest_disabled"])
        else:
            self.min_longest_cb.setToolTip(UI_TOOLTIPS["min_longest"])

        uses_crop = self._resize_uses_crop_anchor()
        self._show_crop_tile = uses_crop
        self._sync_conditional_rows()
        if uses_crop:
            anchor = self.crop_anchor_picker.value()
            if self.custom_format_cb.isChecked():
                self._resize = ResizeOptions(
                    mode=ResizeMode.FIT_BOX,
                    box_w=self._custom_format_w(),
                    box_h=self._custom_format_h(),
                    crop_anchor=anchor,
                )
            else:
                self._resize = replace(self._resize, crop_anchor=anchor)

    def _on_custom_format_toggled(self, enabled: bool) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
            self._mark_dirty()
        self._sync_dimensions_ui()

    def _on_custom_format_dims_changed(self, _text: str) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
            self._mark_dirty()
        if self.custom_format_cb.isChecked():
            self._resize = ResizeOptions(
                mode=ResizeMode.FIT_BOX,
                box_w=self._custom_format_w(),
                box_h=self._custom_format_h(),
                crop_anchor=self.crop_anchor_picker.value(),
            )

    def _on_crop_anchor_changed(self, anchor: str) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
            self._mark_dirty()
        self._resize = replace(self._effective_resize_options(), crop_anchor=anchor)

    def _resize_for_job(self) -> ResizeOptions:
        base = self._effective_resize_options()
        min_enabled = (
            self.min_longest_cb.isChecked()
            and self._min_longest_applicable(base)
        )
        return replace(
            base,
            scale_percent=float(self.scale_slider.value()),
            min_longest_enabled=min_enabled,
            min_longest_px=self._min_longest_px_value(),
            crop_anchor=self.crop_anchor_picker.value() if self._resize_uses_crop_anchor(base) else "center",
        )

    def _sync_png_colors_from_quality(self) -> None:
        from inyfinn_resizer.core.compressors.png import png_max_colors_for_quality

        colors = png_max_colors_for_quality(self.quality_slider.value())
        self.png_colors_slider.blockSignals(True)
        self.png_colors_slider.setValue(colors)
        self.png_colors_slider.blockSignals(False)
        self.png_colors_label.setText(self._format_color_count_label(colors))
        self._format_opts.png_max_colors = colors

    def _on_png_colors_changed(self, v: int) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self.png_colors_label.setText(self._format_color_count_label(v))
        self._format_opts.png_max_colors = v

    def _on_png_colors_auto(self, enabled: bool) -> None:
        if not self._programmatic_settings:
            self._lock_output_settings()
        self._mark_dirty()
        self._format_opts.png_colors_auto = enabled
        self.png_colors_slider.setEnabled(not enabled)
        if enabled:
            self._sync_png_colors_from_quality()

    def _format_size(self, path: Path) -> str:
        try:
            kb = path.stat().st_size / 1024
            if kb >= 1024:
                return f"{kb / 1024:.1f} MB"
            return f"{kb:.0f} KB"
        except OSError:
            return "-"

    def _anchor_path_for_output(self) -> Path | None:
        selected = self._selected_file_paths()
        if selected:
            return selected[0]
        if self._queue:
            return self._queue[0]
        if self._folder_queue:
            return self._folder_queue[0]
        return None

    def _suggested_output_dir(self, anchor: Path | None = None) -> Path | None:
        if anchor is None:
            anchor = self._anchor_path_for_output()
        if anchor is None:
            return None
        if anchor.is_file():
            return anchor.parent / CONVERTED_FOLDER_NAME
        return anchor / CONVERTED_FOLDER_NAME

    def _update_output_path(self) -> None:
        suggested = self._suggested_output_dir()
        if suggested is None:
            self.statusBar().showMessage("Najpierw dodaj zdjęcia na listę po lewej", 4000)
            return
        self._output_dir_manual = False
        self._programmatic_settings = True
        try:
            self.output_enabled_cb.setChecked(True)
            self.output_dir_edit.setText(str(suggested))
        finally:
            self._programmatic_settings = False
        self._sync_output_tooltip()
        log_event("Folder wyjściowy (sugestia)", str(suggested))
        self.statusBar().showMessage(f"Folder wyjściowy: {suggested}", 5000)

    def _structure_root_for(self, path: Path) -> Path:
        return self._file_roots.get(path, path.parent)

    def _make_file_item(self, path: Path, *, label: str | None = None) -> QTreeWidgetItem:
        item = QTreeWidgetItem([label or path.name, self._format_size(path)])
        item.setIcon(0, self._row_icon(icon_image_file))
        item.setData(0, Qt.UserRole, str(path))
        item.setData(0, Qt.UserRole + 1, "file")
        item.setToolTip(0, str(path))
        return item

    def _make_folder_item(self, folder: Path) -> QTreeWidgetItem:
        item = QTreeWidgetItem([folder.name, "folder"])
        item.setIcon(0, self._row_icon(icon_folder_green))
        item.setData(0, Qt.UserRole, str(folder))
        item.setData(0, Qt.UserRole + 1, "folder")
        item.setToolTip(0, str(folder))
        return item

    def _add_path_to_queue(self, path: Path, *, parent_item: QTreeWidgetItem | None = None) -> None:
        path = path.resolve()
        if path in self._queue:
            return
        self._queue.append(path)
        self._file_roots[path] = path.parent
        item = self._make_file_item(path)
        if parent_item is not None:
            parent_item.addChild(item)
        else:
            self.input_tree.addTopLevelItem(item)
        if self._base_root is None:
            self._base_root = path.parent
        self._maybe_auto_format_from_first_file(path)
        self._update_queue_label()

    def _import_batch_folder(self, folder: Path) -> None:
        folder = folder.resolve()
        if folder in self._folder_queue:
            return
        self._folder_queue.append(folder)
        folder_item = self._make_folder_item(folder)
        for f in sorted(folder.rglob("*")):
            if not f.is_file() or not is_image_file(f):
                continue
            f = f.resolve()
            if f in self._queue:
                continue
            self._queue.append(f)
            self._file_roots[f] = folder
            rel = f.relative_to(folder)
            child = self._make_file_item(f, label=str(rel))
            folder_item.addChild(child)
        self.input_tree.addTopLevelItem(folder_item)
        folder_item.setExpanded(True)
        if self._base_root is None:
            self._base_root = folder
        if self._queue:
            self._maybe_auto_format_from_first_file(self._queue[0])
        self._update_queue_label()

    def _add_folder_to_queue(self, folder: Path) -> None:
        folder = folder.resolve()
        if folder in self._folder_queue:
            return
        self._folder_queue.append(folder)
        item = self._make_folder_item(folder)
        self.input_tree.addTopLevelItem(item)
        if self._base_root is None:
            self._base_root = folder
        self._update_queue_label()

    def _paths_from_items(self, items: list[QTreeWidgetItem]) -> list[Path]:
        paths = []
        for item in items:
            data = item.data(0, Qt.UserRole)
            if data:
                paths.append(Path(data))
        return paths

    def _item_kind(self, item: QTreeWidgetItem) -> str:
        kind = item.data(0, Qt.UserRole + 1)
        return str(kind) if kind else "file"

    def _add_files_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Wybierz zdjęcia",
            "",
            "Obrazy (*.jpg *.jpeg *.png *.gif *.bmp *.tif *.tiff *.webp *.avif *.heic);;Wszystkie (*.*)",
        )
        for f in files:
            p = Path(f)
            if is_image_file(p):
                self._add_path_to_queue(p)

    def _add_folder_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Wybierz folder ze zdjęciami")
        if not folder:
            return
        root = Path(folder)
        if self.wiz_sequence_cb.isChecked():
            self._add_folder_to_queue(root)
            return
        self._import_batch_folder(root)

    def _handle_dropped_urls(self, urls) -> None:
        for url in urls:
            p = Path(url.toLocalFile())
            if not p.exists():
                continue
            if p.is_dir():
                if self.wiz_sequence_cb.isChecked():
                    self._add_folder_to_queue(p)
                else:
                    self._import_batch_folder(p)
            elif p.is_file() and is_image_file(p):
                self._add_path_to_queue(p)

    def _selected_file_paths(self) -> list[Path]:
        paths: list[Path] = []
        for item in self.input_tree.selectedItems():
            if self._item_kind(item) != "file":
                continue
            data = item.data(0, Qt.UserRole)
            if data:
                paths.append(Path(data))
        return paths

    def _show_file_context_menu(self, pos) -> None:
        item = self.input_tree.itemAt(pos)
        if item is None:
            return
        if item not in self.input_tree.selectedItems():
            self.input_tree.setCurrentItem(item)

        selected = self.input_tree.selectedItems()
        files = self._selected_file_paths()
        folders = [item for item in selected if self._item_kind(item) == "folder"]

        menu = QMenu(self)
        if files:
            label = "Konwertuj zaznaczone"
            if len(files) == 1:
                label = "Konwertuj ten plik"
            menu.addAction(label, self._start_convert_selected)
            menu.addSeparator()
        if files or folders:
            menu.addAction("Usuń zaznaczone", self._remove_selected)
            menu.addSeparator()
        if len(files) == 1:
            menu.addAction("Otwórz lokalizację pliku", self._open_selected_in_explorer)
            menu.addAction("Kopiuj ścieżkę", self._copy_selected_path)
        elif len(folders) == 1 and not files:
            menu.addAction("Otwórz folder", self._open_selected_in_explorer)
            menu.addAction("Kopiuj ścieżkę", self._copy_selected_path)
        elif files:
            menu.addAction("Kopiuj ścieżki", self._copy_selected_path)
        if self.input_tree.topLevelItemCount() > 1:
            menu.addSeparator()
            menu.addAction("Zaznacz wszystkie", self.input_tree.selectAll)

        if not menu.actions():
            return
        menu.exec(self.input_tree.viewport().mapToGlobal(pos))

    def _open_selected_in_explorer(self) -> None:
        items = self.input_tree.selectedItems()
        if not items:
            return
        path = Path(items[0].data(0, Qt.UserRole))
        if not path.exists():
            show_warning(self, "Eksplorator", "Ścieżka nie istnieje.")
            return
        target = path if path.is_dir() else path.parent
        os.startfile(str(target))

    def _copy_selected_path(self) -> None:
        items = self.input_tree.selectedItems()
        if not items:
            return
        lines = []
        for item in items:
            data = item.data(0, Qt.UserRole)
            if data:
                lines.append(str(data))
        if lines:
            QGuiApplication.clipboard().setText("\n".join(lines))

    def _browse_output(self) -> None:
        start = self._default_browse_dir(self.output_dir_edit.text().strip())
        folder = QFileDialog.getExistingDirectory(self, "Folder wyjściowy", start)
        if folder:
            self.output_enabled_cb.setChecked(True)
            self._output_dir_manual = True
            self.output_dir_edit.setText(folder)
            log_event("Folder wyjściowy", folder)

    def _remove_files_for_folder(self, folder: Path) -> None:
        to_remove = [f for f in self._queue if self._file_roots.get(f) == folder]
        for f in to_remove:
            self._queue.remove(f)
            self._file_roots.pop(f, None)

    def _remove_selected(self) -> None:
        self._remove_tree_items(self.input_tree.selectedItems())

    def _remove_tree_index(self, index) -> None:
        item = self.input_tree.itemFromIndex(index)
        if item is not None:
            self._remove_tree_items([item])

    def _iter_tree_items(self):
        stack = [self.input_tree.topLevelItem(i) for i in range(self.input_tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            yield item
            stack.extend(item.child(i) for i in range(item.childCount()))

    def _remove_paths(self, paths: list[Path]) -> None:
        """Usuwa pliki z kolejki (tryb prosty) — ta sama ścieżka co w drzewie trybu zaawansowanego."""
        wanted = {str(p) for p in paths}
        items = [
            it for it in self._iter_tree_items()
            if self._item_kind(it) == "file" and it.data(0, Qt.UserRole) in wanted
        ]
        self._remove_tree_items(items)
        leftovers = [p for p in paths if p in self._queue]
        for p in leftovers:
            self._queue.remove(p)
            self._file_roots.pop(p, None)
        if leftovers:
            self._update_queue_label()

    def _remove_simple_index(self, index) -> None:
        data = index.data(Qt.UserRole)
        if data:
            self._remove_paths([Path(data)])

    def _remove_simple_selected(self) -> None:
        paths = [Path(it.data(Qt.UserRole)) for it in self.simple_file_list.selectedItems() if it.data(Qt.UserRole)]
        if paths:
            self._remove_paths(paths)

    def _show_simple_context_menu(self, pos) -> None:
        items = self.simple_file_list.selectedItems()
        if not items:
            item = self.simple_file_list.itemAt(pos)
            if item is None:
                return
            item.setSelected(True)
            items = [item]
        menu = QMenu(self)
        n = len(items)
        menu.addAction(f"Usuń z listy ({n})" if n > 1 else "Usuń z listy", self._remove_simple_selected)
        menu.addAction("Zaznacz wszystkie", self.simple_file_list.selectAll)
        first = items[0].data(Qt.UserRole)
        if first:
            menu.addSeparator()
            menu.addAction("Pokaż w folderze", lambda p=first: reveal_in_explorer(Path(p)))
        menu.exec(self.simple_file_list.viewport().mapToGlobal(pos))

    def _remove_tree_items(self, items: list) -> None:
        # Najpierw ścieżki, potem zdejmowanie z drzewa — obiekty Qt znikają przy takeChild.
        entries = [(Path(it.data(0, Qt.UserRole)), self._item_kind(it), it) for it in items]
        for p, kind, item in entries:
            if kind == "folder":
                if p in self._folder_queue:
                    self._folder_queue.remove(p)
                self._remove_files_for_folder(p)
            elif p in self._queue:
                self._queue.remove(p)
                self._file_roots.pop(p, None)
        for _p, _kind, item in entries:
            try:
                parent = item.parent()
            except RuntimeError:
                continue  # rodzic (folder) usunięty wcześniej w tej samej partii
            if parent is not None:
                parent.removeChild(item)
                if parent.childCount() == 0 and self._item_kind(parent) == "folder":
                    folder = Path(parent.data(0, Qt.UserRole))
                    if folder in self._folder_queue:
                        self._folder_queue.remove(folder)
                    idx = self.input_tree.indexOfTopLevelItem(parent)
                    if idx >= 0:
                        self.input_tree.takeTopLevelItem(idx)
            else:
                idx = self.input_tree.indexOfTopLevelItem(item)
                if idx >= 0:
                    self.input_tree.takeTopLevelItem(idx)
        if not self._queue and not self._folder_queue:
            self._output_dir_manual = False
            self.output_dir_edit.clear()
        self._update_queue_label()

    def _clear_queue(self) -> None:
        self._queue.clear()
        self._folder_queue.clear()
        self._file_roots.clear()
        self._base_root = None
        self._output_dir_manual = False
        self.input_tree.clear()
        self.output_dir_edit.clear()
        self._update_queue_label()
        self.preview_label.clear()
        self.size_info.clear()

    def _sort_queue(self) -> None:
        idx = self.sort_combo.currentIndex()
        if idx == 0:
            return
        items: list[tuple[Path, QTreeWidgetItem]] = []
        for i in range(self.input_tree.topLevelItemCount()):
            item = self.input_tree.topLevelItem(i)
            data = item.data(0, Qt.UserRole)
            if data:
                items.append((Path(data), item))
        if idx == 1:
            items.sort(key=lambda x: x[0].name.lower())
        elif idx == 2:
            items.sort(key=lambda x: x[0].name.lower(), reverse=True)
        elif idx == 3:
            items.sort(key=lambda x: x[0].stat().st_size if x[0].is_file() else 0, reverse=True)
        self.input_tree.clear()
        self._queue = []
        for path, _ in items:
            self._add_path_to_queue(path)

    def _update_queue_label(self) -> None:
        self._refresh_ean()
        n_files = len(self._queue)
        n_folders = len(self._folder_queue)
        if hasattr(self, "update_output_btn"):
            self.update_output_btn.setEnabled(bool(n_files or n_folders))
        if n_folders and not n_files:
            word = "folder" if n_folders == 1 else ("foldery" if 2 <= n_folders % 10 <= 4 else "folderów")
            self.queue_label.setText(f"{n_folders} {word}")
            self._refresh_simple_file_list()
            return
        word = "plik" if n_files == 1 else ("pliki" if 2 <= n_files % 10 <= 4 and (n_files % 100 < 10 or n_files % 100 >= 20) else "plików")
        extra = f", {n_folders} folderów" if n_folders else ""
        self.queue_label.setText(f"{n_files} {word}{extra}")
        self._refresh_simple_file_list()

    def _on_selection_changed(self, current: QTreeWidgetItem | None, _previous) -> None:
        if not self.preview_cb.isChecked():
            return
        if current is None:
            self.preview_label.clear()
            self.size_info.setText("Zaznacz plik na liście")
            return
        if self._item_kind(current) == "folder":
            path = Path(current.data(0, Qt.UserRole))
            self.preview_label.clear()
            self.size_info.setText(f"Folder wizek:\n{breakable_path(path)}")
            return
        data = current.data(0, Qt.UserRole)
        if not data:
            return
        path = Path(data)
        pix = QPixmap(str(path))
        if not pix.isNull():
            self.preview_label.setPixmap(
                pix.scaled(112, 112, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        self.size_info.setText(f"{path.name}\n{self._format_size(path)}\n{breakable_path(path.parent)}")

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        self._handle_dropped_urls(event.mimeData().urls())
        event.acceptProposedAction()

    def _open_format_settings(self) -> None:
        self._lock_output_settings()
        fmt = self.format_combo.first_selected()
        dlg = FormatSettingsDialog(
            fmt,
            self._format_opts,
            self,
            resize=self._resize,
            transforms=self._transforms,
        )
        if dlg.exec():
            self._format_opts = dlg.get_options()
            self._resize = dlg.get_resize()
            self._transforms = dlg.get_transforms()
            self._last_size_preset_id = PRESET_ORIGINAL
            self._reload_size_combo(select_id=PRESET_ORIGINAL)
            self._mark_dirty()

    def _update_advanced_summary(self) -> None:
        """Zachowane dla kompatybilności sesji — zaawansowane są w zakładce ustawień formatu."""
        return

    def _on_size_preset_changed(self) -> None:
        if self._programmatic_settings:
            pid = self._current_size_preset_id()
            if pid != PRESET_SAVE_CUSTOM:
                self._last_size_preset_id = pid
            self._update_delete_preset_btn()
            return
        self._lock_output_settings()
        idx = self.size_combo.currentIndex()
        if idx < 0 or idx >= len(self._size_preset_ids):
            return
        pid = self._size_preset_ids[idx]
        if pid == PRESET_SAVE_CUSTOM:
            self._save_custom_size_preset()
            return
        payload = self._custom_preset_payloads.get(pid)
        self._apply_resize_preset()
        self._last_size_preset_id = pid
        self._update_delete_preset_btn()
        self._mark_dirty()

    def _preserve_bg_transform_fields(self, transforms: TransformOptions) -> TransformOptions:
        return replace(
            transforms,
            remove_background=self.remove_bg_cb.isChecked(),
            bg_model=str(self.bg_model_combo.currentData() or "birefnet-general"),
            bg_alpha_matting=True,
            bg_post_process_mask=True,
        )

    def _apply_resize_preset(self) -> None:
        if self.custom_format_cb.isChecked():
            self._sync_dimensions_ui()
            return
        pid = self._current_size_preset_id()
        if pid == PRESET_SAVE_CUSTOM:
            return
        payload = self._custom_preset_payloads.get(pid)
        resize, preset_transforms = apply_size_preset(pid, custom_payload=payload)
        self._resize = resize
        if is_custom_preset(pid) and payload and payload.get("transforms"):
            self._transforms = self._preserve_bg_transform_fields(preset_transforms)
        else:
            self._transforms = self._preserve_bg_transform_fields(self._transforms)
        self._sync_dimensions_ui()

    def _apply_size_preset(self) -> None:
        self._apply_resize_preset()

    def _prepare_output_for_convert(self, inputs: list[Path]) -> bool:
        if self.wiz_sequence_cb.isChecked():
            return True
        if not self._output_path_active():
            return True
        explicit = self.output_dir_edit.text().strip()
        if explicit:
            self._output_layout = "single"
            return True
        self._output_layout = "beside"
        return True

    def _output_dir_for_input(self, inp: Path, queue: list[Path], explicit_out: str) -> Path:
        if explicit_out:
            return Path(explicit_out)
        root = self._structure_root_for(inp)
        return root / CONVERTED_FOLDER_NAME

    def _build_jobs(self, inputs: list[Path] | None = None) -> list[JobSpec]:
        queue = inputs if inputs is not None else self._queue
        use_output = self._output_path_active()
        explicit_out = self.output_dir_edit.text().strip() if use_output else ""
        formats = self._selected_formats()
        segregate = use_output and self.segregate_cb.isChecked() and len(formats) > 1
        self._apply_size_preset()
        self._format_opts.quality = self.quality_slider.value()

        jobs = []
        spec = self._export_preset()
        retail_id = spec.id if spec is not None else ""
        if spec is not None:
            formats = [spec.output_format]  # specyfikacja sieci ma jeden format (Rossmann: PNG)
        ean_naming = self._ean_naming_preset() is not None
        self._skipped_dupes = 0
        for fmt in formats:
            for inp in queue:
                if use_output:
                    out_dir = self._output_dir_for_input(inp, queue, explicit_out)
                else:
                    out_dir = inp.parent
                if ean_naming and self._role_for(inp) == SKIP_ROLE:
                    self._skipped_dupes += 1
                    continue  # duplikat tej samej strony produktu
                if ean_naming:
                    out = out_dir / self._retail_output_name(inp, fmt)
                elif self._rename.enabled:
                    name = preview_rename([inp], self._rename, fmt)[0][1]
                    if segregate:
                        sub = output_extension(fmt).lstrip(".").lower() or fmt.lower()
                        out = out_dir / sub / name
                    else:
                        out = out_dir / name
                else:
                    out = build_output_path(
                        inp, out_dir, fmt,
                        base_root=self._structure_root_for(inp) if use_output else None,
                        preserve_structure=use_output and self.preserve_cb.isChecked(),
                        segregate_by_extension=segregate,
                    )
                jobs.append(JobSpec(
                    input_path=inp,
                    output_path=out,
                    output_format=fmt,
                    resize=self._resize_for_job(),
                    transforms=self._transforms,
                    metadata=self._metadata,
                    format_opts=self._format_opts,
                    retail_id=retail_id,
                ))
        return jobs

    def _start_convert_selected(self) -> None:
        paths = self._selected_file_paths()
        if not paths:
            show_warning(self, "Konwersja", "Zaznacz co najmniej jeden plik.")
            return
        self._start_convert_subset(paths)

    def _start_convert_subset(self, inputs: list[Path]) -> None:
        if self.wiz_sequence_cb.isChecked():
            show_warning(
                self,
                "Konwersja",
                "Przy sekwencji wizek użyj przycisku Konwertuj dla całej listy.",
            )
            return
        if not self.format_combo.selected_formats():
            show_warning(self, "Konwersja", "Zaznacz co najmniej jeden format wyjściowy.")
            return
        if not self._validate_bg_removal_ready():
            return
        if not self._prepare_output_for_convert(inputs):
            return
        if not self._check_ean_naming(inputs) or not self._retail_bg_ready(inputs):
            return
        jobs = self._build_jobs(inputs=inputs)
        # Bez folderu wyjściowego pytamy zawsze, z folderem tylko przy „Pytaj przed nadpisaniem” (S82).
        jobs = self._resolve_save_conflicts(jobs, ask=not self._output_path_active() or self.overwrite_cb.isChecked())
        if not jobs:
            return

        preset = self._current_size_preset_id()
        self._run_jobs(
            jobs,
            overwrite=True,
            log_label=f"{'+'.join(self._selected_formats())}, preset: {preset}",
        )

    def _on_overlay_abort(self) -> None:
        if not self._batch_thread or not self._batch_thread.isRunning():
            self._conversion_overlay.finish()
            self._set_convert_controls_enabled(True)
            return
        if not ask_yes_no(
            None,
            "Przerwać konwersję?",
            "Czy na pewno chcesz przerwać konwersję?\n"
            "Bieżący plik może się jeszcze zapisać. Reszta kolejki odpada.",
        ):
            return
        self._batch_cancelled = True
        self._batch_thread.request_cancel()
        self._progress_simulator.stop()
        self._conversion_overlay.finish()
        self.statusBar().showMessage("Przerywanie konwersji…")
        log_event("Konwersja przerwana", f"{len(self._active_jobs)} zadań", status="WARN")

    def _on_batch_cancelled(self) -> None:
        self._batch_cancelled = True

    def _on_simulated_progress(self, index: int, percent: int, phase: str) -> None:
        if index < len(self._active_jobs):
            job = self._active_jobs[index]
            self._conversion_overlay.set_file_state(
                index,
                state=phase,
                percent=percent,
            )
        eta = self._progress_simulator.estimate_remaining_sec()
        self._conversion_overlay.set_eta_seconds(eta)

    def _on_file_started(self, index: int, phase: str) -> None:
        if index >= len(self._active_jobs):
            return
        job = self._active_jobs[index]
        bg = job.transforms.remove_background
        self._progress_simulator.start_file(
            index,
            bg_removal=bg,
            bg_model=job.transforms.bg_model or "birefnet-general",
        )
        detail = phase
        if bg:
            model_label = (
                "najlepsza jakość"
                if job.transforms.bg_model == "birefnet-general"
                else "szybko"
            )
            detail = f"Usuwanie tła · {model_label}"
        self._conversion_overlay.set_file_state(
            index,
            state=phase,
            percent=5,
            detail=detail,
            force=True,
        )
        eta = self._progress_simulator.estimate_remaining_sec()
        self._conversion_overlay.set_eta_seconds(eta)

    def _on_file_finished(self, index: int, status: str, message: str) -> None:
        self._progress_simulator.complete_file(index)
        ok = status == "OK"
        state = "Gotowe" if ok else "Błąd"
        detail = message[:120] if message and not ok else "Zapisano"
        self._conversion_overlay.set_file_state(
            index,
            state=state,
            percent=100 if ok else None,
            detail=detail,
            force=True,
        )
        self._conversion_overlay.set_eta_seconds(None)

    def _on_batch_error(self, message: str) -> None:
        log_event("Błąd konwersji", message, status="ERROR")
        self._set_convert_controls_enabled(True)
        self._progress_simulator.stop()
        self._conversion_overlay.finish()
        self._active_jobs = []
        show_critical(self, "Błąd", message)

    def _start_convert(self) -> None:
        if self.wiz_sequence_cb.isChecked():
            self._start_wiz_convert()
            return
        if not self._queue:
            show_warning(self, "Konwersja", "Lista plików jest pusta.")
            return
        if not self.format_combo.selected_formats():
            show_warning(self, "Konwersja", "Zaznacz co najmniej jeden format wyjściowy.")
            return
        if not self._validate_bg_removal_ready():
            return
        self._start_convert_subset(self._queue)

    def _start_wiz_convert(self) -> None:
        paths = list(self._folder_queue) + self._queue
        if not paths:
            show_warning(
                self,
                "Sekwencja wizek",
                "Dodaj foldery (lub pliki w folderach docelowych) do listy.",
            )
            return
        folders = discover_wiz_folders(paths)
        if not folders:
            show_warning(
                self,
                "Sekwencja wizek",
                "Nie znaleziono folderów z plikami PNG/JPG.",
            )
            return

        if not ask_yes_no(
            self,
            "Sekwencja wizek",
            f"Przetworzyć {len(folders)} folder(ów) in-place?\n"
            "Pliki zostaną nadpisane w miejscu (bootstrap + kompresja).",
        ):
            return

        self.convert_btn.setEnabled(False)
        self._set_progress_visible(True)
        self.progress.setMaximum(len(folders))
        self.progress.setValue(0)
        self.progress_label.setText("Przygotowanie…")
        self._convert_start = time.time()
        log_event("Start sekwencji wizek", f"{len(folders)} folderów, jakość {self.quality_slider.value()}%")

        worker = WizWorker(folders, self.quality_slider.value())
        self._retire_worker_thread(self._wiz_thread)
        self._wiz_thread = WizThread(worker)
        worker.progress.connect(self._on_progress)
        worker.finished.connect(self._on_wiz_finished)
        worker.error.connect(self._on_wiz_error)
        self._wiz_thread.start()

    def _on_wiz_error(self, message: str) -> None:
        log_event("Błąd sekwencji wizek", message, status="ERROR")
        show_critical(self, "Błąd", message)

    def _on_wiz_finished(self, results) -> None:
        elapsed = time.time() - self._convert_start
        self.convert_btn.setEnabled(True)
        self._set_progress_visible(False)
        ok = sum(1 for r in results if r.status.value == "OK")
        err = len(results) - ok
        log_event(
            "Koniec sekwencji wizek",
            f"OK {ok}/{len(results)}, błędy {err}, {elapsed:.1f}s",
            status="OK" if err == 0 else "WARN",
        )
        self.statusBar().showMessage(f"Wizki gotowe — {ok}/{len(results)} folderów w {elapsed:.1f} s")
        dlg = WizResultsDialog(results, elapsed, self)
        dlg.exec()

    def _on_progress(self, current: int, total: int, name: str) -> None:
        self._conversion_overlay.set_overall(current, total)
        if total and current >= total:
            pct = 100
            line = f"Zakończono {current}/{total} ({pct}%) — {name}"
        elif total and current <= 0:
            pct = 0
            line = f"Przetwarzanie {name}…"
        else:
            pct = int(100 * current / total)
            line = f"Przetwarzanie {current}/{total} ({pct}%) — {name}"
        self.statusBar().showMessage(line)

    def _on_finished(self, results) -> None:
        elapsed = time.time() - self._convert_start
        self._set_convert_controls_enabled(True)
        self._progress_simulator.stop()
        self._conversion_overlay.set_overall(len(results), max(len(results), len(self._active_jobs)))
        self._conversion_overlay.finish()
        self._active_jobs = []
        if self._batch_cancelled:
            self.statusBar().showMessage("Konwersja przerwana przez użytkownika")
            if results:
                dlg = ResultsDialog(results, elapsed, self)
                dlg.exec()
            return
        ok = sum(1 for r in results if r.status.value == "OK")
        err = len(results) - ok
        log_event(
            "Koniec konwersji",
            f"OK {ok}/{len(results)}, błędy {err}, {elapsed:.1f}s",
            status="OK" if err == 0 else "WARN",
        )
        skipped = getattr(self, "_skipped_dupes", 0)
        tail = f", pominięte duplikaty: {skipped}" if skipped else ""
        self.statusBar().showMessage(f"Gotowe \u2014 {ok}/{len(results)} plików w {elapsed:.1f} s{tail}")
        self._skipped_dupes = 0
        dlg = ResultsDialog(results, elapsed, self)
        dlg.exec()

    def _load_preset(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wczytaj ustawienia", "", "JSON (*.json)")
        if path:
            self._lock_output_settings()
            data = load_preset(Path(path))
            applied = apply_preset(data)
            self._format_opts = applied["format_opts"]
            self._resize = applied["resize"]
            self._transforms = applied["transforms"]
            self._programmatic_settings = True
            try:
                self.quality_slider.setValue(self._format_opts.quality)
                self.png_colors_auto_cb.setChecked(self._format_opts.png_colors_auto)
                self.png_colors_slider.setValue(self._format_opts.png_max_colors)
                self.png_colors_slider.setEnabled(not self._format_opts.png_colors_auto)
                self.png_colors_label.setText(
                    self._format_color_count_label(self._format_opts.png_max_colors)
                )
                self.scale_slider.setValue(int(round(self._resize.scale_percent)))
                self.scale_label.setText(f"{int(round(self._resize.scale_percent))}%")
                self.min_longest_cb.setChecked(self._resize.min_longest_enabled)
                self.min_longest_edit.setText(str(self._resize.min_longest_px))
                self.format_combo.set_selected([applied["output_format"]])
            finally:
                self._programmatic_settings = False
            log_event("Wczytano preset JSON", path)

    def _save_preset(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz ustawienia", "", "JSON (*.json)")
        if path:
            fmt = self.format_combo.first_selected()
            data = settings_to_dict(
                fmt, self._format_opts, self._resize, self._transforms,
                self._metadata, self._rename, self._batch,
            )
            save_preset(Path(path), data)
            log_event("Zapisano preset JSON", path)

    def _check_updates_manual(self) -> None:
        if not UpdateManager.is_supported():
            show_info(
                self,
                "Aktualizacje",
                "Automatyczne aktualizacje działają w wersji EXE (portable).\n"
                "Uruchom zbudowaną aplikację InyfinnPhotoResizer.exe.",
            )
            return
        self._update_manager.open_manual_dialog()

    def _about(self) -> None:
        show_about(
            self,
            "Inyfinn Photo Resizer",
            f"Inyfinn Photo Resizer {__version__}\n\n"
            "Wsadowa konwersja i kompresja zdjęć.\n"
            "WebP, AVIF, HEIC, GIF i inne formaty.",
        )

    def closeEvent(self, event) -> None:
        persist_all(self)
        if self._settings_dirty:
            auto_save_profile_rotating(snapshot_from_window(self))
        super().closeEvent(event)
