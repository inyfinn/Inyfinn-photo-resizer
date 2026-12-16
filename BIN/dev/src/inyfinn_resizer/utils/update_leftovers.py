"""Pliki starej wersji, których skrypt aktualizacji nie zdołał usunąć (lista w updates/leftovers.txt)."""

from __future__ import annotations

from pathlib import Path


def retry_leftovers(updates: Path, root: Path) -> list[Path]:
    """Ponawia usunięcie plików z listy i zwraca te, które nadal zostały. Listę zdejmuje.

    Kasuje tylko pojedyncze pliki wewnątrz `_internal` tej instalacji, nigdy folderów ani linków.
    """
    listing = updates / "leftovers.txt"
    try:
        lines = listing.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    allowed = [(root / "_internal").resolve(), (root / "BIN" / "_internal").resolve()]
    remaining: list[Path] = []
    for line in lines:
        if not line.strip():
            continue
        path = Path(line.strip()).resolve()
        if not path.is_absolute() or not any(path.is_relative_to(a) for a in allowed):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        try:
            path.unlink()
        except OSError:
            remaining.append(path)
    try:
        listing.unlink()
    except OSError:
        pass
    return remaining
