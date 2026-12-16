"""Generowanie skryptu instalacji aktualizacji (PowerShell + okno postępu)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from inyfinn_resizer.utils.install_layout import install_layout
from inyfinn_resizer.utils.update_config import RELEASES_PAGE_URL
from inyfinn_resizer.utils.update_ui_ps import DK_UI_PS

# Czcionki DK z paczki programu (Lato, Mindset) dla okien skryptu.
_FONTS_DIR = Path(__file__).resolve().parent.parent / "app" / "themes" / "fonts"

# Sprzątanie plików starej wersji w _internal (2.6.14). Kasuje WYŁĄCZNIE pojedyncze pliki, których nie ma
# w nowej paczce, tylko wewnątrz _internal tej instalacji, bez wchodzenia w linki/junction. Nigdy nie przerywa
# aktualizacji: czego nie da się usunąć, trafia do $LeftoversPath i program pokazuje to po restarcie.
CLEANUP_PS = r"""
function Get-TreeNoLinks {
    param([string]$Dir, [switch]$Dirs)
    $stack = New-Object System.Collections.Stack
    $stack.Push($Dir)
    while ($stack.Count -gt 0) {
        $d = $stack.Pop()
        foreach ($i in @(Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue)) {
            if ($i.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            if ($i.PSIsContainer) {
                $stack.Push($i.FullName)
                if ($Dirs) { $i.FullName }
            } elseif (-not $Dirs) {
                $i.FullName
            }
        }
    }
}

function Remove-StaleFiles {
    param([string]$NewDir, [string]$OldDir)
    $failed = New-Object System.Collections.Generic.List[string]
    try {
        $root = [IO.Path]::GetFullPath($InstallRoot).TrimEnd('\')
        $old = [IO.Path]::GetFullPath($OldDir).TrimEnd('\')
        $new = [IO.Path]::GetFullPath($NewDir).TrimEnd('\')
        # Bezpieczniki: tylko folder _internal tej instalacji (nie korzeń dysku), z naszym programem w środku.
        if ($root.Length -le 3) { Write-Log "Sprzątanie pominięte: folder instalacji to korzeń dysku ($root)"; return }
        if ((Split-Path -Leaf $old) -ne '_internal') { Write-Log "Sprzątanie pominięte: $old to nie _internal"; return }
        if (-not $old.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Write-Log "Sprzątanie pominięte: $old poza $root"; return }
        if (-not (Test-Path -LiteralPath (Join-Path $old 'inyfinn_resizer') -PathType Container)) { Write-Log "Sprzątanie pominięte: w $old nie ma programu"; return }
        if ((Get-Item -LiteralPath $old -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { Write-Log "Sprzątanie pominięte: $old to link"; return }

        $keep = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
        foreach ($f in @(Get-TreeNoLinks $new)) { [void]$keep.Add($f.Substring($new.Length)) }
        $keepDirs = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
        foreach ($d in @(Get-TreeNoLinks $new -Dirs)) { [void]$keepDirs.Add($d.Substring($new.Length)) }
        # Nowa paczka podejrzanie mała = coś nie tak z rozpakowaniem, nic nie kasujemy.
        if ($keep.Count -lt 100) { Write-Log "Sprzątanie pominięte: nowa paczka ma tylko $($keep.Count) plików"; return }

        $removed = 0
        foreach ($f in @(Get-TreeNoLinks $old)) {
            if ($keep.Contains($f.Substring($old.Length))) { continue }
            if (-not $f.StartsWith($old + '\', [StringComparison]::OrdinalIgnoreCase)) { continue }
            $gone = $false
            for ($try = 1; $try -le 3 -and -not $gone; $try++) {
                try { Remove-Item -LiteralPath $f -Force -ErrorAction Stop; $gone = $true }
                catch { Start-Sleep -Milliseconds 700 }
            }
            if ($gone) { $removed++ } else { $failed.Add($f) }
        }
        # Puste foldery starej wersji, od najgłębszych. Delete bez rekurencji odmawia, gdy coś w środku zostało.
        foreach ($d in @(Get-TreeNoLinks $old -Dirs | Sort-Object Length -Descending)) {
            if ($keepDirs.Contains($d.Substring($old.Length))) { continue }
            try { [IO.Directory]::Delete($d) } catch {}
        }
        Write-Log "Sprzątanie starej wersji: usunięto $removed plików, nie dało się usunąć $($failed.Count)"
    } catch {
        Write-Log "Sprzątanie starej wersji przerwane: $($_.Exception.Message)"
    }
    if ($failed.Count -gt 0) {
        foreach ($f in $failed) { Write-Log "Nie usunięto: $f" }
        try { Set-Content -LiteralPath $LeftoversPath -Value $failed -Encoding UTF8 } catch {}
    }
}
"""


def _ps_literal(path: Path) -> str:
    return str(path.resolve()).replace("'", "''")


def _temp_dir() -> Path:
    """Katalog %TEMP% — wyłącznie przez tempfile / zmienne środowiskowe OS."""
    try:
        return Path(tempfile.gettempdir())
    except Exception:
        for key in ("TEMP", "TMP", "LOCALAPPDATA"):
            raw = os.environ.get(key)
            if raw:
                candidate = Path(raw) if key != "LOCALAPPDATA" else Path(raw) / "Temp"
                if candidate.is_dir():
                    return candidate
        return Path.cwd()


def write_apply_script(
    *,
    zip_path: Path,
    install_root: Path,
    version: str,
    launcher: Path,
    package_dir: Path,
) -> Path:
    layout = install_layout()
    package_dir.mkdir(parents=True, exist_ok=True)

    log_path = package_dir.parent / "update-install.log"
    script_body = _build_script_body(
        zip_path=zip_path,
        install_root=install_root,
        version=version,
        launcher=launcher,
        package_dir=package_dir,
        log_path=log_path,
        layout=layout,
    )

    # Skrypt w %TEMP% — nie kasuje się razem z folderem pakietu.
    temp_script = _temp_dir() / f"inyfinn-apply-update-{version}.ps1"
    # utf-8-sig = UTF-8 z BOM; PowerShell 5.1 rozpoznaje BOM i odczytuje poprawnie
    temp_script.write_text(script_body, encoding="utf-8-sig")
    return temp_script


def _build_script_body(
    *,
    zip_path: Path,
    install_root: Path,
    version: str,
    launcher: Path,
    package_dir: Path,
    log_path: Path,
    layout: str,
) -> str:
    return f"""# Auto-generated by Inyfinn Photo Resizer
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$ZipPath = '{_ps_literal(zip_path)}'
$InstallRoot = '{_ps_literal(install_root)}'
$Version = '{version.replace("'", "''")}'
$Launcher = '{_ps_literal(launcher)}'
$PackageDir = '{_ps_literal(package_dir)}'
$LogPath = '{_ps_literal(log_path)}'
$Layout = '{layout}'
$ReleasesUrl = '{RELEASES_PAGE_URL}'
$FontsDir = '{_ps_literal(_FONTS_DIR)}'
$LeftoversPath = '{_ps_literal(log_path.parent / "leftovers.txt")}'

function Write-Log {{
    param([string]$Message)
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message"
    try {{
        Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
    }} catch {{}}
}}

function Update-Ui {{
    param([string]$Status, [int]$Percent = -1)
    if ($script:StatusLabel) {{
        $script:StatusLabel.Text = $Status
    }}
    if ($script:ProgressFill -and $Percent -ge 0) {{
        $pct = [Math]::Min(100, [Math]::Max(0, $Percent))
        $script:ProgressFill.Width = [int]($script:ProgressFill.Parent.Width * $pct / 100)
    }}
    [System.Windows.Forms.Application]::DoEvents()
}}
{DK_UI_PS}
{CLEANUP_PS}

function Show-InstallError {{
    param([string]$Message)
    Write-Log "ERROR: $Message"
    if ($script:form -and $script:form.Visible) {{ $script:form.Hide() }}
    # Ten komunikat zastępuje ten po restarcie programu, więc zdejmujemy znacznik próby.
    Remove-Item -LiteralPath (Join-Path (Split-Path -Parent $PackageDir) "pending_success.json") -Force -ErrorAction SilentlyContinue
    # Po ludzku na wierzchu, techniczny tekst dopiero pod "Pokaż szczegóły".
    $nb = [char]0x00A0
    $low = $Message.ToLower()
    $why = "Coś na tym komputerze przerwało aktualizację."
    if ($low -match "używany przez inny proces|being used by another process") {{
        $why = "Jakiś plik programu był jeszcze otwarty, np. przez antywirusa albo drugie$($nb)okno$($nb)programu."
    }} elseif ($low -match "nie można odnaleźć|cannot find|could not find") {{
        $why = "Pobrany pakiet zniknął z dysku albo nie pobrał się do końca."
    }} elseif ($low -match "odmowa dostępu|access is denied|access to the path") {{
        $why = "Windows nie pozwolił podmienić plików programu."
    }} elseif ($low -match "robocopy") {{
        $why = "Nie udało się skopiować nowych plików programu."
    }}
    $body = "$why`n`nNajprościej zainstalować nową wersję ręcznie: pobierz plik setup.exe i$($nb)uruchom go. Zajmie to minutę."
    $details = $Message + "`n`nDziennik: " + $LogPath
    if (Show-DkErrorDialog "Nie udało się zainstalować wersji $Version" $body $details) {{
        Write-Log "Otwieram stronę ręcznego pobrania: $ReleasesUrl"
        try {{ Start-Process $ReleasesUrl }} catch {{ Write-Log "Nie udało się otworzyć strony: $($_.Exception.Message)" }}
    }}
    # Stara wersja wraca do pracy, jeśli jej pliki nadal działają.
    try {{ Start-Process -FilePath $Launcher }} catch {{ Write-Log "Nie udało się uruchomić starej wersji: $($_.Exception.Message)" }}
}}

$form = New-DkProgressForm $Version
$form.Add_Shown({{ $form.Activate() }})
$form.Show()
Update-Ui "Przygotowanie aktualizacji do wersji $Version…" 5

try {{
    Write-Log "Start instalacji v$Version do $InstallRoot (layout=$Layout)"

    # Każdy proces uruchomiony z aktualizowanego folderu (nie tylko po nazwie) — inne kopie aplikacji zostają nietknięte.
    function Get-AppProcesses {{
        $prefix = $InstallRoot.TrimEnd('\') + '\'
        Get-Process -ErrorAction SilentlyContinue |
            Where-Object {{ $_.Id -ne $PID -and $_.Path -and $_.Path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) }}
    }}

    Update-Ui "Oczekiwanie na zamknięcie aplikacji…" 10
    $deadline = (Get-Date).AddMinutes(8)
    while ((Get-AppProcesses) -and ((Get-Date) -lt $deadline)) {{
        Start-Sleep -Milliseconds 500
        [System.Windows.Forms.Application]::DoEvents()
    }}
    $left = @(Get-AppProcesses)
    if ($left.Count -gt 0) {{
        Write-Log "Wymuszanie zamknięcia procesu"
        $left | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }}

    Update-Ui "Rozpakowywanie pakietu aktualizacji…" 25
    # 2.6.12: za każdym razem nowy folder. Stary z nieudanej próby bywa zablokowany (antywirus skanuje świeże DLL,
    # np. llvmlite.dll) i nadpisywanie go kończyło się błędem „plik jest używany przez inny proces”.
    for ($attempt = 1; $attempt -le 5; $attempt++) {{
        $tempExtract = Join-Path $env:TEMP ("inyfinn-update-" + $Version + "-" + (Get-Date -Format 'yyyyMMddHHmmss') + "-" + $attempt)
        try {{
            New-Item -ItemType Directory -Force -Path $tempExtract | Out-Null
            # .NET zamiast Expand-Archive: w czystym Windows (Sandbox, 16.12.2026) moduł Microsoft.PowerShell.Archive
            # potrafi się nie załadować i aktualizacja padała przy rozpakowaniu.
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $tempExtract)
            break
        }} catch {{
            Write-Log "Rozpakowanie próba $attempt nieudane: $($_.Exception.Message)"
            if ($attempt -eq 5) {{ throw }}
            Start-Sleep -Seconds 3
        }}
    }}
    Write-Log "Rozpakowano do $tempExtract"

    function Invoke-RobocopyRetry {{
        param([string]$Source, [string]$Destination)
        New-Item -ItemType Directory -Force -Path $Destination | Out-Null
        for ($attempt = 1; $attempt -le 5; $attempt++) {{
            robocopy $Source $Destination /E /IS /IT /NFL /NDL /NJH /NJS /nc /ns /np | Out-Null
            if ($LASTEXITCODE -lt 8) {{
                return
            }}
            Write-Log "robocopy próba $attempt nieudana (kod $LASTEXITCODE), ponawiam…"
            Start-Sleep -Seconds 2
        }}
        throw "Nie udało się skopiować plików (robocopy kod $LASTEXITCODE)"
    }}

    if ($Layout -eq "portable") {{
        Update-Ui "Kopiowanie plików aplikacji…" 55
        $srcBin = Join-Path $tempExtract "BIN"
        $dstBin = Join-Path $InstallRoot "BIN"
        if (-not (Test-Path $srcBin)) {{ throw "Brak folderu BIN w pakiecie aktualizacji" }}
        Invoke-RobocopyRetry -Source $srcBin -Destination $dstBin
        Write-Log "Skopiowano BIN"
        Update-Ui "Usuwanie plików starej wersji…" 70
        Remove-StaleFiles -NewDir (Join-Path $srcBin "_internal") -OldDir (Join-Path $dstBin "_internal")

        Update-Ui "Aktualizacja launchera…" 80
        $rootExe = Join-Path $tempExtract "InyfinnPhotoResizer.exe"
        if (Test-Path $rootExe) {{
            Copy-Item -LiteralPath $rootExe -Destination (Join-Path $InstallRoot "InyfinnPhotoResizer.exe") -Force
        }}
        $rootIco = Join-Path $tempExtract "InyfinnPhotoResizer.ico"
        if (Test-Path $rootIco) {{
            Copy-Item -LiteralPath $rootIco -Destination (Join-Path $InstallRoot "InyfinnPhotoResizer.ico") -Force
        }}
    }} elseif ($Layout -eq "flat") {{
        Update-Ui "Kopiowanie plików aplikacji…" 55
        $srcBin = Join-Path $tempExtract "BIN"
        if (-not (Test-Path $srcBin)) {{ throw "Brak folderu BIN w pakiecie aktualizacji" }}
        $appExe = Join-Path $srcBin "InyfinnPhotoResizer.exe"
        if (Test-Path $appExe) {{
            Copy-Item -LiteralPath $appExe -Destination (Join-Path $InstallRoot "InyfinnPhotoResizer.exe") -Force
        }}
        $internalSrc = Join-Path $srcBin "_internal"
        $internalDst = Join-Path $InstallRoot "_internal"
        if (Test-Path $internalSrc) {{
            Invoke-RobocopyRetry -Source $internalSrc -Destination $internalDst
            Update-Ui "Usuwanie plików starej wersji…" 80
            Remove-StaleFiles -NewDir $internalSrc -OldDir $internalDst
        }}
        Write-Log "Skopiowano układ flat"
    }} else {{
        throw "Nieobsługiwany układ instalacji: $Layout"
    }}

    Update-Ui "Czyszczenie plików tymczasowych…" 92
    Remove-Item -LiteralPath $tempExtract -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $PackageDir -Recurse -Force -ErrorAction SilentlyContinue

    Update-Ui "Uruchamianie zaktualizowanej aplikacji…" 100
    Write-Log "Instalacja zakończona, start: $Launcher"
    Start-Sleep -Milliseconds 400
    Start-Process -FilePath $Launcher
}}
catch {{
    # Rozpakowana paczka nieudanej próby nie zostaje w TEMP (nazwa zawsze inyfinn-update-<wersja>-...).
    if ($tempExtract -and (Split-Path -Leaf $tempExtract) -like "inyfinn-update-*") {{
        Remove-Item -LiteralPath $tempExtract -Recurse -Force -ErrorAction SilentlyContinue
    }}
    Show-InstallError ("Aktualizacja nie powiodła się:`n`n" + $_.Exception.Message)
    exit 1
}}
finally {{
    if ($form.Visible) {{
        $form.Close()
    }}
}}
"""
