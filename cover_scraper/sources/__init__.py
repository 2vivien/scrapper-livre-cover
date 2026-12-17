"""Collecte parallele des candidates depuis toutes les sources."""

from concurrent.futures import ThreadPoolExecutor

from ..config import Config
from ..http_client import HttpClient
from . import archive, audnexus, google_books, itunes_audiobooks, openlibrary
from .common import Candidate

_SOURCES = (audnexus, itunes_audiobooks, google_books, openlibrary, archive)


def collect_candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    def fetch(source) -> list[Candidate]:
        try:
            return source.candidates(client, cfg, titre, auteur)
        except Exception as exc:  # une source en panne ne tue jamais le run
            print(f"   [warn] source {source.__name__} en echec : {exc}")
            return []

    with ThreadPoolExecutor(max_workers=len(_SOURCES)) as executor:
        results = list(executor.map(fetch, _SOURCES))
    candidates: list[Candidate] = []
    for group in results:
        candidates.extend(group)
    return candidates
