"""Candidats, normalisation de texte et filtre de pertinence au titre."""

import re
import unicodedata
from dataclasses import dataclass, replace
from difflib import SequenceMatcher

from ..config import Config

SOURCE_ORDER = {
    "Audnexus": 0,
    "iTunes Audiobook": 1,
    "Google Books": 2,
    "Open Library": 3,
    "Internet Archive": 4,
}

# Les sources audio cherchent par mots-cles flous, pas par titre exact :
# leur seuil de pertinence est releve (voir _min_relevance).
AUDIO_SOURCES = {"Audnexus", "iTunes Audiobook"}


@dataclass(frozen=True)
class Candidate:
    url: str
    source: str
    doc_title: str
    doc_author: str = ""
    rank: int = 0
    relevance: float = 0.0


def _min_relevance(cand: Candidate, cfg: Config) -> float:
    """Seuil exige selon la source (0,60 pour l'audio, sinon le reglage)."""
    return 0.60 if cand.source in AUDIO_SOURCES else cfg.min_similarity


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = text.encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def similarity(requested: str, found: str) -> float:
    """Ratio de caracteres pur, sans boost.

    Les anciens boosts "tokens inclus" faisaient passer de mauvais
    livres : "Le Secret" dans "Le secret de l'Espadon - Tome 3"
    montait a 0.88 alors que c'est un autre livre.
    """
    req, doc = normalize_text(requested), normalize_text(found)
    if not req or not doc:
        return 0.0
    return round(SequenceMatcher(None, req, doc).ratio(), 3)


def relevance(titre: str, auteur: str, cand: Candidate) -> float:
    score = similarity(titre, cand.doc_title)
    if auteur and cand.doc_author:
        score = 0.75 * score + 0.25 * similarity(auteur, cand.doc_author)
    return round(score, 3)


def title_variants(titre: str) -> list[str]:
    """Titre complet, puis titre principal avant virgule ou deux-points."""
    variants = [titre.strip()]
    for sep in (",", ":"):
        if sep in titre:
            main = titre.split(sep, 1)[0].strip()
            if len(main.split()) >= 2 and normalize_text(main) not in {
                normalize_text(v) for v in variants
            }:
                variants.append(main)
    return variants


def filter_candidates(
    candidates: list[Candidate], titre: str, auteur: str, cfg: Config
) -> list[Candidate]:
    """Les couvertures dont le document correspond vraiment au livre.

    Si rien n'atteint le seuil, on garde les meilleurs candidats a partir
    de 0.55 (titres traduits par ex. "The 48 Laws of Power" a 0.57).
    En dessous, mieux vaut un echec explicite qu'une couverture d'un
    autre livre (ex. "La détermination nominale" a 0.455).
    """
    scored = [replace(c, relevance=relevance(titre, auteur, c)) for c in candidates]
    kept = [c for c in scored if c.relevance >= _min_relevance(c, cfg)]
    if not kept:
        kept = [
            c
            for c in scored
            if c.source not in AUDIO_SOURCES and c.relevance >= 0.55
        ]
    kept.sort(
        key=lambda c: (-c.relevance, SOURCE_ORDER.get(c.source, 9), c.rank, c.url)
    )
    return kept[: cfg.max_candidates]
