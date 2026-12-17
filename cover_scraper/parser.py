"""Lecture du fichier de livres : une ligne par livre, 'Titre - Auteur'."""

import re
from pathlib import Path

# Separateur " - " uniquement (espaces autour) : les titres avec des
# tirets internes comme "post-quantique" ne sont jamais coupes.
_SEPARATOR = re.compile(r"\s+[-\u2013\u2014]\s+")


def parse_line(line: str) -> tuple[str, str] | None:
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    # "Titre - " (auteur vide) devient "Titre -" apres strip : on retire
    # ce tiret final avant de chercher le separateur titre/auteur.
    line = re.sub(r"\s+[-\u2013\u2014]\s*$", "", line)
    parts = _SEPARATOR.split(line, maxsplit=1)
    titre = parts[0].strip()
    auteur = parts[1].strip() if len(parts) > 1 else ""
    if not titre:
        return None
    return titre, auteur


def parse_livres_file(path: Path) -> list[tuple[str, str]]:
    """Livres du fichier, doublons retires (insensible a la casse)."""
    if not path.exists():
        return []
    livres: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    for line in text.splitlines():
        parsed = parse_line(line)
        if parsed is None:
            continue
        key = (parsed[0].lower(), parsed[1].lower())
        if key not in seen:
            seen.add(key)
            livres.append(parsed)
    return livres


def find_input_file(requested: Path) -> Path:
    """Retrouve le fichier meme si la casse differe (Livres.txt/livres.txt)."""
    if requested.exists():
        return requested
    folder = requested.parent if str(requested.parent) else Path(".")
    for candidate in folder.iterdir() if folder.exists() else []:
        if candidate.is_file() and candidate.name.lower() == requested.name.lower():
            return candidate
    return requested
