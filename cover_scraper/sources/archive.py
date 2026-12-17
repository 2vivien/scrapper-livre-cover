"""Source Internet Archive : recherche avancee + service de couverture."""

import urllib.parse

from ..config import Config
from ..http_client import HttpClient
from .common import Candidate, title_variants


def candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    docs: list[dict] = []
    for variant in title_variants(titre)[:2]:
        query_text = f'title:"{variant}"'
        if auteur:
            query_text += f' AND creator:"{auteur}"'
        params = [
            ("q", query_text),
            ("fl[]", "identifier"),
            ("fl[]", "title"),
            ("fl[]", "creator"),
            ("rows", 10),
            ("output", "json"),
        ]
        data = client.get_json(
            "https://archive.org/advancedsearch.php?"
            + urllib.parse.urlencode(params)
        )
        docs = (data or {}).get("response", {}).get("docs", [])
        if docs:
            break
    found: list[Candidate] = []
    for rank, doc in enumerate(docs):
        identifier = doc.get("identifier")
        if not identifier:
            continue
        found.append(
            Candidate(
                url=f"https://archive.org/services/img/{identifier}",
                source="Internet Archive",
                doc_title=doc.get("title") or titre,
                doc_author=doc.get("creator") or "",
                rank=rank,
            )
        )
    return found
