"""Błąd aktualizacji po ludzku: jedno zdanie dla użytkownika, techniczny tekst idzie do „Szczegółów”."""

from __future__ import annotations

# (fragmenty komunikatu technicznego, wyjaśnienie). Pierwsze trafienie wygrywa.
_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("certificate", "ssl"),
     "Windows na tym komputerze nie potwierdził bezpiecznego połączenia z serwerem aktualizacji."),
    (("403", "429", "rate limit"),
     "Serwer aktualizacji chwilowo odmówił, bo było za dużo zapytań. Spróbuj za godzinę."),
    (("timed out", "timeout", "getaddrinfo", "urlopen error", "connection", "network"),
     "Nie udało się połączyć z serwerem aktualizacji. Sprawdź internet albo spróbuj za chwilę."),
    (("sha256", "suma kontrolna", "checksum"),
     "Pobrany plik dotarł uszkodzony."),
    (("używany przez inny proces", "being used by another process"),
     "Jakiś plik programu był jeszcze otwarty, np. przez antywirusa albo drugie okno programu."),
    (("nie można odnaleźć", "cannot find", "no such file", "could not find"),
     "Pobrany pakiet zniknął z dysku albo nie pobrał się do końca."),
    (("odmowa dostępu", "access is denied", "permission"),
     "Windows nie pozwolił podmienić plików programu."),
)

FALLBACK = "Coś na tym komputerze przerwało aktualizację."


def friendly_update_error(message: str) -> str:
    low = (message or "").lower()
    for needles, text in _RULES:
        if any(n in low for n in needles):
            return text
    return FALLBACK
