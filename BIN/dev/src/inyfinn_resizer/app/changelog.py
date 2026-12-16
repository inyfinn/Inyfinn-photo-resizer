"""Wbudowany changelog — Pomoc → Changelog (zawsze w EXE)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialogButtonBox,
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from inyfinn_resizer import __version__
from inyfinn_resizer.app.dialogs.base_dialog import AppDialog, apply_dialog_layout, polish_dialog_buttons
from inyfinn_resizer.app.widgets.layout_helpers import SECTION_GAP

# Najnowsza wersja pierwsza. Aktualizuj przy każdym wydaniu.
CHANGELOG: list[tuple[str, str, list[str]]] = [
    (
        "2.6.14",
        "2026-12-16",
        [
            "Naprawione usuwanie tła: w 2.6.13 kończyło się błędem.",
            "Aktualizacja usuwa pliki poprzedniej wersji, których nowa już nie używa. Folder programu nie puchnie od starych bibliotek.",
            "Usuwa tylko pliki wewnątrz folderu programu i tylko gdy jest w nim Inyfinn Photo Resizer. Ustawień, modeli i logów nie rusza.",
            "Gdy jakiegoś pliku nie da się usunąć (np. trzyma go antywirus), aktualizacja i tak się kończy. Program spróbuje ponownie i pokaże listę z przyciskiem „Otwórz folder”.",
            "Instalator setup.exe też czyści pliki starej wersji przed instalacją.",
        ],
    ),
    (
        "2.6.13",
        "2026-12-16",
        [
            "Program domyślnie wyrzuca ukryte dane zdjęcia (EXIF, XMP, IPTC, miniatury, historia Photoshopa). JPG z Photoshopa jest przez to wyraźnie lżejszy, np. 167 KB → 99 KB.",
            "Kolory zostają: zdjęcie z profilem (np. Adobe RGB) jest przed zapisem przeliczane na sRGB. Wcześniej WebP i AVIF z takiego zdjęcia wychodziły z wyblakłymi kolorami.",
            "W ustawieniach formatu jest jedno pole „Zachowaj dane zdjęcia (aparat, autor, historia)” dla wszystkich formatów. TIFF zachowuje profil kolorów.",
            "Sprawdzanie aktualizacji działa też na świeżym Windows (wcześniej błąd certyfikatu i aktualizacja się nie pojawiała).",
            "Gdy aktualizacja się nie uda, program mówi po ludzku dlaczego i daje przycisk „Pobierz ręcznie” do strony z najnowszą wersją. Techniczne logi są pod „Pokaż szczegóły”. Ten przycisk jest też zawsze w oknie Aktualizacje.",
            "Okna instalacji aktualizacji są w stylu Dobra Kaloria.",
        ],
    ),
    (
        "2.6.12",
        "2026-12-16",
        [
            "Po zmniejszeniu okna odstępy same się zagęszczają, a okna nie da się zmniejszyć tak, żeby dół (rząd Jakość) był ucięty.",
            "Aktualizacja nie przerywa się już błędem „plik llvmlite.dll jest używany przez inny proces”: każda próba rozpakowuje się do nowego folderu (bez modułu Expand-Archive, który w czystym Windows bywa niedostępny) i ponawia do 5 razy.",
        ],
    ),
    (
        "2.6.11",
        "2026-11-18",
        [
            "Preset Rossmann wg specyfikacji 2026: PNG bez tła, kadr dokładnie do krawędzi produktu, krótszy bok min. 1200 px, dłuższy max 3800 px, plik do 5 MB (najpierw kompresja, dopiero potem mniejszy wymiar).",
            "Nazwy plików dla Rossmanna: EAN_g.png (front), EAN_t.png (tył). EAN program wpisuje sam: z karty wprowadzenia w 1-MATERIAŁY, z pliku z EAN w nazwie albo z kodu kreskowego na zdjęciu tyłu. Pole EAN można poprawić.",
            "Sieć wybierzesz też w trybie prostym (pole „Sieć”). Przy każdym zdjęciu widać jego rolę (główne, tył, front, boki...) i gotową nazwę; rolę zmienisz z listy, a dwa pliki z tą samą rolą program pokazuje od razu.",
            "ALDI, dm i Amazon: cały produkt mieści się w kwadracie (wcześniej góra i dół wysokiej wizki były ucinane).",
            "Pasek u góry jest niższy, przyciski i lista sieci mają tę samą wysokość.",
            "Kopie tej samej strony (FRONT-S, FRONT.jpg, -SKLEP) program pomija sam i bierze większy plik PNG; w trybie prostym rolę i gotową nazwę widać w wierszu listy plików.",
            "Zdjęcie JPG bez przezroczystości: zanim ruszy konwersja dla sieci, program proponuje pobranie modelu usuwania tła.",
        ],
    ),
    (
        "2.6.10",
        "2026-10-26",
        [
            "Przełącznik motywu w prawym górnym rogu jest prostszy: zwykły przełącznik z napisem „Ciemny motyw”, taki sam jak w „Opcjach zaawansowanych”. Włączony = ciemny motyw. Zniknęło słońce i księżyc na gałce.",
        ],
    ),
    (
        "2.6.9",
        "2026-10-26",
        [
            "TIFF z przezroczystym tłem (np. element z Photoshopa w CMYK) po konwersji do PNG, WebP, AVIF albo TIFF zostaje przezroczysty. Wcześniej program kładł go na czarnym tle.",
            "Krawędzie takiego elementu są czyste, bez ciemnej obwódki. Do JPEG i innych formatów bez przezroczystości tło jest białe, jak dotąd.",
            "TIFF w RGB z przezroczystością program brał wcześniej za CMYK i psuł mu kolory. Teraz czyta go poprawnie.",
        ],
    ),
    (
        "2.6.8",
        "2026-10-20",
        [
            "Tryb prosty: pliki wrzucasz do białego pola w szarym panelu (wcześniej cały panel był jedną wielką beżową ramką). Nagłówek, przyciski „Dodaj pliki”, „Dodaj folder”, „Wyczyść” i liczba plików zostają na szarym, a lista plików leży na białym tle, z cienką linią między nazwami.",
            "Program mówi, co zrobi z zapisem. Pod polem „Folder” stoi jedno zdanie: zapis obok oryginałów, ten sam folder co zdjęcia albo nazwa wybranego folderu. W trybie zaawansowanym takie zdanie jest w karcie „Zapis plików” i zmienia się razem z przełącznikami.",
            "Pytanie o zajęte nazwy: gdy plik o takiej nazwie już jest (także gdy zapisujesz w tym samym folderze i w tym samym formacie), program pyta „Zapisz obok z dopiskiem” albo „Nadpisz”. Bezpieczna droga, czyli zapis obok z dopiskiem w nazwie, jest zaznaczona i działa po Enter. Gdy żadna nazwa nie jest zajęta, program nie pyta o nic. W trybie zaawansowanym jedno takie pytanie zastąpiło pytanie o każdy plik osobno.",
            "GIF w oknie „Ustawienia…”: sposób zmniejszania wybierasz przyciskami „Jakość”, „Mniej klatek” i „ULTRA”. Widać tylko pola wybranego sposobu, żadne nie jest wyszarzone, a pod przyciskami jest jedno zdanie, co ten sposób robi z animacją. „Mniej klatek” ma listę „Zostaw klatek” (od 90% do 15%), „ULTRA” ma „Najwyżej klatek” i „Lossy”.",
            "Film → GIF: dwa sposoby, „Płynnie” i „ULTRA”, i jedno pole liczbowe z pełną nazwą: „Klatki na sekundę” albo „Liczba zatrzymań”. W oknie „Ustawienia…” „Płynnie” ma jeszcze „Najwięcej klatek” z wyjaśnieniem, że to bezpiecznik dla długich filmów.",
            "Poprawka GIF-a w sposobie „Jakość”: gdy lossy wynosiło 0, program po cichu wracał do wbudowanego ustawienia i pomijał wybraną liczbę kolorów. Teraz 0 znaczy po prostu „bez lossy”.",
            "Więcej oddechu w trybie prostym: większe odstępy między wierszami (Folder, Format, Jakość, Film → GIF) i między tytułem pola plików a jego opisem. Odstępy między częściami ekranu bez zmian.",
            "Z opisów w programie zniknął techniczny dopisek z nazwy pliku. Zamiast niego jest „z dopiskiem w nazwie”.",
            "Funkcje konwersji się nie zmieniły.",
        ],
    ),
    (
        "2.6.7",
        "2026-10-20",
        [
            "Nowy wygląd czterech części programu, w stylu Dobra Kaloria (jak sklep i program „Stwórz prezentację”): tryb prosty, tryb zaawansowany, okno „Ustawienia…” i okno „Opcje zaawansowane”.",
            "Tryb prosty: format wybierasz PRZED konwersją. Zamiast kolorowych kafli PNG, JPG i AVIF, które od razu konwertowały, są pigułki „Jak oryginał”, PNG, JPG, AVIF i WebP, a potem jeden żółty przycisk „Konwertuj”. Film nadal zapisuje się jako GIF.",
            "Tryb prosty: suwak jakości ma własny rząd z podpisem i liczbą, a „Wybierz folder…” to zwykły, mały przycisk obok pola z folderem — także w wąskim oknie. Części ekranu (pliki, folder, format i jakość, Konwertuj) dzieli większy odstęp.",
            "Tryb zaawansowany: ustawienia leżą w białych kartach na szarym panelu (Format i jakość, Tło i warianty, Wymiary, Zapis plików), nazwy po lewej, pola po prawej. „Ustawienia…” jest w nagłówku karty, cztery przyciski nad listą plików układają się po dwa, a „Zamknij” i „Konwertuj” stoją w jednym rzędzie.",
            "Każdą kartę zwiniesz kliknięciem w jej nagłówek: zostaje tytuł i jedna linia podsumowania, np. „Tło zostaje · bez segregowania”. Program pamięta, które karty zwinąłeś.",
            "Rozszerzenia (PNG, JPG, WebP, AVIF, GIF) wybierasz pigułkami, po kilka naraz; rzadsze (TIFF, HEIC, BMP, JPEG 2000, PDF) są pod przyciskiem „Inne”. Wybór nie zwija się po każdym kliknięciu. Przy usuwaniu tła nadal można wybrać tylko formaty z przezroczystością.",
            "Okno „Ustawienia…”: jedna przewijana strona z sekcjami JPEG, PNG, WebP, AVIF, GIF i Zaawansowane oraz skrótami u góry, zamiast zakładek nad dużym pustym polem. Opis formatu stoi na górze sekcji.",
            "Okno „Opcje zaawansowane”: białe karty na szarym tle; „Włącz…” to przełącznik w nagłówku karty, a wyłączona treść jest przygaszona.",
            "Przyciski z ramką mają jaśniejszy, szary obrys zamiast prawie czarnego.",
            "Okno można zwęzić do około 900 px: siatki układają się węziej (nazwa nad polem), nic na siebie nie nachodzi i nic nie jest ucięte.",
            "Ciemne style: lista plików nie ma już pasów, wiersze oddziela cienka linia — tak samo jak w jasnych.",
            "Funkcje programu się nie zmieniły. Jedyna różnica w obsłudze: w trybie prostym najpierw wybierasz format, potem klikasz „Konwertuj”.",
        ],
    ),
    (
        "2.6.6",
        "2026-10-06",
        [
            "Spokojniejsze przyciski: wielkie litery zostały tylko na zielonym przycisku głównym i na jednym przycisku z ramką. „Dodaj pliki”, „Dodaj folder”, „Usuń”, „Wyczyść”, „Przywróć preset”, „Aktualizuj ścieżkę”, „Przeglądaj” i żółty „Konwertuj” są pisane zwykłymi literami.",
            "Lista plików w jasnych stylach: białe wiersze oddzielone cienką linią zamiast szarych pasów.",
            "Przewodnik w menu Pomoc: sekcje bez ramek, rozdzielone cienką linią.",
            "Odstęp między listą plików a ustawieniami ma co najmniej 12 px także na niskim ekranie.",
            "Okno wyników: nazwy plików mieszczą się jak w 2.6.4 (węższa kolumna „Lp.”).",
            "Podgląd pliku: ścieżka folderu łamie się po ukośniku, a nie po „C:”.",
            "Ciemne style: znaczniki formatów PNG, JPG i AVIF mają wyraźnie różne kolory (design system Dobra Kaloria 2.0.7).",
            "Funkcje programu się nie zmieniły.",
        ],
    ),
    (
        "2.6.5",
        "2026-10-06",
        [
            "Nowy wygląd — jak sklep dobrakaloria.pl i program „Stwórz prezentację” (design system Dobra Kaloria 2.0): białe okno, tekst prawie czarny, ciemna zieleń w tytule, nadtytułach, ikonach i suwakach. Szary jest tylko jeden blok na ekranie (lista plików albo strefa upuszczania), reszta ustawień leży na bieli pod zielonymi nadtytułami.",
            "Mniej ramek: przyciski w rzędach („Dodaj pliki”, „Dodaj folder”, „Usuń”, „Wyczyść”, „Aktualizuj ścieżkę”, „Przeglądaj”) nie mają obrysu, znaczniki formatów też nie. W oknach dialogowych główny przycisk jest zielony, żółty został tylko „Konwertuj”.",
            "Kolorowe znaczniki formatów: PNG, JPG, AVIF i pozostałe mają każdy swój kolor — ten sam w trybie prostym i w oknie konwersji.",
            "Pola wyboru są jasne w środku: po zaznaczeniu zielony ptaszek w białym polu, nie ciemny kwadrat. Zaznaczony plik na liście ma jasnozielone tło, ikona pliku i znak ✕ są cały czas widoczne.",
            "Okno po uruchomieniu i po zmianie trybu dopasowuje się do ekranu: nigdy nie jest większe niż ekran i pokazuje wszystko bez ręcznego rozciągania. Na niskim ekranie program zmniejsza odstępy, a gdy to nie wystarcza, przewija prawy panel — „Konwertuj” zawsze widać.",
            "Rozmiar okna ustawiony ręcznie jest pamiętany (osobno dla trybu prostego i zaawansowanego), jeśli mieści się na ekranie.",
            "Odstęp między listą plików a ustawieniami po prawej. Usunięta linijka „Krok po kroku…”, która zsuwała sekcje w dół.",
            "Okno konwersji: lista kart plików dopasowuje wysokość do liczby plików — trzy karty widać bez przewijania, dłuższa lista przewija się wewnątrz.",
            "Ostrzejsze ikony liniowe; ikony plików na liście mają 20 px i zmieniają kolor razem z motywem.",
            "Ciemne style: kolory bez zmian, ten sam układ i te same kształty co w jasnych.",
            "Funkcje programu się nie zmieniły.",
        ],
    ),
    (
        "2.6.4",
        "2026-10-05",
        [
            "Czytelniej, w stylu programu „Stwórz prezentację” (design system Dobra Kaloria 1.5.0): białe tło okna i kremowe karty, jak w programie do prezentacji. Karty nie mają już ciemnego obrysu — tylko cienką, jasną ramkę.",
            "Większe napisy w całym programie: zwykły tekst 15 px (było 13), etykiety i podpowiedzi 14 px, nagłówki kart 22 px. Większe przyciski i pola (40 px, „Konwertuj” 48 px) i więcej odstępu między elementami.",
            "Dobra Kaloria 1 · zieleń, jasny: zamiast zielonkawego tła — biel i krem, zieleń tylko w akcentach (przyciski, przełączniki, nagłówki sekcji).",
            "Dobra Kaloria 1 · zieleń, ciemny: cieplejszy — kremowy tekst, miodowe etykiety, żółtawa zieleń akcentów, głębsze poziomy przechodzą w oliwkę.",
            "Dobra Kaloria 2 · krem, ciemny: ciemniejsze brązy na wszystkich poziomach (tło, karty, pola, ramki, tagi).",
            "Okno mieści się na ekranie 1366×768 (minimalna wysokość 700 px).",
            "Funkcje programu się nie zmieniły.",
        ],
    ),
    (
        "2.6.3",
        "2026-09-30",
        [
            "Jeden język wizualny Dobra Kaloria (design system 1.4.0): tło okna, karty, pola i elementy w polach mają stałe, delikatne stopnie jasności. W trybie jasnym im głębiej, tym odrobinę ciemniej, w ciemnym — odrobinę jaśniej. Nigdzie nie ma już czystej bieli.",
            "Pola do wypełniania, listy plików, tabela wyników i podgląd są minimalnie ciemniejsze niż w 2.6.2 — lepiej odcinają się od karty.",
            "Przyciski formatu (PNG, JPG, AVIF) i znaczniki formatu w oknie konwersji mają odcień wybranego stylu — każdy format lekko inną barwę, zawsze z napisem.",
            "Okno „Nie wybrano folderu zapisu”: bezpieczne zapisanie obok z dopiskiem w nazwie jest teraz głównym żółtym przyciskiem i działa po Enter. „Nadpisz oryginały” to przycisk z ramką — nie da się go wybrać przypadkiem.",
            "Kafelek „Kolory” (PNG, GIF) nie ma już pustego miejsca nad suwakiem: stoi pod „Tło i warianty”, a „Wymiary” obok — obie kolumny równej wysokości.",
            "Menu, rozwijane listy i podpowiedzi w kolorach stylu.",
            "Funkcje programu się nie zmieniły.",
        ],
    ),
    (
        "2.6.2",
        "2026-09-30",
        [
            "Nowy ekran startowy w stylu Dobra Kaloria — taki sam jak w programie do tworzenia prezentacji: zielone tło, logo, nazwa programu czcionką Mindset.",
            "Na dole widać, że program się ładuje: kręcące się kółko, „Uruchamiam program…”, ile jeszcze zostało (np. „zostało ok. 5 s”) i żółty pasek postępu.",
            "Czas oczekiwania program liczy z poprzedniego uruchomienia na tym komputerze (za pierwszym razem 6 s, z dysku sieciowego 15 s).",
            "Ekran startowy znika dokładnie wtedy, gdy pojawia się okno programu — nigdy go nie zasłania.",
            "Nowa ikona programu (zielony kafelek „RE” z design systemu Dobra Kaloria) — na pulpicie, w pasku zadań, w oknie i w instalatorze.",
            "Wszystkie przyciski w stylu Dobra Kaloria: „Przeglądaj” zamiast wersalików, ikony przycisków w kolorze tekstu (bez pomarańczowego folderu, zielonego plusa i czerwonego minusa), „Anuluj” / „Zamknij” / „Później” jako podkreślony link, jedna żółta akcja na okno.",
            "Funkcje programu się nie zmieniły.",
        ],
    ),
    (
        "2.6.1",
        "2026-09-30",
        [
            "Cały program w stylu programu do tworzenia prezentacji (design system Dobra Kaloria), nie tylko kolory: nagłówki czcionką Mindset wielkimi literami, tekst Lato, małe etykiety sekcji wersalikami.",
            "Nowe przyciski: główna akcja żółta (jedna na ekran, 44 px), pozostałe z zieloną ramką, „Zamknij” jako podkreślony link. Pola z ramką i wyraźnym zielonym fokusem, zaokrąglenia 4 / 8 / 12 px.",
            "Dwa style kolorów do wyboru w menu Narzędzia → Styl kolorów: „Dobra Kaloria 1 · zieleń” i „Dobra Kaloria 2 · krem”. Każdy ma tryb jasny i ciemny — przełącza je suwak słońce/księżyc.",
            "Zieleń: jasny szałwiowy albo ciemna leśna zieleń. Krem: jasny kremowy (jak w 2.6.0) albo ciemny krem.",
            "Dawne motywy indygo zostały usunięte. Ustawienia są przeniesione tak, żeby wygląd się nie cofnął: ciemny → zieleń ciemna, kremowy z 2.6.0 → krem jasny, nowa instalacja → zieleń jasna.",
            "Funkcje programu się nie zmieniły — tylko wygląd.",
        ],
    ),
    (
        "2.6.0",
        "2026-09-30",
        [
            "Nowy wygląd: zmieniamy design na ten z programu do tworzenia prezentacji „Stwórz prezentację” (design system Dobra Kaloria). Motyw „Dobra Kaloria” jest teraz domyślny.",
            "Ciepłe, jasne tło, zieleń marki, żółty przycisk głównej akcji (Konwertuj, OK), ciemnobrązowy tekst zamiast czarnego, czcionka Lato dołączona do programu, łagodniej zaokrąglone karty.",
            "Kto miał dotąd domyślny jasny motyw, dostaje raz nowy wygląd. Ciemny motyw zostaje ciemny. Dawny jasny i ciemny są dalej w menu Narzędzia; suwak słońce/księżyc przełącza między ostatnim jasnym motywem a ciemnym.",
            "Okno konwersji: bez czarnych pasów między kartami plików.",
            "Funkcje programu się nie zmieniły — tylko wygląd.",
        ],
    ),
    (
        "2.5.2",
        "2026-09-22",
        [
            "GIF z filmu bierze wymiary z filmu. Zamiast szerokości w pikselach jest „Rozmiar” od 1% do 100% — 100% to oryginał, 50% z filmu 1000 px daje 500 px. Program nigdy nie powiększa.",
            "Nowe ustawienie „Klatki na sekundę” — tempo gotowego GIF-a. Zastępuje mylce „próbkowanie filmu”.",
            "ULTRA ma własne pole „liczba zatrzymań”, a limit klatek trybu równomiernego nie przycina już po cichu dłuższych filmów.",
            "Tryb prosty pyta o jedną liczbę zależnie od trybu: klatki na sekundę albo liczbę zatrzymań.",
        ],
    ),
    (
        "2.5.1",
        "2026-09-21",
        [
            "Tryb prosty obsługuje filmy: wrzuć MP4, MOV albo WebM i naciśnij Konwertuj — wyjdzie GIF.",
            "Gdy na liście jest film, pojawia się kafelek „Film → GIF” z wyborem trybu (płynnie albo ULTRA) i liczby klatek. Przy samych zdjęciach kafelek jest schowany.",
            "Film ma na liście własną ikonę, więc nie myli się ze zdjęciem.",
        ],
    ),
    (
        "2.5.0",
        "2026-09-21",
        [
            "Filmy → GIF. Wrzuć MP4, MOV, WebM, MKV lub AVI — program zrobi z nich GIF-a.",
            "Tryb ULTRA: fragmenty, w których obraz stoi, stają się jedną klatką trzymaną tyle samo czasu. Długość animacji zostaje bez zmian, a plik jest wielokrotnie mniejszy.",
            "W Ustawieniach GIF: liczba klatek, szerokość i tryb (równomiernie albo ULTRA).",
        ],
    ),
    (
        "2.4.12",
        "2026-09-18",
        [
            "PNG → JPG: czerwienie i drobny kolorowy tekst nie bledną — od jakości 70% JPG zapisuje kolor w pełnej dokładności (4:4:4). Wymiary obrazu bez zmian.",
            "JPG zapisuje się raz — wcześniej był kodowany ponownie kilka razy, a każde kodowanie traciło jakość.",
            "Suwak jakości znów działa dla zdjęć z zielonymi detalami poniżej 70% (wcześniej zawsze wychodziło 92%).",
            "Ustawienia JPG → „Dokładność koloru”: automatycznie / pełny kolor / oszczędny.",
            "Lista plików: zaznaczanie z Ctrl i Shift, usuwanie klawiszem Delete, ikoną ✕ przy pliku i z menu pod prawym przyciskiem.",
            "Tryb prosty nie wpisuje już sam folderu z poprzedniej sesji. Bez wybranego folderu program pyta, gdzie zapisać.",
            "Okno wyników pokazuje, gdzie zapisano pliki, i ma przycisk „Pokaż w folderze”.",
            "Wybór folderu otwiera się przy zdjęciach, a nie w folderze programu.",
        ],
    ),
    (
        "2.4.11",
        "2026-09-18",
        [
            "Tryb prosty: przyciski mają równą wysokość — Konwertuj i PNG/JPG/AVIF po 36 px w jednej linii, pozostałe kontrolki po 32 px.",
            "Pole ścieżki i „Wybierz folder…” mają tę samą wysokość, a ścieżka jest czytelniejsza.",
        ],
    ),
    (
        "2.4.10",
        "2026-09-18",
        [
            "Program nie zamyka się już nagle podczas pobierania aktualizacji (zdarzało się przy wolnym łączu).",
            "To samo zabezpieczenie po anulowaniu konwersji — przerwana konwersja nie może zamknąć programu.",
            "Diagnostyka: zmienna INYFINN_STDERR_FILE zapisuje komunikaty błędów do pliku.",
        ],
    ),
    (
        "2.4.9",
        "2026-09-18",
        [
            "Bez zmian w programie — wydanie sprawdzające, czy aktualizacja instaluje się sama.",
        ],
    ),
    (
        "2.4.8",
        "2026-09-17",
        [
            "Instalator ma ~200 MB zamiast 2 GB. Model usuwania tła pobiera się raz, przy pierwszym użyciu „Usuń tło” (Szybko 214 MB, Najlepsza jakość 928 MB), z paskiem postępu i kontrolą sumy SHA256.",
            "Naprawione usuwanie tła na nowym komputerze: w paczce były uszkodzone pliki modeli, przez co program po cichu pobierał 1 GB przy pierwszym użyciu.",
            "Aktualizacja sprawdza sumę kontrolną pobranej paczki i zamyka tylko tę kopię aplikacji, którą aktualizuje.",
            "Animacje: GIF → WebP, animowany WebP → GIF/WebP i GIF ze zmianą wymiaru zachowują wszystkie klatki i czasy (wcześniej zostawała jedna klatka).",
            "Suwak Skali działa także dla GIF — wcześniej plik był tylko kopiowany bez zmiany wymiaru.",
            "JPEG2000: plik .jp2 jest prawdziwym JPEG2000 (wcześniej był to zwykły JPEG ze złym rozszerzeniem).",
            "Dezinstalator usuwa folder logs — koniec komunikatu „niektóre elementy nie mogły zostać usunięte”.",
        ],
    ),
    (
        "2.4.7",
        "2026-09-15",
        [
            "Instalator podpisany Authenticode (wydawca Inyfinn) — bez „Nieznany wydawca” na stacji z certyfikatem.",
            "Stare setup.exe są usuwane przy nowym buildzie, żeby nie odpalać 2.4.2 zamiast bieżącej wersji.",
        ],
    ),
    (
        "2.4.6",
        "2026-09-15",
        [
            "Usuwanie tła: sieć na wymiarze wyjścia (max 2560 px), nie na pełnym 20 MP.",
            "Alpha matting tylko do 1600 px — na większych wieszało partię.",
            "Kompresja PNG szybsza: pngquant bez trybu 1, oxipng -o 1 --fast, bez Pillow optimize.",
            "EXE nie serializuje już całej konwersji jedną kłódką — tylko sam inference rembg.",
        ],
    ),
    (
        "2.4.5",
        "2026-09-14",
        [
            "Anulowanie konwersji działa: kolejka odpada od razu, overlay znika po Tak.",
            "Dialog „Przerwać konwersję?” nie chowa się pod overlayem.",
        ],
    ),
    (
        "2.4.4",
        "2026-09-14",
        [
            "Overlay konwersji: czytelne nazwy plików, bez nachodzących liter i zlepionego „PNG” z nazwą.",
            "Pasek postępu na kafelku ma własny tor — widać go od pierwszych procentów.",
        ],
    ),
    (
        "2.4.3",
        "2026-09-14",
        [
            "Naprawiony start: ucięty results_dialog i śmieci na końcu main_window nie blokują już splasha.",
            "Gdy uruchomienie się wywali, widać komunikat z błędem zamiast wiecznego kółka.",
        ],
    ),
    (
        "2.4.2",
        "2026-09-10",
        [
            "Tryb prosty bez folderu: pytanie, czy nadpisać oryginały, czy zapisać obok z dopiskiem w nazwie.",
            "PNG poniżej 70% jakości schodzi z PNG-24 na PNG-8 (paleta) — dużo mniejszy plik, przezroczystość zostaje.",
            "PNG bez tła zostaje PNG bez tła. Format wyjścia = format oryginału, chyba że wybierzesz inny.",
            "Obok Konwertuj: trzy przyciski w obrysie PNG / JPG / AVIF — konwersja do innego formatu.",
            "Dopracowane okna postępu i wyników (pełne nazwy, czytelna oszczędność, bez mylącego „Kompresja 100%”).",
            "Pomoc → Changelog — lista zmian każdej wersji.",
        ],
    ),
    (
        "2.3.1",
        "2026-09-01",
        [
            "Domyślny start w trybie prostym.",
            "Poprawki układu kafelków i nagłówka.",
        ],
    ),
    (
        "2.3.0",
        "2026-09-01",
        [
            "Tryb prosty i zaawansowany (przełącznik w nagłówku).",
            "Prosty przepływ: wrzuć zdjęcia → jakość → folder → Konwertuj.",
        ],
    ),
    (
        "2.2.0",
        "2026-09-01",
        [
            "Nowy układ kafelków Bento.",
            "Jeden arkusz stylów z tokenami jasnego i ciemnego motywu.",
        ],
    ),
]


class ChangelogDialog(AppDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("helpGuideDialog")
        self.setWindowTitle("Changelog — Inyfinn Photo Resizer")
        self.setMinimumSize(520, 480)
        self.resize(600, 620)

        root = QVBoxLayout(self)
        apply_dialog_layout(root)

        intro = QLabel(
            f"Co nowego w kolejnych wydaniach. Teraz masz wersję {__version__}."
        )
        intro.setObjectName("helpGuideIntro")
        intro.setWordWrap(True)
        root.addWidget(intro)

        scroll = QScrollArea()
        scroll.setObjectName("helpGuideScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        body = QWidget()
        body.setObjectName("helpGuideBody")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 4, 0)
        body_lay.setSpacing(SECTION_GAP)

        for version, date, bullets in CHANGELOG:
            body_lay.addWidget(_version_block(version, date, bullets))

        body_lay.addStretch()
        scroll.setWidget(body)
        root.addWidget(scroll, stretch=1)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        polish_dialog_buttons(buttons)
        buttons.rejected.connect(self.reject)
        close_btn = buttons.button(QDialogButtonBox.Close)
        if close_btn:
            close_btn.clicked.connect(self.accept)
        root.addWidget(buttons)


def _version_block(version: str, date: str, bullets: list[str]) -> QFrame:
    box = QFrame()
    box.setObjectName("helpGuideSection")
    outer = QVBoxLayout(box)
    outer.setContentsMargins(12, 10, 12, 10)
    outer.setSpacing(8)

    title = QLabel(f"v{version}  ·  {date}")
    title.setObjectName("changelogVersion")
    title.setWordWrap(True)
    outer.addWidget(title)

    for line in bullets:
        item = QLabel(f"•  {line}")
        item.setObjectName("helpGuideItem")
        item.setWordWrap(True)
        outer.addWidget(item)
    return box


def show_changelog(parent=None) -> None:
    ChangelogDialog(parent).exec()
