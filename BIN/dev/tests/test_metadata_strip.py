"""2.6.13: domyślnie bez danych zdjęcia (EXIF/XMP/IPTC/miniatury), kolory przez sRGB, TIFF z profilem."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image, ImageCms

from inyfinn_resizer.core.job import FormatOptions, JobSpec
from inyfinn_resizer.core.pipeline import _init_vips, process_job

if not _init_vips():  # pyvips ładuje libvips z BIN/dev/tools — najpierw ścieżki środowiska
    pytest.skip("brak libvips", allow_module_level=True)
import pyvips  # noqa: E402

ADOBE_ICC = Path("C:/Windows/System32/spool/drivers/color/AdobeRGB1998.icc")
XMP = (
    b'<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/">'
    b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
    b'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>Zed</dc:creator></rdf:Description></rdf:RDF>'
    b'</x:xmpmeta><?xpacket end="w"?>'
)
IPTC = b"Photoshop 3.0\x008BIM\x04\x04\x00\x00\x00\x00\x00\x0c\x1c\x02\x05\x00\x06TestPh"
COLOR = (146, 0, 160)


def _adobe_icc() -> bytes:
    if not ADOBE_ICC.is_file():
        pytest.skip(f"brak profilu AdobeRGB: {ADOBE_ICC}")
    return ADOBE_ICC.read_bytes()


def _make_source(path: Path, *, size=(300, 100), color=COLOR, orientation=1, icc: bytes | None = None) -> Path:
    exif = Image.Exif()
    exif[0x0112] = orientation
    exif[0x010F] = "TestCam"
    im = Image.new("RGB", size, color)
    base = path.with_name("base_" + path.name)
    im.save(base, quality=95, subsampling=0, exif=exif.tobytes(), **({"icc_profile": icc} if icc else {}))
    v = pyvips.Image.new_from_file(str(base)).copy()
    v.set_type(pyvips.GValue.blob_type, "xmp-data", XMP)
    v.set_type(pyvips.GValue.blob_type, "iptc-data", IPTC)
    v.jpegsave(str(path), Q=95, subsample_mode="off")
    return path


def _convert(src: Path, out: Path, fmt: str, **opts):
    opts.setdefault("quality", 95)
    return process_job(
        JobSpec(input_path=src, output_path=out, output_format=fmt, format_opts=FormatOptions(**opts))
    )


def _convert_or_skip(src: Path, out: Path, fmt: str, **opts) -> Path:
    res = _convert(src, out, fmt, **opts)
    if res.status.value != "OK":
        if fmt in ("heic", "avif"):
            pytest.skip(f"{fmt} nieobsługiwany w tym środowisku: {res.message}")
        raise AssertionError(res.message)
    return out


def _hidden(path: Path) -> list[str]:
    raw = path.read_bytes()
    found = [f for f in ("exif-data", "xmp-data", "iptc-data") if f in pyvips.Image.new_from_file(str(path)).get_fields()]
    for needle in (b"Exif\x00\x00", b"http://ns.adobe.com/xap", b"Photoshop 3.0", b"TestCam"):
        if needle in raw:
            found.append(needle.decode("latin1"))
    return found


FORMATS = ["jpeg", "png", "webp", "avif", "tiff", "heic"]


def test_default_is_strip() -> None:
    assert FormatOptions().keep_metadata is False


@pytest.mark.parametrize("fmt", FORMATS)
def test_no_hidden_data_by_default(tmp_path: Path, fmt: str) -> None:
    src = _make_source(tmp_path / "s.jpg", icc=_adobe_icc() if ADOBE_ICC.is_file() else None)
    out = _convert_or_skip(src, tmp_path / f"o.{'tif' if fmt == 'tiff' else fmt}", fmt)
    assert _hidden(out) == []


# PNG: pngquant/oxipng i tak zdejmują dane (jak do 2.6.12), więc tu tylko JPEG i WebP
@pytest.mark.parametrize("fmt", ["jpeg", "webp"])
def test_keep_metadata_keeps_data(tmp_path: Path, fmt: str) -> None:
    src = _make_source(tmp_path / "s.jpg")
    out = _convert_or_skip(src, tmp_path / f"o.{fmt}", fmt, keep_metadata=True)
    assert _hidden(out) != []


def _as_srgb_pixel(path: Path) -> tuple[int, ...]:
    v = pyvips.Image.new_from_file(str(path))
    if v.get_typeof("icc-profile-data") != 0:
        v = v.icc_transform("srgb", embedded=True)
    return tuple(int(round(x)) for x in v(v.width // 2, v.height // 2)[:3])


def _expected_srgb() -> tuple[int, ...]:
    src = ImageCms.ImageCmsProfile(io.BytesIO(_adobe_icc()))
    out = ImageCms.profileToProfile(
        Image.new("RGB", (4, 4), COLOR), src, ImageCms.createProfile("sRGB"),
        renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode="RGB",
        flags=ImageCms.Flags.BLACKPOINTCOMPENSATION,
    )
    return out.getpixel((2, 2))


@pytest.mark.parametrize("fmt", ["jpeg", "png", "webp", "avif"])
def test_adobe_rgb_color_matches_srgb(tmp_path: Path, fmt: str) -> None:
    src = _make_source(tmp_path / "s.jpg", size=(200, 200), icc=_adobe_icc())
    out = _convert_or_skip(src, tmp_path / f"o.{fmt}", fmt)
    got, want = _as_srgb_pixel(out), _expected_srgb()
    assert max(abs(g - w) for g, w in zip(got, want)) <= 6, (got, want)
    # bez przeliczenia wyszłoby (124,0,156): to jest wada, której pilnuje ten test
    assert got != (124, 0, 156)


def test_exif_orientation_rotates_pixels(tmp_path: Path) -> None:
    src = _make_source(tmp_path / "s.jpg", size=(300, 100), orientation=6)
    out = _convert_or_skip(src, tmp_path / "o.jpg", "jpeg")
    assert Image.open(out).size == (100, 300)


def test_tiff_keeps_icc_drops_exif_xmp(tmp_path: Path) -> None:
    src = _make_source(tmp_path / "s.jpg", icc=_adobe_icc())
    out = _convert_or_skip(src, tmp_path / "o.tif", "tiff")
    v = pyvips.Image.new_from_file(str(out))
    assert v.get_typeof("icc-profile-data") != 0
    assert _hidden(out) == []


def test_png_alpha_survives_and_is_srgb(tmp_path: Path) -> None:
    src = tmp_path / "a.png"
    im = Image.new("RGBA", (80, 80), (146, 0, 160, 0))
    im.paste((146, 0, 160, 255), (0, 0, 40, 80))
    im.save(src, icc_profile=_adobe_icc())
    out = _convert_or_skip(src, tmp_path / "o.png", "png")
    got = Image.open(out).convert("RGBA")
    assert got.getpixel((10, 40))[3] == 255
    assert got.getpixel((70, 40))[3] == 0
    assert "icc_profile" not in Image.open(out).info


def test_dialog_checkbox_drives_keep_metadata(qtbot=None) -> None:
    from PySide6.QtWidgets import QApplication

    from inyfinn_resizer.app.dialogs.format_settings import FormatSettingsDialog

    QApplication.instance() or QApplication([])
    dlg = FormatSettingsDialog("webp", FormatOptions())
    assert dlg.get_options().keep_metadata is False
    dlg._keep_meta.setChecked(True)
    assert dlg.get_options().keep_metadata is True
    dlg._keep_meta.setChecked(False)
    assert dlg.get_options().keep_metadata is False
    dlg.close()


def test_migration_sets_false_once_then_respects_user(tmp_path: Path, monkeypatch) -> None:
    from PySide6.QtCore import QSettings

    from inyfinn_resizer.app import user_settings

    ini = tmp_path / "m.ini"
    monkeypatch.setattr(user_settings, "_settings", lambda: QSettings(str(ini), QSettings.Format.IniFormat))
    monkeypatch.setattr("inyfinn_resizer.core.presets.auto_profiles_dir", lambda: tmp_path / "profiles")
    (tmp_path / "profiles").mkdir()
    prof = tmp_path / "profiles" / "auto-1.json"
    prof.write_text('{"format_opts": {"keep_metadata": true, "quality": 50}}', encoding="utf-8")
    s = user_settings._settings()
    s.setValue("session", {"format_opts": {"keep_metadata": True, "quality": 70}})
    s.sync()

    assert user_settings.migrate_keep_metadata_off() is True
    assert user_settings._settings().value("session")["format_opts"]["keep_metadata"] is False
    assert '"keep_metadata": false' in prof.read_text(encoding="utf-8")

    # użytkownik świadomie włącza → kolejny start nie rusza
    s = user_settings._settings()
    s.setValue("session", {"format_opts": {"keep_metadata": True}})
    s.sync()
    assert user_settings.migrate_keep_metadata_off() is False
    assert user_settings._settings().value("session")["format_opts"]["keep_metadata"] is True


@pytest.mark.parametrize("fmt", ["jpeg", "png", "webp", "avif", "heic", "tiff"])
def test_pillow_fallback_strips_and_converts(tmp_path: Path, fmt: str) -> None:
    from inyfinn_resizer.core.pipeline import _save_pillow_fallback

    src = _make_source(tmp_path / "s.jpg", size=(200, 200), icc=_adobe_icc())
    out = tmp_path / f"o.{'tif' if fmt == 'tiff' else fmt}"
    job = JobSpec(input_path=src, output_path=out, output_format=fmt, format_opts=FormatOptions(quality=95))
    try:
        _save_pillow_fallback(job, out)
    except OSError as exc:
        pytest.skip(f"{fmt}: {exc}")
    if fmt == "heic":  # libvips nie dekoduje HEVC — czytamy Pillow-em
        import pillow_heif

        pillow_heif.register_heif_opener()
        with Image.open(out) as im:
            assert not im.info.get("exif") and not im.info.get("xmp")
            assert max(abs(g - w) for g, w in zip(im.convert("RGB").getpixel((100, 100)), _expected_srgb())) <= 6
        return
    assert _hidden(out) == []
    if fmt != "tiff":
        got, want = _as_srgb_pixel(out), _expected_srgb()
        assert max(abs(g - w) for g, w in zip(got, want)) <= 6, (got, want)
