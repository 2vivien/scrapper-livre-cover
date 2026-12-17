"""Source iTunes (livres audio) : pochette en 1200x1200 via artworkUrl100.

L'URL se termine par "/100x100bb.jpg" ; on la passe en 1200x1200bb
pour avoir la vraie pochette en haute resolution.
"""

import urllib.parse

from ..config import Config
from ..http_client import HttpClient
from .common import Candidate


def upgrade_artwork(url: str) -> str:
    return url.replace("100x100bb", "1200x1200bb")


def candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    term = f"{titre} {auteur}".strip()
    params = urllib.parse.urlencode(
        {"term": term, "media": "audiobook", "limit": 5}
    )
    data = client.get_json(f"https://itunes.apple.com/search?{params}")
    results = (data or {}).get("results", [])
    found: list[Candidate] = []
    for rank, result in enumerate(results):
        artwork = result.get("artworkUrl100") or ""
        if not artwork:
            continue
        found.append(
            Candidate(
                url=upgrade_artwork(artwork),
                source="iTunes Audiobook",
                doc_title=result.get("collectionName") or titre,
                doc_author=result.get("artistName") or "",
                rank=rank,
            )
        )
    return found
