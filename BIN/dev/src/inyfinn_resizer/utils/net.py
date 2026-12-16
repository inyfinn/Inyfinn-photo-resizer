"""HTTPS z certyfikatami, które działają też na świeżym Windows."""

from __future__ import annotations

import ssl
import urllib.request

_CTX: ssl.SSLContext | None = None


def ssl_context() -> ssl.SSLContext:
    """Zbiór certyfikatów certifi + magazyn Windows.

    Sam magazyn Windows nie wystarcza: na świeżym systemie (Windows Sandbox, 16.12.2026) nie ma jeszcze certyfikatu
    głównego GitHuba, bo Windows dociąga go dopiero przy pierwszym użyciu przez własne API, a Python tego nie robi.
    Sprawdzanie aktualizacji kończyło się wtedy błędem CERTIFICATE_VERIFY_FAILED i aktualizacja nigdy się nie pojawiała.
    Magazyn Windows zostaje dla firmowych serwerów pośredniczących z własnym certyfikatem.
    """
    global _CTX
    if _CTX is None:
        ctx = ssl.create_default_context()
        try:
            import certifi

            ctx.load_verify_locations(cafile=certifi.where())
        except Exception:
            pass
        _CTX = ctx
    return _CTX


def urlopen(req, *, timeout: float):
    return urllib.request.urlopen(req, timeout=timeout, context=ssl_context())
