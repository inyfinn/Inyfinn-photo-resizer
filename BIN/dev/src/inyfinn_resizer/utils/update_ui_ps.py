"""Okna skryptu aktualizacji (WinForms) w stylu Dobra Kaloria: białe tło, Mindset w zieleni, Lato, zielony przycisk.

Wartości z design systemu DK 2.0 (ds-dobra-kaloria, tokens.md): text #222222, text-muted #666666, label #333333,
heading-accent #00642E, brand #007936, brand-hover #00642E, surface (L1) #F8F7F5, surface-hover #F6F2EF,
switch-off #E9E9E9, progress #47C33D. Zwykły string (nie f-string), wstawiany do skryptu przez update_apply.
"""

DK_UI_PS = r'''
[System.Windows.Forms.Application]::EnableVisualStyles()
function Dk-Color([string]$hex) { [System.Drawing.ColorTranslator]::FromHtml($hex) }
$DkInk = Dk-Color '#222222'; $DkMuted = Dk-Color '#666666'; $DkLabel = Dk-Color '#333333'
$DkHeading = Dk-Color '#00642E'; $DkBrand = Dk-Color '#007936'; $DkBrandHover = Dk-Color '#00642E'
$DkSurface = Dk-Color '#F8F7F5'; $DkHover = Dk-Color '#F6F2EF'; $DkTrack = Dk-Color '#E9E9E9'
$DkProgress = Dk-Color '#47C33D'; $DkWhite = [System.Drawing.Color]::White
$DkW = 464; $DkX = 28

# Czcionki programu kopiujemy do TEMP: wczytany plik jest zablokowany, a ten w _internal zaraz podmieniamy.
$script:DkFonts = New-Object System.Drawing.Text.PrivateFontCollection
try {
    $fd = Join-Path $env:TEMP ("inyfinn-update-fonts-" + $PID)
    New-Item -ItemType Directory -Force -Path $fd | Out-Null
    foreach ($f in 'Lato-Regular.ttf', 'Lato-Bold.ttf', 'Mindset.otf') {
        $src = Join-Path $FontsDir $f
        if (Test-Path -LiteralPath $src) {
            $dst = Join-Path $fd $f
            Copy-Item -LiteralPath $src -Destination $dst -Force
            try { $script:DkFonts.AddFontFile($dst) } catch { Write-Log "Czcionka ${f}: $($_.Exception.Message)" }
        }
    }
} catch { Write-Log "Czcionki DK niedostępne: $($_.Exception.Message)" }

function Dk-Font([string]$family, [float]$size, [System.Drawing.FontStyle]$style = [System.Drawing.FontStyle]::Regular) {
    $fam = $script:DkFonts.Families | Where-Object { $_.Name -eq $family } | Select-Object -First 1
    if ($fam -and $fam.IsStyleAvailable($style)) { return New-Object System.Drawing.Font($fam, $size, $style) }
    if ($family -eq 'Mindset') { return New-Object System.Drawing.Font('Segoe UI Semibold', $size) }
    return New-Object System.Drawing.Font('Segoe UI', $size, $style)
}

function Dk-Label([string]$text, $font, $color) {
    $l = New-Object System.Windows.Forms.Label
    $l.UseCompatibleTextRendering = $true
    $l.Font = $font; $l.ForeColor = $color; $l.BackColor = $DkWhite
    $l.Text = $text
    $l.AutoSize = $false
    $l.Size = $l.GetPreferredSize((New-Object System.Drawing.Size($DkW, 0)))
    if ($l.Width -gt $DkW) { $l.Width = $DkW }
    return $l
}

function Dk-Button([string]$text, [bool]$primary) {
    $b = New-Object System.Windows.Forms.Button
    $b.UseCompatibleTextRendering = $true
    $b.Text = $text
    $b.Font = Dk-Font 'Lato' 10 ([System.Drawing.FontStyle]::Bold)
    $b.FlatStyle = 'Flat'
    $b.Cursor = [System.Windows.Forms.Cursors]::Hand
    $b.Height = 40
    $b.Width = [Math]::Max(120, [System.Windows.Forms.TextRenderer]::MeasureText($text, $b.Font).Width + 48)
    if ($primary) {
        $b.BackColor = $DkBrand; $b.ForeColor = $DkWhite
        $b.FlatAppearance.BorderSize = 0
        $b.FlatAppearance.MouseOverBackColor = $DkBrandHover
        $b.FlatAppearance.MouseDownBackColor = $DkBrandHover
    } else {
        $b.BackColor = $DkWhite; $b.ForeColor = $DkInk
        $b.FlatAppearance.BorderSize = 1
        $b.FlatAppearance.BorderColor = $DkInk
        $b.FlatAppearance.MouseOverBackColor = $DkHover
        $b.FlatAppearance.MouseDownBackColor = $DkHover
    }
    return $b
}

function Dk-Form([string]$caption) {
    $f = New-Object System.Windows.Forms.Form
    $f.Text = $caption
    $f.BackColor = $DkWhite
    $f.FormBorderStyle = 'FixedDialog'
    $f.MaximizeBox = $false; $f.MinimizeBox = $false
    $f.StartPosition = 'CenterScreen'
    $f.TopMost = $true
    $f.AutoScaleMode = 'Dpi'
    $f.ShowIcon = $false
    return $f
}

function New-DkProgressForm([string]$version) {
    $f = Dk-Form "Aktualizacja Inyfinn Photo Resizer"
    $t = Dk-Label ("INSTALUJĘ WERSJĘ " + $version) (Dk-Font 'Mindset' 15) $DkHeading
    $t.Location = New-Object System.Drawing.Point($DkX, 26)
    $f.Controls.Add($t)
    $s = Dk-Label "Zamykanie aplikacji…" (Dk-Font 'Lato' 10.5) $DkMuted
    $s.AutoSize = $false; $s.Size = New-Object System.Drawing.Size($DkW, 24)
    $s.Location = New-Object System.Drawing.Point($DkX, ($t.Bottom + 10))
    $f.Controls.Add($s)
    $track = New-Object System.Windows.Forms.Panel
    $track.BackColor = $DkTrack
    $track.Size = New-Object System.Drawing.Size($DkW, 8)
    $track.Location = New-Object System.Drawing.Point($DkX, ($s.Bottom + 16))
    $fill = New-Object System.Windows.Forms.Panel
    $fill.BackColor = $DkProgress
    $fill.Size = New-Object System.Drawing.Size(0, 8)
    $track.Controls.Add($fill)
    $f.Controls.Add($track)
    $f.ClientSize = New-Object System.Drawing.Size(($DkW + 2 * $DkX), ($track.Bottom + 32))
    $script:StatusLabel = $s
    $script:ProgressFill = $fill
    return $f
}

# Zwraca $true, gdy użytkownik wybrał "Pobierz ręcznie".
function Show-DkErrorDialog([string]$title, [string]$body, [string]$details) {
    $DkW = $DkW; $DkX = $DkX  # lokalne kopie: GetNewClosure łapie tylko zmienne funkcji
    $f = Dk-Form "Aktualizacja Inyfinn Photo Resizer"
    $t = Dk-Label $title.ToUpper() (Dk-Font 'Mindset' 15) $DkHeading
    $b = Dk-Label $body (Dk-Font 'Lato' 10.5) $DkInk
    # Link w treści DK: pogrubiony i podkreślony, w kolorze tekstu.
    $more = Dk-Label "Pokaż szczegóły" (Dk-Font 'Lato' 10 ([System.Drawing.FontStyle]::Bold)) $DkInk
    $more.Font = New-Object System.Drawing.Font($more.Font, ($more.Font.Style -bor [System.Drawing.FontStyle]::Underline))
    $more.AutoSize = $true
    $more.Cursor = [System.Windows.Forms.Cursors]::Hand
    $more.TabStop = $true
    $panel = New-Object System.Windows.Forms.Panel
    $panel.BackColor = $DkSurface
    $panel.Padding = New-Object System.Windows.Forms.Padding(14, 12, 6, 12)
    $panel.Size = New-Object System.Drawing.Size($DkW, 132)
    $panel.Visible = $false
    $box = New-Object System.Windows.Forms.TextBox
    $box.Multiline = $true; $box.ReadOnly = $true; $box.ScrollBars = 'Vertical'
    $box.BorderStyle = 'None'; $box.BackColor = $DkSurface; $box.ForeColor = $DkLabel
    $box.Font = New-Object System.Drawing.Font('Consolas', 9)
    $box.Dock = 'Fill'
    $box.Text = $details -replace "(?<!`r)`n", "`r`n"
    $panel.Controls.Add($box)
    $ok = Dk-Button "Pobierz ręcznie" $true
    $ok.DialogResult = [System.Windows.Forms.DialogResult]::Yes
    $close = Dk-Button "Zamknij" $false
    $close.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
    foreach ($c in $t, $b, $more, $panel, $close, $ok) { $f.Controls.Add($c) }
    $f.AcceptButton = $ok; $f.CancelButton = $close

    $layout = {
        $y = 26
        $t.Location = New-Object System.Drawing.Point($DkX, $y); $y = $t.Bottom + 12
        $b.Location = New-Object System.Drawing.Point($DkX, $y); $y = $b.Bottom + 14
        $more.Location = New-Object System.Drawing.Point($DkX, $y); $y = $more.Bottom + 12
        if ($panel.Visible) { $panel.Location = New-Object System.Drawing.Point($DkX, $y); $y = $panel.Bottom + 16 } else { $y += 12 }
        $ok.Location = New-Object System.Drawing.Point(($DkX + $DkW - $ok.Width), $y)
        $close.Location = New-Object System.Drawing.Point(($ok.Left - 12 - $close.Width), $y)
        $f.ClientSize = New-Object System.Drawing.Size(($DkW + 2 * $DkX), ($y + $ok.Height + 26))
    }.GetNewClosure()
    $more.Add_Click({
        $panel.Visible = -not $panel.Visible
        $more.Text = $(if ($panel.Visible) { "Ukryj szczegóły" } else { "Pokaż szczegóły" })
        & $layout
    }.GetNewClosure())
    & $layout
    $f.Add_Shown({ $ok.Focus() }.GetNewClosure())
    $dr = $f.ShowDialog()
    Write-Log "Okno błędu: wybór $dr"
    return ($dr -eq [System.Windows.Forms.DialogResult]::Yes)
}
'''
