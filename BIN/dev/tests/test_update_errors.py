"""Błąd aktualizacji po ludzku i okna skryptu aktualizacji."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from inyfinn_resizer.utils.update_apply import _build_script_body
from inyfinn_resizer.utils.update_config import RELEASES_PAGE_URL
from inyfinn_resizer.utils.update_errors import FALLBACK, friendly_update_error


@pytest.mark.parametrize(
    ("raw", "needle"),
    [
        ("<urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed>", "bezpiecznego"),
        ("HTTP Error 403: rate limit exceeded", "za dużo zapytań"),
        ("<urlopen error timed out>", "internet"),
        ("Proces nie może uzyskać dostępu do pliku „llvmlite.dll”, ponieważ jest używany przez inny proces.", "otwarty"),
    ],
)
def test_friendly_update_error(raw: str, needle: str):
    assert needle in friendly_update_error(raw)


def test_friendly_update_error_fallback():
    assert friendly_update_error("coś dziwnego") == FALLBACK


def test_script_offers_manual_download_and_parses(tmp_path: Path):
    body = _build_script_body(
        zip_path=tmp_path / "a.zip", install_root=tmp_path, version="9.9.9",
        launcher=tmp_path / "x.exe", package_dir=tmp_path / "pkg", log_path=tmp_path / "l.log", layout="flat",
    )
    assert f"$ReleasesUrl = '{RELEASES_PAGE_URL}'" in body
    assert "Show-DkErrorDialog" in body and "New-DkProgressForm" in body
    # Cudzysłowy drukarskie PowerShell traktuje jak zwykłe: nie mogą trafić do skryptu.
    code = [ln for ln in body.splitlines() if not ln.lstrip().startswith("#")]
    assert not any("”" in ln or "„" in ln for ln in code)
    ps = shutil.which("powershell")
    if ps is None:
        pytest.skip("brak PowerShell")
    script = tmp_path / "t.ps1"
    script.write_text(body, encoding="utf-8-sig")
    check = (
        "$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile("
        f"'{script}',[ref]$null,[ref]$e); $e.Count"
    )
    out = subprocess.run([ps, "-NoProfile", "-Command", check], capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "0", out.stdout + out.stderr
