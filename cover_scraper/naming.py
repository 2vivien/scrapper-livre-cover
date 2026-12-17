"""Noms de fichiers de sortie : le titre du livre, lisible et portable."""

import re
import unicodedata
from pathlib import Path

_ILLEGAL = re.compile(r'[\\/:*?"<>|]')
_SPACES = re.compile(r"\s+")


def clean_name(text: str, max_len: int = 110) -> str:
    """Nom de fichier propre : accents conserves, espaces en underscores.

    Tronque sur un espace (pas au milieu d'un mot) pour rester lisible.
    """
    text = unicodedata.normalize("NFC", text or "")
    text = _ILLEGAL.sub("", text)
    text = _SPACES.sub("_", text.strip()).strip("_. ")
    if len(text) <= max_len:
        return text or "livre"
    cut = text[:max_len]
    if "_" in cut:
        cut = cut.rsplit("_", 1)[0]
    return cut.strip("_") or "livre"


def filename_for(titre: str, auteur: str = "") -> str:
    """Ex : 'Le_Secret.jpg' ou 'Le_Secret_Rhonda_Byrne.jpg'."""
    name = clean_name(titre)
    if auteur and auteur.strip():
        name = f"{name}_{clean_name(auteur, max_len=50)}"
    return f"{name}.jpg"


def unique_path(path: Path) -> Path:
    """Si un autre livre a deja pris ce nom, ajoute un suffixe -2, -3..."""
    if not path.exists():
        return path
    stem, suffix, counter = path.stem, path.suffix, 2
    candidate = path.with_name(f"{stem}-{counter}{suffix}")
    while candidate.exists():
        counter += 1
        candidate = path.with_name(f"{stem}-{counter}{suffix}")
    return candidate
