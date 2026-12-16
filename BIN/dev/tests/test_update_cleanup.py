"""Sprzątanie plików starej wersji po aktualizacji (skrypt PowerShell + ponowienie w programie)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from inyfinn_resizer.utils.update_apply import CLEANUP_PS
from inyfinn_resizer.utils.update_leftovers import retry_leftovers

POWERSHELL = shutil.which("powershell")


def _make(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _run_cleanup(tmp: Path, root: Path, new: Path, old: Path) -> subprocess.CompletedProcess:
    leftovers = tmp / "leftovers.txt"
    script = tmp / "cleanup.ps1"
    script.write_text(
        "$ErrorActionPreference = 'Stop'\n"
        f"$InstallRoot = '{root}'\n"
        f"$LeftoversPath = '{leftovers}'\n"
        f"$LogPath = '{tmp / 'log.txt'}'\n"
        "function Write-Log { param([string]$Message) Add-Content -LiteralPath $LogPath -Value $Message -Encoding UTF8 }\n"
        + CLEANUP_PS
        + f"\nRemove-StaleFiles -NewDir '{new}' -OldDir '{old}'\n",
        encoding="utf-8-sig",
    )
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
        capture_output=True, text=True, timeout=120,
    )


def _fake_install(tmp: Path) -> tuple[Path, Path, Path]:
    root = tmp / "Inyfinn Photo Resizer"
    _make(root / "InyfinnPhotoResizer.exe")
    old = root / "_internal"
    new = tmp / "pkg" / "BIN" / "_internal"
    for i in range(120):
        _make(new / "lib" / f"f{i}.pyd")
        _make(old / "lib" / f"f{i}.pyd", "stara")
    for base in (old, new):
        _make(base / "inyfinn_resizer" / "app.py")
    _make(old / "numba" / "llvmlite.dll")  # pakiet, którego nowa wersja już nie ma
    _make(old / "lib" / "stary.dll")
    return root, new, old


@pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL, reason="PowerShell tylko na Windows")
def test_removes_only_stale_files_and_never_follows_junction(tmp_path: Path) -> None:
    root, new, old = _fake_install(tmp_path)
    precious = tmp_path / "cudze" / "wazne.txt"
    _make(precious)
    subprocess.run(["cmd", "/c", "mklink", "/J", str(old / "link"), str(precious.parent)], check=True,
                   capture_output=True)

    result = _run_cleanup(tmp_path, root, new, old)

    assert result.returncode == 0, result.stderr
    assert not (old / "numba").exists()
    assert not (old / "lib" / "stary.dll").exists()
    assert (old / "lib" / "f0.pyd").is_file()
    assert (old / "inyfinn_resizer" / "app.py").is_file()
    assert (root / "InyfinnPhotoResizer.exe").is_file()
    assert precious.is_file(), "skrypt wszedł w junction i skasował cudzy plik"
    assert not (tmp_path / "leftovers.txt").exists()


@pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL, reason="PowerShell tylko na Windows")
def test_locked_file_goes_to_leftovers_and_does_not_fail(tmp_path: Path) -> None:
    root, new, old = _fake_install(tmp_path)
    locked = old / "lib" / "stary.dll"
    # Otwarty bez FILE_SHARE_DELETE = Windows nie pozwoli go usunąć (jak antywirus trzymający DLL).
    holder = subprocess.Popen(
        [POWERSHELL, "-NoProfile", "-Command",
         f"$f=[IO.File]::Open('{locked}','Open','Read','Read'); Start-Sleep 30"],
    )
    try:
        import time
        time.sleep(3)
        result = _run_cleanup(tmp_path, root, new, old)
    finally:
        holder.kill()
        holder.wait()
    assert result.returncode == 0, result.stderr
    assert not (old / "numba").exists()
    listed = (tmp_path / "leftovers.txt").read_text(encoding="utf-8-sig").splitlines()
    assert [Path(p) for p in listed] == [locked]


@pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL, reason="PowerShell tylko na Windows")
def test_refuses_folder_without_our_program(tmp_path: Path) -> None:
    root, new, old = _fake_install(tmp_path)
    shutil.move(str(old / "inyfinn_resizer"), str(tmp_path / "przeniesione"))
    result = _run_cleanup(tmp_path, root, new, old)
    assert result.returncode == 0, result.stderr
    assert (old / "numba" / "llvmlite.dll").is_file()


def test_retry_leftovers_only_inside_internal(tmp_path: Path) -> None:
    root = tmp_path / "app"
    stale = root / "_internal" / "stary.dll"
    outside = tmp_path / "cudze.txt"
    _make(stale)
    _make(outside)
    updates = tmp_path / "updates"
    updates.mkdir()
    (updates / "leftovers.txt").write_text(f"{stale}\n{outside}\n{root / '_internal'}\n", encoding="utf-8-sig")

    assert retry_leftovers(updates, root) == []
    assert not stale.exists()
    assert outside.is_file()
    assert (root / "_internal").is_dir()
    assert not (updates / "leftovers.txt").exists()
