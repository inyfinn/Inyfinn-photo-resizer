# memory.md — Inyfinn Photo Resizer

> Pamięć operacyjna agenta Monday. Przy awarii: ten plik + `README.md` + `process.md` (wszystko w `BIN/dev/`).

**Ostatnia aktualizacja:** 2026-11-18 · **Wersja aplikacji:** 2.6.11

---

## Presety sieci 2.6.11 (Rossmann 2026, EAN, contain): CZYTAJ PRZED ZMIANĄ PRESETÓW

- Jedno źródło: `core/retail_presets.py` (`RetailPreset`). Pola eksportu: `trim_to_content`, `alpha_floor` (8), `min_shortest_px`, `max_longest_px`, `max_file_mb`, `canvas_px`, `dpi`, `naming`. Gdy `trim_to_content=True`, plik robi `core/retail_export.export_retail` (nie stary tor vips/rembg); `JobSpec.retail_id` niesie id presetu przez pulę procesów (`job_to_dict`).
- Skrypty JSX (EKSPORT WIZEK, MASOWY EKSPORT) czytają JSON z `python -m inyfinn_resizer.core.retail_presets --json <plik>`. Zmiana pola = regeneruj JSON i daj znać torowi skryptów. Test `test_presets_json_matches_source`.
- Presety sieci nigdy nie obcinają produktu: kwadrat = `canvas_px` (contain). Zwykłe presety rozmiaru „pudełko” zostają cover z kotwicą kadru (to celowe, test `test_vips_cover_crops_like_pillow`).
- pngquant zapisuje chunki `sRGB` + `gAMA` (profil ICC wypada, kolory już są w sRGB). PNG po pngquant jest paletowy (P + tRNS); decyzja usera 18.11.2026: tak zostaje.
- EAN, kolejność (decyzja kierownika 18.11.2026, tak samo w JSX): plik `<indeks> - EAN….txt`, karta `.xlsx`, kod kreskowy; sprawdzane wszystkie, niezgodność = „Sprawdź”. Duplikaty roli (FRONT, FRONT-S, FRONT.jpg): `core/ean.resolve_roles` zostawia PNG o największej liczbie pikseli, reszta `skip` („Pomiń”, notka szara); remis i kolizja ustawiona ręcznie = czerwony błąd. pngquant w `retail_export` pracuje na kopii w krótkim folderze tymczasowym (nie otwiera ścieżek > 260 znaków).
- Build 2.6.11 (18.11.2026, komputer domowy): `BIN\dev\.venv` z Pythona 3.12.10, wersje przypięte do tego, co było w `_internal` 2.6.10 (PySide6 6.11.1, numpy 2.4.6, scipy 1.18.0, rembg 2.0.76, pymatting 1.1.15...), PyInstaller 6.22.3. **onnxruntime:** 2.6.10 miał w paczce CPU `onnxruntime` 1.20.1 (`onnxruntime.dll` i `pybind` identyczne z kołem CPU), a z `onnxruntime-directml` tylko leżący obok `DirectML.dll`; DirectML w EXE nigdy nie działał. 2.6.11 tak samo: po `pip install -e .[dev]` dograne koło `onnxruntime==1.20.1 --no-deps`. Włączenie GPU to osobna decyzja (testy na kilku komputerach).
- **Podpis od 2.6.11:** `sign_file.ps1` czyta `INYFINN_CODESIGN_THUMBPRINT` (cert z `CurrentUser\My` z kluczem, nic nie tworzy, wymaga statusu Valid). 2.6.11 podpisany certem Inyfinn z DAM: `CN=Inyfinn, O=Inyfinn, C=PL`, odcisk `6BD4B828410788571CD2CA53DF7444F93077E617` (na komputerze domowym w `CurrentUser\Root` i `TrustedPublisher`, więc Valid). 2.6.10 i wcześniejsze: self-signed `CN=Inyfinn Photo Resizer` (`8CFFB1AF…`) z komputera w pracy. Komputer w pracy: zaimportuj ten sam cert DAM (PFX) do `CurrentUser\My`, ustaw `$env:INYFINN_CODESIGN_THUMBPRINT = '6BD4B828410788571CD2CA53DF7444F93077E617'` przed `package_release_safe.ps1`; bez zmiennej skrypt robi to co dawniej (szuka/tworzy `CN=Inyfinn Photo Resizer`). Auto-update sprawdza tylko SHA256 (`digest`), wydawcy nie.
- `package_release_safe.ps1` uruchamiaj bez przekierowania wyjścia wewnątrz PowerShella (`*>` / `2>`): PowerShell 5.1 zamienia stderr PyInstallera w błąd i przy `ErrorActionPreference=Stop` przerywa build po przeniesieniu `BIN\_internal` do `_old`. Log zbieraj z zewnątrz (`powershell -File ... > log 2>&1`). `$Dev` liczony z `$PSScriptRoot`.
- Build 2.6.10: komputer w pracy, `D:\Marketing\…\BIN\dev\.venv` na Pythonie 3.12; `.venv` nie przechodzi przez Synology (kropka), na `X:` go nie ma. `package_release_safe.ps1` ma `$Dev` na sztywno na `D:\`, sam pisze `BIN\WERSJA.txt`. Przed buildem 2.6.11: `pip install zxing-cpp openpyxl` w `.venv`.
- EAN: karta `.xlsx` liczy się tylko z indeksem produktu w nazwie albo treści (w folderze czarnej porzeczki leżały karty produktu 6300726). Plik `<indeks> - EAN<13 cyfr>.txt` w `1-MATERIAŁY`. Kod kreskowy: zxing-cpp (Apache-2.0, ~1,8 MB, `hiddenimports` w obu `*.spec`).
- Testy pod Pythonem 3.14 bez pełnego środowiska: `test_background_removal` (brak rembg) i `test_tiff_alpha` (brak tifffile) padają na imporcie; `test_window_fit` przy całym pliku zwalnia, bo każdy `apply_theme` przerysowuje wszystkie okna z poprzednich testów (patrz process.md 2026-11-18).
- Zrzuty bez pokazywania okien: `QT_QPA_PLATFORM=offscreen:configfile=screen1366.json` (ścieżka względna) + `capture_ui.py <it> <folder> zielen-jasny,zielen-ciemny v2611`; domyślny ekran offscreen ma 800×800, przez to okno wychodziło węższe niż minimum i wyglądało na ucięte.

## UWAGI.txt — zgłoszenia od zespołu (od 2026-09-18)

- Plik w korzeniu projektu (poza gitem). Ludzie dopisują na dole: Imię, Dział, Problem, Data.
- Po naprawie: usuń zgłoszenie z „Nowe uwagi”, w „Sprawdzono” dopisz 1–2 krótkie linie (data · wersja · kto: co było → jak działa teraz). Instrukcji na górze nie ruszaj.

## Wydanie / GitHub (2026-09-17) — CZYTAJ PRZED KAŻDYM RELEASE

- 2.4.3–2.4.7 **nigdy nie trafiły na GitHub** (tylko commity). Latest zostało na 2.4.2, której tag ma ucięty `results_dialog.py` → wszyscy pobierali zepsutą wersję, auto-update też kierował na 2.4.2.
- Release = commit + push + `gh release create` z `InyfinnPhotoResizer-{v}-setup.exe` **i** `InyfinnPhotoResizer-v{v}.zip` (auto-update szuka dokładnie tej nazwy ZIP).
- Po uploadzie: pobrać oba assety z GitHuba, porównać SHA256 z lokalnymi (`gh api .../releases/latest` pole `digest`), zainstalować z pobranego setupu.
- Pliki na `D:\Marketing` bywają ucinane / podmieniane przez sync (ucięty `package_release.ps1` w commicie 2.4.7, uszkodzone `BiRefNet-*.onnx` o poprawnym rozmiarze). Przed commitem: `compileall`, parsowanie `*.ps1`, `git diff --stat`.
- `sign_file.ps1` odrzuca `HashMismatch` / `NotSigned` (setup 2 GB miał nieważny podpis, a skrypt zgłaszał sukces).

## QThread — EXE ginie bez śladu (2026-09-18, naprawione w 2.4.10)

- Objaw: aplikacja znika w trakcie pobierania aktualizacji, zero komunikatu. Zrzut w `%LOCALAPPDATA%\CrashDumps`: `Qt6Core.dll`, kod `0xC0000409`, fast-fail **7** (FATAL_APP_EXIT = qFatal/abort), wątek główny.
- Przyczyna: `finished()` QThread leci ZANIM Qt oznaczy wątek jako zakończony. Zdjęcie ostatniej referencji w slocie `finished` → `~QThread` na działającym wątku → qFatal „QThread: Destroyed while thread is still running”.
- Zasada: przed `deleteLater()` zawsze `thread.wait()`; trzymaj referencję na liście (`UpdateManager._retire_thread`, `MainWindow._retire_worker_thread`). Nie podmieniaj `wait` w testach bez `monkeypatch.undo()`.
- Diagnostyka EXE: `INYFINN_STDERR_FILE=<plik>` zapisuje stderr + faulthandler. Bez tego windowed build gubi komunikaty.
- Awaria zależała od czasu — przy szybkim łączu nie występowała. Test „raz przeszło” nic nie dowodzi.

## Test auto-update (jak robić)

- Zainstaluj starszą wersję z setupu **pobranego z GitHuba** do `%LOCALAPPDATA%\Temp\inyf-*`, opublikuj nowszą, uruchom starszą.
- Klikanie z agenta: UI Automation na Qt potrafi wywrócić proces — nie używać. `SetCursorPos` + DPI-aware (`SetProcessDpiAwarenessContext(-4)`), bezpiecznik: klik tylko gdy okno pod kursorem należy do PID aplikacji. Obok pracują Teams/Photoshop użytkownika.
- `package_release.ps1` zabija **wszystkie** procesy InyfinnPhotoResizer — uprzedź użytkownika przed buildem.

## JPEG kolor (2.4.12)

- „Wyblakła czerwień” PNG → JPG = podpróbkowanie chromy 4:2:0 (barwa wspólna dla bloku 2×2), NIE profil ICC (oba pliki bez ICC, średnie kolory identyczne). Widać na krawędziach i drobnym tekście.
- Pomiar na BANOFEE PREV: nasycenie krawędzi PNG 0,817 → 4:2:0 0,782 → 4:4:4 0,814. Plik ~2×.
- Reguła: 4:4:4 od jakości 70 (`FULL_CHROMA_MIN_QUALITY`), opcja `FormatOptions.subsampling` auto/full/reduced.
- `_post_compress` NIE koduje JPG ponownie bez `target_kb` (było 6–7 przebiegów + strata generacji). Wizki nadal wołają `compress_jpeg_file` celowo.
- Podbicie jakości do 92 przy zielonych akcentach tylko od q ≥ 70 — inaczej suwak 35/50/75 dawał ten sam plik.
- Użytkownik mówi „nie zmniejszaj grafik” — tłumacz, że 4:2:0 to parametr kodowania, wymiary zostają.

## Tryb prosty — folder zapisu (2.4.12)

- Tryb prosty ma własny `_simple_output_dir` (pusty na starcie sesji). Wcześniej dzielił pole z trybem zaawansowanym, przywracane z sesji → pliki lądowały po cichu w starym folderze.
- Okno wyników: „Zapisano w: …” + „Pokaż w folderze” (`utils/reveal.py`, Popen z DEVNULL).

## Tryb prosty — wysokości kontrolek (2.4.11)

- `CONTROL_H = 32` (pole ścieżki, Wybierz folder, Dodaj/Wyczyść), `ACTION_H = 36` (Konwertuj, PNG/JPG/AVIF). Helper `mark_large()` + QSS `[large="true"]`.
- QSS `min-height` liczy się BEZ obramowania: chip z border 2px ma w QSS 32 px, żeby wyszło 36.
- `setFixedHeight` w kodzie i `min/max-height` w QSS muszą się zgadzać — wcześniej Konwertuj miał 32 w kodzie i 36 w QSS.

## Modele usuwania tła (od 2.4.8)

- **Nie są w instalatorze** (~200 MB zamiast 2 GB; limit Inno i assetu GitHub = 2 GiB).
- `core/transforms/rmbg_models.py`: pobieranie przy pierwszym „Usuń tło” z `github.com/danielgatis/rembg/releases/download/v0.0.0`, SHA256 przypięte, wznawianie `.part`, katalog `%LOCALAPPDATA%\Inyfinn\PhotoResizer\rmbg`.
- rembg szuka `U2NET_HOME/<model>.onnx`; `MODEL_CHECKSUM_DISABLED=1`, bo inaczej przy innym MD5 po cichu pobiera 1 GB.
- `BIN/dev/tools/rmbg/BiRefNet-*.onnx` są USZKODZONE (zły SHA256) — nie używać. Dobre pliki: `birefnet-general.onnx`, `birefnet-general-lite.onnx` (`setup_rmbg_models.ps1` je weryfikuje).

## Konwersja (2026-09-17)

- Animowany GIF/WebP → GIF/WebP: `_save_animated` klatka po klatce; cwebp nie dla animacji (zostawia 1 klatkę).
- `.jp2` przez Pillow/OpenJPEG — `jpegsave` z libvips zapisywał zwykły JPEG.
- Presety sieci z FIT_BOX działają jak „cover” — ucinają 25% (3:4, 4:3) i 43,75% (16:9). Decyzja „contain” czeka na użytkownika.

---

## Instalator / SmartScreen (2026-09-15)

- Setup bez Authenticode = „Nieznany wydawca” i SmartScreen (user odpalał `2.4.2-setup.exe`).
- `sign_file.ps1` **nie wolno** kończyć `exit 0` przy braku PFX — podpisuje lokalnym certem `CN=Inyfinn Photo Resizer` + TrustedPublisher.
- OV/EV (`INYFINN_CODESIGN_PFX`) gdy będzie — wtedy reputacja też poza tą stacją.
- `build_installer.ps1` kasuje stare `*-setup.exe` po udanym buildzie.

## GitHub / protected branch (2026-09-15)

- Global rule: `~/.cursor/rules/github-protected-branch.mdc` (ruleset `inyfinn-protect-default`).
- `main` tego repo: **publiczne** — GitHub blokuje force-push i usunięcie. Zwykły `git push` zostaje.
- **NIGDY** `--force` na `main`. Prywatne repo Inyfinn bez Pro nie przyjmą rulesetu — agent i tak nie force-pushuje.

## Zasada nadrzędna (użytkownik)

- **Użytkownik NIGDY nie robi buildu, commita, release ani konfiguracji.** Agent wykonuje wszystko sam.
- **W korzeniu projektu jest tylko `InyfinnPhotoResizer.exe`** (launcher) — żadnych README/memory w korzeniu.
- **Agent sam przebudowuje EXE** — nigdy nie prosi użytkownika o `build.bat` / rebuild.

---

## Cel projektu

Natywna aplikacja Windows (Python 3.12 + PySide6) do wsadowej konwersji i kompresji obrazów.

**Korzeń:** tylko `InyfinnPhotoResizer.exe`  
**Runtime:** `BIN/InyfinnPhotoResizer.exe` + `BIN/_internal/`  
**Kod:** `BIN/dev/src/inyfinn_resizer/`  
**Repo GitHub:** `inyfinn/Inyfinn-photo-resizer`

---

## Auto-update (od v1.0.60)

### Zachowanie aplikacji u użytkownika

1. Przy starcie (co 6 h): sprawdzenie GitHub Releases w tle.
2. Nowa wersja → pobieranie ZIP w tle → toast w lewym dolnym rogu.
3. **Pomoc → Sprawdź aktualizacje…** → dialog z **„Pobierz i zainstaluj”**.
4. Instalacja: zamknięcie app → PowerShell rozpakowuje → podmienia pliki → **uruchamia ponownie**.
5. **Po restarcie — jednorazowy komunikat:** „Udało się zaktualizować do wersji X.Y.Z” (marker `pending_success.json`).
6. Cache aktualizacji: max **2 pakiety** w `%LOCALAPPDATA%\Inyfinn\PhotoResizer\updates\`.

### Obowiązki agenta przy każdej nowej wersji

Agent **sam** wykonuje (użytkownik nie):

1. Podbić `__version__` w `src/inyfinn_resizer/__init__.py`.
2. Build: `powershell -File BIN\dev\scripts\package_release.ps1 -Release`
3. Commit + push na `main`.
4. Tag + GitHub Release z ZIP: `InyfinnPhotoResizer-v{version}.zip`
5. Ustawić release jako **Latest**.

**Sam push na git NIE aktualizuje użytkowników** — wymagany jest GitHub Release z ZIP.

---

## Build (agent wykonuje sam)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "BIN\dev\scripts\package_release.ps1"
```

Release ZIP:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "BIN\dev\scripts\package_release.ps1" -Release
```

Efekt: launcher w korzeniu + pełna aplikacja w `BIN/` + opcjonalnie `release/InyfinnPhotoResizer-vX.Y.Z.zip`.

---

## Usuwanie tła + kompresja (2026-09-15)

- rembg **przed** resize na pełnym zdjęciu + alpha matting + model General = partia 51 plików „nie działa” (nigdy nie kończy).
- Sieć max 2560 px / wymiar wyjścia. Matting tylko ≤1600 px.
- EXE: nie trzymać `_PROCESS_LOCK` na całym `process_job` — tylko `_INFER_LOCK` wokół `rembg.remove`.
- pngquant `speed=1` przy q≥50 i oxipng `-o 2` + Pillow `optimize=True` = kompresja stoi. Teraz speed ≥4, oxipng `-o 1 --fast`, zlib 6.

## Anulowanie batcha (2026-09-14)

- Nie submitować całej listy do executora. `with ThreadPoolExecutor` przy cancel czeka na wszystkie futures.
- `shutdown(wait=False, cancel_futures=True)` + overlay zamykać w `_on_overlay_abort`, nie dopiero w `_on_finished`.

## Overlay konwersji (2026-09-14)

- Na Windows `font-size` / `font-weight` w QSS na `QLabel` podwójnie maluje glify (zlewające się „Konwersja plików”).
- Font overlaya tylko przez `QFont` w kodzie; QSS zostawia kolor i tło.
- Chip formatu ma własną szerokość z `QFontMetrics` — nie wolno `setFixedSize(36,36)` na „PNG”.
- Tor paska: `@BORDER@`, nie `@BG_INPUT@` (to ten sam kolor co kafelek).

## Start / splash (2026-09-14)

- Splash „Ładowanie aplikacji…” bez dalszego statusu = wyjątek przy imporcie okna. EXE windowed gubi stderr.
- v2.4.2: `results_dialog.py` ucięty na `def _on_done(sel` (tak w gicie). `main_window.py` miał trailing NUL (sync na `D:\Marketing`).
- Przy awarii: `python -m py_compile` na `BIN/dev/src`, potem `activity.log`. Nie zgaduj „wisi hydracja”.

## Recovery przy awarii

1. Sprawdź `BIN\_internal\` — libvips-42.dll, pngquant, gifsicle, imagecodecs/*.pyd.
2. **Agent** uruchamia `package_release.ps1` (nie użytkownik).
3. Błędy kolorów TIFF → `image_loader.py`, nie goły CMYK.convert.
4. Log: `BIN/dev/process.md`.

---

## AVIF / bitmapa RGB (2026-09-10, v2.4.1)

Z DAM bierzemy **kanały**, nie limit wagi:

- AVIF = płaska bitmapa RGB. Spłaszcz warstwy, CMYK→RGB, wyrzuć Pantone/spot, bez ICC/EXIF w pliku.
- **Bez domyślnego capu 70 KB** — to tylko pamięć podręczna DAM. Opcjonalny limit wagi jest wyłączony, chyba że user włączy go w Ustawieniach albo poda `--target-kb`.
- CLI: `--format avif` startuje od jakości 30.

---

## UI — zasady

- **Od 2.6.1: styl kolorów × tryb.** Style `zielen` („Dobra Kaloria 1 · zieleń”) i `krem` („Dobra Kaloria 2 · krem”), tryby `jasny`/`ciemny`; id `dobra-kaloria-<styl>-<tryb>`. Menu Narzędzia → Styl kolorów / Tryb, suwak = tylko tryb. Ustawienia `ui/theme_style` + `ui/theme_mode`; migracja `ui/theme_migrated_dk3` (dark → zieleń ciemna, `dobra-kaloria` → krem jasny, reszta → zieleń jasna; usuwa `ui/theme` i flagi 2.6.0). Motywy indygo usunięte. `resolve_theme()` mapuje stare nazwy.
- Kolory = `palettes.py` (kopia ról z design systemu 1.3.0, generowana skryptem z `tokens_qt.py`). `_tokens()` w `themes/__init__.py` robi z ról znaczniki QSS. Każdy motyw ma każdy znacznik (test). Tekst na akcencie = `@ON_ACCENT@` (w ciemnych ciemny, nie biały).
- **Styl DK w QSS:** przyciski domyślnie drugorzędne (ramka 2 px akcent), CTA żółte tylko: footerConvert/footerPrimary/primaryBtn/saveChoicePrimary; footerClose = link. Pola ramka 2 px `@FIELD_BORDER@`, fokus 3 px z paddingiem −1, żeby tekst się nie przesuwał. Qt rysuje 1.5 px jak 2 px. Wysokości: QSS min/max-height NIE liczy ramki ani paddingu — przy każdej zmianie ramki przelicz (np. przycisk 28 = 24 + 2×2). `ACTION_H = 44`.
- **Wersaliki / odstęp liter** — QSS ich nie zna: filtr zdarzeń `typography.py` (Polish) na etykietach z `DISPLAY_OBJECTS` / `EYEBROW_OBJECTS`. Tekst etykiet się nie zmienia. Nowy nagłówek = dodaj objectName do zbioru.
- Ikony z pliku: `check-<styl>-<tryb>.png`, `combo-down-<styl>-<tryb>.png` (generatory czytają palettes). Pliki `-light`/`-dark` (indygo) są nieużywane.
- Pytest tworzy MainWindow na prawdziwym rejestrze → uruchamia migrację motywu na tej stacji.
- Czcionki w `app/themes/fonts/`: Lato (OFL) i Mindset (licencja komercyjna firmy — user potwierdził 30.09). Spec zbiera cały katalog `themes`.
- Kolory rysowane w kodzie (QPainter: `section_icons.py`, `theme_toggle.py`, ✕ w `removable_items.py`, czcionka okna konwersji) biorą wartości z motywu (`theme_token`).
- **Ekran startowy 2.6.2** (`startup_splash.py`): rysowany ręcznie (bez QSS), wzór `WORK\src\launcher\launcher.cs` klasa Splash. Ciężki import okna + `QFontDatabase.families()` w wątku w tle (`main._boot_application`) — na stacji z ~3700 czcionkami samo wczytanie listy to ~1 s. Budowa okna (~4–5 s na tej stacji, tak samo z pustym QSS) musi być w wątku GUI → `pulse()` robi `repaint()` planszy między etapami (bez `processEvents`). Kąt kółka i pasek liczone z zegara. Zostaje jedna przerwa ~2 s w animacji. `finish()`: 100% przez 250 ms, potem plansza znika i okno się pokazuje (nigdy nad oknem). Czas startu → `startup/last_seconds` + wpis „Start programu” w activity.log.
- Zrzuty ekranu dla dowodu: tylko z okna aplikacji (`widget.grab()` / PrintWindow), NIGDY zrzut całego ekranu — obok są okna usera (edytor z prywatną rozmową trafił raz do zrzutu, plik usunięty).
- Separatory: token `@SEP@` w `app/themes`.
- **2.6.3 drabina L0–L4 + tagi (DS 1.4.0):** `palettes.py` GENEROWANY (`scripts/sync_design_tokens.py` czyta `tokens_qt.py` DS: ROLES, LADDER surface_0..4 + border_subtle_0..4, TAGS 8×(bg,border,fg)); krem-jasny = wariant `krem-jasny` DS (nie `program`). Mapowanie: okno L0, karta/pasek/dialog L1, pola+listy+tabela+zakładka L2 (`@BG_INPUT@`=`@BG_PANEL_ALT@`), co drugi wiersz / pole na zakładce L3, menu/popup/tooltip/najechanie w drzewie L4. Najechanie w rubryce L2 musi być L3/L4 — `@BG_HOVER@` (= surface-hover = L2) zlałby się z tłem. Chipy formatu i `fileProgressExt` = tagi (`setProperty("tag", format_tag(fmt))`), chip ma ramkę w kolorze tekstu tagu (ramka tagu DS za słaba na przycisk). QSS `::branch:alternate` w QTreeView NIE działa (pasek wcięcia co drugi wiersz zostaje jaśniejszy/ciemniejszy — stan z 2.6.2).
- **Kafelek Kolory (2.6.3):** sam Kolory (bez Kadru) stoi pod Tło i warianty w lewej kolumnie, Wymiary w prawej (`_relayout_bento`); treść kafelków Kolory/Wymiary do góry (addStretch). Kolory + Kadr i sam Kadr jak w 2.6.2.
- **2.6.5 wygląd „sklep” (DS 2.0.5), wzorzec = program „Stwórz prezentację” (user: „wygląda obłędnie dobrze, tak mają wyglądać Resizer i DAM”):** okno BIAŁE; szary panel L1 to JEDEN blok na ekranie (zaawansowany: „Lista plików” z podglądem w środku; prosty: strefa upuszczania = krok 1), reszta leży na bieli pod zielonymi nadtytułami (`QLabel#sectionTitle`, Lato 700, wersaliki, odstęp 0,09 em) i liniami 1 px (`QFrame#groupSep`). Kafel ma właściwość `variant` = `panel` / `plain` / `drop` (`make_tile(..., variant=)`, QSS `QFrame#bentoTile[variant=…]`). L2 (białe pola) jest JAŚNIEJSZE od L1 — mapuj rolą, nie arytmetyką; menu/listy rozwijane/podpowiedzi = rola `overlay`, nie L4. Drabina L3/L4 w QSS nie występuje.
- **Przyciski 2.6.5 (S6, S13):** żółty tylko `footerConvert` („Konwertuj”, bez wersalików); zielony główny w oknach dialogowych (`primaryBtn`, `footerPrimary`, `saveChoicePrimary`, `updateDialogAction`, `updateToastInstall`); obrysowany drugorzędny najwyżej JEDEN w grupie; reszta „cicha”: `toolBtn`, `btnUpdatePath` i `setProperty("quiet", True)` — bez ramki, tło `icon_bg` na bieli / białe na panelu (reguły zależne od przodka generuje `themes._quiet_rules`). Przycisk z samą ikoną = `iconBtn` (kwadrat z kodu). Napisy przycisków wersalikami ustawia filtr `typography.py` (wyjątki `BUTTON_NO_UPPERCASE`).
- **Pułapka: ponowne nałożenie arkusza (zmiana motywu w działającym programie).** (1) Qt przywraca widżetom czcionkę sprzed naszego `setFont` i NIE wysyła Polish ani Show — filtr typografii musi reagować też na `FontChange`, inaczej część przycisków i nadtytułów gubi wersaliki. (2) QSS wpisuje w widżet własne min/max (`#iconBtn`: min 0) i kasuje `setFixedSize` z kodu — po `apply_theme` wołaj `_square_icon_buttons()`. Zrzuty ze skryptu (`apply_theme` + `_repolish`) tego NIE pokazują; sprawdzaj klikając prawdziwy przełącznik (`QTest.mouseClick(win._theme_toggle)`), test `test_theme_toggle_keeps_uppercase_labels_and_icon_button_sizes`.
- **Pułapka: `_flush_layouts` tylko dla bieżącego widoku.** Aktywowanie układów ukrytych, pustych widżetów (nakładka konwersji) sprawia, że `QScrollArea.sizeHint()` zapamiętuje (0, 0) — lista kart zostawała na 54 px z paskiem przewijania.
- **Okno 2.6.5 (`app/window_fit.py`):** przy starcie i zmianie trybu rozmiar = potrzeba bieżącego widoku, przycięta do dostępnego obszaru ekranu (z ramką 8/31/8/8); nie mieści się → gęstość 1, 2 (odstępy 16 → 12 → 8), potem przewijanie prawego panelu ze stopką na wierzchu. Rozmiar ustawiony ręcznie: `ui/window_size_<tryb>`, honorowany tylko gdy się mieści. Zapisany podział kolumn nie wyłącza dopasowania (błąd do 2.6.4). Dowody i tabela 16 ekranów: `BIN\dev\logs\v2.6.5\B3\okno-tabela.md`.
- **Pola wyboru 2.6.5:** cały wskaźnik to obraz stanu (`icons/cb-<styl>-<tryb>-<stan>.png`, radio `rb-…`, 80×80, generator `generate_check_icons.py` z ról `check_*`), bo QSS nie narysuje obrysu 1,5 px. Po każdym `sync_design_tokens.py` uruchom oba generatory ikon. Stare `check-<styl>-<tryb>.png` i `check-light/dark.png` są nieużywane.
- **Kolory tylko przez sync:** `python scripts/sync_design_tokens.py` → `palettes.py` (ROLES, LADDER, TAGS, SHAPE). W QSS, widżetach i generatorach nie ma wartości na sztywno (wyjątki: zasłona modalna ciemnych stylów `_SCRIM`, zaznaczony wiersz w ciemnych = L4 — DS nie ma roli „zaznaczony wiersz”).
- **2.6.6 (DS 2.0.7):** wielkość liter przycisków wg S18 — WERSALIKI tylko zielony główny i jeden obrysowany; ciche, żółty „Konwertuj”, linki, ikony zwykłą wielkością. Reguła w jednym miejscu: `typography.wants_uppercase(btn)` (nazwa obiektu + właściwość `quiet` w chwili zdarzenia; filtr słucha też `DynamicPropertyChange`, przycisk, który przestał się kwalifikować, traci wersaliki). Lista plików w jasnych stylach: białe wiersze z linią 1 px zamiast pasów (`@LIST_ALT_BG@`, `@LIST_ROW_LINE@` w `_theme_tokens`). Odstęp między kolumnami: `Density.col_gap` ≥ 12 px (pion osobno). Tytuł programu w pasku trybu zaawansowanego NIE mieści się przy szerokości 1077 px — decyzja kierownika głównego: nie dodawać.
- **Testy tylko na izolowanych ustawieniach:** `tests/conftest.py` daje każdemu testowi własny plik INI (od 2.6.5). Wcześniej testy pisały do prawdziwego rejestru usera (`ui/window_size_advanced = 1280×920` z testu sprawiło, że zbudowany program otworzył się w rozmiarze z testu). Skrypty zrzutów: `capture_ui._isolate_settings()`. Stary „znany” błąd `test_segregate_checkbox` zniknął razem z izolacją.
- **Dowód po prawdziwej akcji:** zrzuty ze skryptu (`apply_theme` + repolish) ukryły usterkę zmiany motywu w 2.6.5. Stan, do którego user dochodzi kliknięciem (motyw, tryb), sprawdzaj zdarzeniem na widżecie (`QTest.mouseClick`), nie wywołaniem funkcji wewnętrznej.
- **2.6.7 nowy wygląd (wydane 20.10.2026):** tryb prosty = pigułki formatu + jeden „Konwertuj” (`simple_format_pills`, `_simple_target_format`), ~70 px między częściami (`Density.section_gap` 70/48/28, układy w `_section_layouts`); tryb zaawansowany = szary `cardPanel` z białymi `SectionCard` (zwijane, stan w `ui/collapsed_sections`), `format_combo` to teraz `FormatPills` (ten sam interfejs co `FormatMultiCombo`, który zostaje w kodzie z testem, ale okno go nie używa). Okno Ustawienia = jedna strona z kotwicami, Opcje zaawansowane = karty z `SwitchBox` (nadal `QCheckBox`: `resize_enable`, `crop_enable`). Szczegóły i zrzuty: README (sekcja „Nowy wygląd czterech części”).
- **Pułapki 2.6.7:** (1) `FormGrid` przełącza układ (etykieta z boku ↔ nad polem) w `resizeEvent` wg szerokości, więc `_measure_needed` zależy od BIEŻĄCEJ szerokości — testy poziomu 0 i progu paska przewijania robi się przy szerokości „zwykłej” (≥ 1280) i na ekranie 1920×1300 (przy 1152 PNG schodzi na poziom 1). (2) Min. szerokość przycisku z QSS potrafi być mniejsza niż napis — `pin_button_min_widths` w `_flush_layouts` to naprawia; lista modelu tła (`bg_model_combo`) ma to samo w `_flush_layouts`. (3) Pigułki mają wersaliki wyłączone WŁAŚCIWOŚCIĄ `pigulka` (nie nazwą obiektu) — `typography.wants_uppercase`. (4) Zebra ciemnych stylów w DS 2.0.10 = L2, więc lista plików ma linie 1 px we wszystkich stylach. (5) Stan zwinięcia kart jest zapamiętywany w ustawieniach, więc `capture_ui.py` zeruje go przed każdym oknem (`save_collapsed_sections([])`) — bez tego kolejne zrzuty dziedziczą zwinięte karty.
- **Wydanie bez kasowania (2.6.7):** `package_release.ps1` / `build_installer.ps1` kasują rekurencyjnie — dla agenta zakazane. Używaj `scripts/package_release_safe.ps1 -Stage build`, potem `-Stage installer`, `-Stage zip` (ten sam `-Stamp`): przenosi stare na bok do `build\_old-<stamp>`, podpisuje na C:, nie rusza starych setupów ani ZIP-ów. Potem commit, `git push origin main`, `gh release create` z `*-setup.exe` i `InyfinnPhotoResizer-vX.Y.Z.zip`, SHA256 z GitHuba vs lokalne.
- **Zauważone, niezmienione (stary kod):** w `FormatSettingsDialog.get_options` pole „Tylko bezstratny (oxipng)” (PNG) nadpisuje „Bezstratny WebP” (oba piszą w `FormatOptions.lossless`), a „Zachowaj dane EXIF / IPTC” na kartach PNG, WebP i GIF nie jest nigdzie czytane. Znane, do osobnej decyzji (nie naprawiane w 2.6.7 na polecenie kierownika).
- **2.6.8 (20.10.2026, kod i testy gotowe; wydanie osobno):** (1) tryb prosty: kafelek plików = zwykły panel L1, miejsce na pliki to biały `QFrame#dropField` (S79); wiersze listy białe + linia 1 px, wariant `drop` kafelka zostaje w QSS bez użycia. (2) Zapis jawnie (S82/S83): `app/save_conflicts.py` (zdania `saveInfo`, zajęte cele, nazwy z dopiskiem), `SaveConflictDialog`/`ask_save_conflict` → `"suffix"`/`"overwrite"`/`None`; tryb prosty pyta tylko przy zajętych nazwach, zaawansowany jednym pytaniem (zamiast `ask_overwrite_inplace` na plik); w opisach nie ma `_conv`, w rdzeniu plik nadal dostaje `_conv`. (3) GIF (S81): pigułki sposobu, widoczne tylko pola wybranego sposobu (`FormGrid.set_row_visible`, nic wyszarzonego); `compress_gif` quality: własne kolory/lossy zawsze gdy `colors is not None`. (4) Oddech: `SIMPLE_ROW_GAP` 20/16/12, opis kafelka 6 px; wysokość trybu prostego liczy się przy szerokości, jaką okno dostanie (`_measure_w`). **Pułapka:** zdania pod polami zawijają się w wąskim oknie, więc pomiar wysokości przy szerokości domyślnej dawał za mało i dół trybu prostego (rząd Film → GIF) wpadał pod przewijanie. **Pułapka narzędzia:** `findChildren` w PySide6 nie przyjmuje krotki typów — filtruj `isinstance`.
- Dark/light: tokeny QSS, bez hardcoded kolorów light w dark mode.
- Dokumentacja operacyjna: **tylko** `BIN/dev/` — nigdy w korzeniu projektu.
- **2.6.9 (26.10.2026) TIFF z przezroczystością:** `image_loader._cmyk_array_to_rgb` kładł CMYK+alfa (Photoshop, `ExtraSamples=1` = alfa przemnożona) na CZARNE tło — PNG wychodził z czarnym tłem. Teraz loader zwraca RGBA, cofa przemnożenie (`_unpremultiply`), spłaszcza dopiero zapis do formatu bez alfy (biało, `rgb_bitmap`). Drugi błąd: RGB+alfa (4 kanały) szedł do gałęzi CMYK — teraz CMYK tylko gdy `photometric == 5`. Test: `tests/test_tiff_alpha.py`.
- **Pułapka stacji (26.10.2026):** na komputerze KRZYSZTOFWI coś ubijało każdy `python.exe` (także systemowy) po ok. 1 s, bez śladu i z kodem 0; `pythonw.exe` żył. Testy i build szły przez `pythonw.exe` (`Start-Process -RedirectStandardOutput`, tymczasowa kopia `package_release_safe.ps1` z `pythonw`). Pełne `pytest tests` trwa ok. 43 min. Przyczyny nie znaleziono.
- **2.6.10 (26.10.2026) przełącznik motywu:** `ThemeToggle` to teraz podklasa `SwitchBox` (ten sam przełącznik co w Opcjach zaawansowanych) z napisem „Ciemny motyw”, włączony = ciemny. Usunięte: rysowane słońce/księżyc, etykieta „Motyw”, blok QSS `#themeToggleWidget` (min 72×32 + margines), tokeny `@SWITCH_SUN@`/`@SWITCH_MOON@`, `_readable_on`, `_luminance`. API bez zmian: `toggled(bool)`, `set_dark`, `is_dark`.
- **2.6.12 (16.12.2026):** (1) gęstość odstępów dobierana też po ręcznej zmianie rozmiaru okna (`_density_for_current_size`, opóźnienie 60 ms), min. wysokość okna = treść przy poziomie 2 (`fit_window_size`). (2) Skrypt aktualizacji: nowy folder rozpakowania przy każdej próbie, rozpakowanie przez `System.IO.Compression.ZipFile` (w czystym Windows Sandbox `Expand-Archive` nie załadował modułu), czeka na każdy proces z folderu instalacji. Błąd Ewy („llvmlite.dll używany przez inny proces”) odtworzony w Sandbox: plik w starym folderu `inyfinn-update-<v>` w TEMP trzymany przez inny proces, `Remove-Item` w skrypcie 2.6.11 pada. Kto ma 2.6.11 i ten błąd: raz ręcznie setup 2.6.12.
- **Repo do wydania:** na tej stacji nie ma klonu gita (X: bez `.git`). Wydanie 2.6.12: płytki klon do scratchpada, skopiowane zmienione pliki (różnice X: vs repo były tylko CRLF), commit, push, `gh release create`.
- **Test w Windows Sandbox:** plik `.wsb` z folderem `in` (tylko odczyt: setupy, ZIP, skrypty aktualizacji wygenerowane z `_build_script_body` ze ścieżkami profilu WDAGUtilityAccount, `layout=flat`) i `out` (raport, zrzuty), `LogonCommand` uruchamia test PowerShell; instalacja `/VERYSILENT`, tytuł okna = wersja.
- **2.6.13 (kod gotowy 16.12.2026, NIE wydany, czeka na zgodę Krzysztofa):** domyślnie bez ukrytych danych (`keep_metadata=False`, `core/transforms/srgb.py` przelicza ICC na sRGB przed zapisem, TIFF `keep="icc"` bez przeliczania, jedno pole w `FormatSettingsDialog`, migracja `migrations/keep_metadata_off_2613`, `strip_metadata_file` usunięta, testy `tests/test_metadata_strip.py`). PNG: przy „zachowaj” pngquant/oxipng i tak zdejmują dane (bez zmian). HTTPS przez `utils/net.py` (certifi + magazyn Windows).
- **Sandbox, prawdziwa aktualizacja z 2.6.11 (16.12.2026):** (1) na świeżym Windows sprawdzanie i pobieranie padają: `CERTIFICATE_VERIFY_FAILED` (Python nie dociąga certyfikatów głównych GitHuba; api.github.com i serwer plików mają różne łańcuchy). Naprawione w 2.6.13 przez certifi. (2) Po „dociągnięciu” certyfikatów (Invoke-WebRequest na oba adresy) 2.6.11 pobiera ZIP, ale jej skrypt pada na `Expand-Archive` (moduł się nie ładuje) — naprawione w 2.6.12 (ZipFile .NET). Wniosek: z 2.6.11 nie da się pewnie zaktualizować automatycznie, ręcznie setup. Automat UIA w sandboksie: przycisk „Zainstaluj”, potem okno „Tak”; pozycji menu Qt „Sprawdź aktualizacje…” UIA nie znajduje.

## 2.6.13 wydana (16.12.2026)

- GitHub Release v2.6.13 (Latest), commity a912f25 i a88c3f2. SHA256: setup e69e2cfe…, zip acb842d7….
- Ręczne pobranie, gdy auto-aktualizacja zawiedzie: `utils/update_config.RELEASES_PAGE_URL` (releases/latest),
  przycisk „Pobierz ręcznie” w `UpdateDialog`, `ManualDownloadDialog` po nieudanej instalacji
  (`consume_pending_update` wykrywa znacznik z inną wersją), okno błędu w skrypcie PS (`Show-DkErrorDialog`).
- Okna skryptu aktualizacji w stylu DK: `utils/update_ui_ps.py` (zwykły string wstawiany do f-stringa skryptu).
  Czcionki kopiowane z `_internal/.../themes/fonts` do %TEMP% przed wczytaniem (wczytany plik jest zablokowany,
  a robocopy podmienia `_internal`).
- PUŁAPKA: PowerShell traktuje „ ” ‘ ’ jak zwykłe cudzysłowy. W kodzie skryptu (poza komentarzami) tylko proste
  cudzysłowy; pilnuje tego `tests/test_update_errors.py`.
- Błędy po ludzku: `utils/update_errors.friendly_update_error`, techniczny tekst tylko pod „Pokaż szczegóły”
  (zasada usera, DS reguła S149).

## 2.6.14 przygotowana, NIE wydana (16.12.2026)

- Aktualizacja sprząta pliki starej wersji: `CLEANUP_PS` w `utils/update_apply.py` (`Remove-StaleFiles`). Kasuje pojedyncze
  pliki z `_internal`, których nie ma w nowej paczce. Bezpieczniki: folder musi nazywać się `_internal`, leżeć w `$InstallRoot`
  (nie korzeń dysku), mieć `inyfinn_resizer\`, nie być linkiem; nowa paczka ≥ 100 plików; bez wchodzenia w junction/linki.
  Nigdy nie przerywa aktualizacji. Czego nie usunie → `updates/leftovers.txt`.
- Po restarcie `utils/update_leftovers.retry_leftovers` ponawia (tylko pliki w `_internal`), resztę pokazuje okno DK
  z „Otwórz folder” i ścieżkami pod „Pokaż szczegóły” (`UpdateManager._show_leftovers`).
- setup.exe: `CurStepChanged(ssInstall)` w `.iss` robi `DelTree({app}\_internal)` tylko, gdy jest nasz EXE i `_internal\inyfinn_resizer`.
- NAPRAWIONE: w 2.6.13 usuwanie tła padało (`UnboundLocalError: opts` w `pipeline._save_pillow_rgba`). Trzeba wydać 2.6.14.
- Testy: `tests/test_update_cleanup.py` (junction nie jest śledzony, zablokowany plik ląduje na liście, obcy folder nietknięty).
