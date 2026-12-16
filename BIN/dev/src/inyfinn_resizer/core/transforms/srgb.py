"""Przeliczenie na sRGB przed zapisem (JPG, PNG, WebP, AVIF, HEIC) i czyszczenie danych zdjęcia.

Zapis bez profilu ICC (strip) bez wcześniejszego przeliczenia zmienia kolory: AdobeRGB (146,0,160) wygląda
po zapisie jak (124,0,156). Dlatego najpierw ``icc_transform``, dopiero potem usunięcie danych.
TIFF (bywa do druku) tej ścieżki nie używa.
"""

from __future__ import annotations

import io

from PIL import Image, ImageCms

_PIL_META_KEYS = ("icc_profile", "exif", "xmp", "XML:com.adobe.xmp", "photoshop", "iptc", "comment")


def _is_srgb_profile(blob: bytes) -> bool:
    try:
        desc = ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(blob)))
    except Exception:
        return False
    return "srgb" in (desc or "").lower()


def _srgb_profile_bytes() -> bytes:
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def to_srgb_vips(image):
    """Obraz z osadzonym profilem innym niż sRGB → sRGB (relative + BPC); błąd = obraz bez zmian."""
    try:
        if image.get_typeof("icc-profile-data") == 0:
            return image
        if image.interpretation in ("cmyk", "cmyk-alpha"):
            return image
        if _is_srgb_profile(bytes(image.get("icc-profile-data"))):
            return image
        return image.icc_transform("srgb", embedded=True, intent="relative", black_point_compensation=True)
    except Exception:
        return image


def to_srgb_pil(im: Image.Image) -> Image.Image:
    """To samo dla Pillow (RGB/RGBA); alfa przechodzi bez zmian. Wynik niesie profil sRGB w ``info``."""
    icc = im.info.get("icc_profile")
    if not icc or im.mode not in ("RGB", "RGBA") or _is_srgb_profile(icc):
        return im
    try:
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        dst = ImageCms.createProfile("sRGB")
        flags = ImageCms.Flags.BLACKPOINTCOMPENSATION
        rgb = im.convert("RGB") if im.mode == "RGBA" else im
        out = ImageCms.profileToProfile(
            rgb, src, dst, renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode="RGB", flags=flags
        )
        if im.mode == "RGBA":
            out.putalpha(im.getchannel("A"))
        out.info = dict(im.info)
        out.info["icc_profile"] = _srgb_profile_bytes()
        return out
    except Exception:
        return im


def pil_prepare_export(im: Image.Image, *, keep_metadata: bool, keep_icc: bool = False) -> dict:
    """Czyści ``im.info`` z EXIF/XMP/IPTC/ICC (gdy nie zachowujemy) i zwraca argumenty zapisu dla Pillow.

    ``keep_icc`` (TIFF) zostawia sam profil. Przy ``keep_metadata`` zwrócone ``exif`` i ``icc_profile`` trafiają
    do ``save(**kwargs)`` (JPEG i PNG nie czytają ich z ``info``).
    """
    kwargs: dict = {}
    if keep_metadata:
        for key in ("exif", "icc_profile"):
            if im.info.get(key):
                kwargs[key] = im.info[key]
        return kwargs
    icc = im.info.get("icc_profile") if keep_icc else None
    for key in _PIL_META_KEYS:
        im.info.pop(key, None)
    if icc:
        im.info["icc_profile"] = icc
        kwargs["icc_profile"] = icc
    return kwargs
