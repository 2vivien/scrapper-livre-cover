"""Source Audnexus (index Audible) : pochette de livre audio.

Chez l'utilisateur, api.audnexus.com est injoignable (DNS) : la source
se desactive proprement pour toute la session apres le premier echec
reseau, sans jamais ralentir les autres sources.
"""

import threading
import urllib.parse

from ..config import Config
from ..http_client import HttpClient
from .common import Candidate

_lock = threading.Lock()
_dead = False


def upgrade_image(url: str) -> str:
    """Pochette Audible en plus grand : 500x500 ou _SL500_ -> 1200."""
    return url.replace("500x500", "1200x1200").replace("_SL500_", "_SL1200_")


def _author_names(book: dict) -> str:
    names: list[str] = []
    for entry in book.get("authors") or []:
        names.append(entry.get("name", "") if isinstance(entry, dict) else str(entry))
    if not names and book.get("author"):
        names.append(str(book["author"]))
    return ", ".join(name for name in names if name)


def candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    global _dead
    with _lock:
        if _dead:
            return []
    params = urllib.parse.urlencode({"title": titre, "author": auteur})
    try:
        data = client.get_json(f"https://api.audnexus.com/books?{params}")
    except Exception:
        with _lock:
            _dead = True
        print("   [warn] source Audnexus injoignable, desactivee pour cette session")
        return []
    if data is None:
        with _lock:
            _dead = True
        print("   [warn] source Audnexus injoignable, desactivee pour cette session")
        return []
    if not isinstance(data, list):
        return []
    found: list[Candidate] = []
    for rank, book in enumerate(data[:5]):
        image = book.get("image") or ""
        if not image:
            continue
        found.append(
            Candidate(
                url=upgrade_image(image),
                source="Audnexus",
                doc_title=book.get("title") or titre,
                doc_author=_author_names(book),
                rank=rank,
            )
        )
    return found
