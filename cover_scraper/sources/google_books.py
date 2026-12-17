"""Source Google Books : imageLinks en haute resolution (zoom=0)."""

import re
import urllib.parse

from ..config import Config
from ..http_client import HttpClient
from .common import Candidate, title_variants

_SIZES = ("extraLarge", "large", "medium", "smallThumbnail", "thumbnail")


def _upgrade(url: str) -> str:
    url = url.replace("http://", "https://")
    url = url.replace("zoom=1", "zoom=0").replace("&edge=curl", "")
    url = re.sub(r"&w=\d+", "", url)
    url = re.sub(r"&h=\d+", "", url)
    return url


def _volumes(
    client: HttpClient, cfg: Config, query: str, lang: str | None
) -> list[dict]:
    params = {"q": query, "maxResults": 10}
    if lang:
        params["langRestrict"] = lang
    if cfg.google_books_api_key:
        params["key"] = cfg.google_books_api_key
    url = "https://www.googleapis.com/books/v1/volumes?" + urllib.parse.urlencode(params)
    data = client.get_json(url)
    return data.get("items", []) if data else []


def candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    queries: list[str] = []
    for variant in title_variants(titre)[:2]:
        if auteur:
            queries.append(f"intitle:{variant} inauthor:{auteur}")
        queries.append(variant)
    items: list[dict] = []
    for query in queries:
        items = _volumes(client, cfg, query, "fr") or _volumes(
            client, cfg, query, None
        )
        if items:
            break
    found: list[Candidate] = []
    seen_urls: set[str] = set()
    for rank, item in enumerate(items):
        info = item.get("volumeInfo", {})
        links = info.get("imageLinks", {})
        parts = [info.get("title", "")]
        if info.get("subtitle"):
            parts.append(info["subtitle"])
        doc_title = " ".join(p for p in parts if p) or titre
        doc_author = ", ".join(info.get("authors") or [])
        chosen = [links[key] for key in _SIZES if links.get(key)]
        for offset, raw_url in enumerate(chosen[:2]):
            url = _upgrade(raw_url)
            if url not in seen_urls:
                seen_urls.add(url)
                found.append(Candidate(url, "Google Books", doc_title,
                                       doc_author, rank * 10 + offset))
    return found
