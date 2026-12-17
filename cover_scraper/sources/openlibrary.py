"""Source Open Library : recherche par titre/auteur + API Covers."""

import urllib.parse

from ..config import Config
from ..http_client import HttpClient
from .common import Candidate, title_variants

_FIELDS = "cover_i,isbn,title,author_name"


def _docs(client: HttpClient, params: dict) -> list[dict]:
    query = urllib.parse.urlencode(params)
    data = client.get_json(f"https://openlibrary.org/search.json?{query}")
    return data.get("docs", []) if data else []


def candidates(
    client: HttpClient, cfg: Config, titre: str, auteur: str
) -> list[Candidate]:
    docs: list[dict] = []
    for variant in title_variants(titre)[:2]:
        params: dict = {
            "title": variant,
            "limit": 10,
            "fields": _FIELDS,
        }
        if auteur:
            params["author"] = auteur
        docs = _docs(client, params)
        if auteur:
            # La recherche titre+auteur peut rater les editions dont
            # l'auteur est orthographie autrement (Sun Tzu/Sunzi...)
            # ou sans couverture exploitable : secours titre seul si
            # moins de 3 documents ont une couverture.
            with_covers = sum(1 for d in docs if d.get("cover_i"))
            if with_covers < 3:
                extra = _docs(client, {"title": variant, "limit": 10,
                                       "fields": _FIELDS})
                known = {d.get("cover_i") for d in docs}
                docs = docs + [d for d in extra
                               if d.get("cover_i") not in known]
        if docs:
            break
    found: list[Candidate] = []
    seen_urls: set[str] = set()
    for rank, doc in enumerate(docs):
        doc_title = doc.get("title") or titre
        doc_author = ", ".join(doc.get("author_name") or [])
        urls = []
        if doc.get("cover_i"):
            # cover_i suffit : les ISBN de la meme edition renvoient
            # exactement la meme image (telechargements en triple sinon).
            urls.append((f"https://covers.openlibrary.org/b/id/"
                         f"{doc['cover_i']}-L.jpg", rank))
        else:
            for isbn in (doc.get("isbn") or [])[:2]:
                urls.append((f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg",
                             rank + 10))
        for url, url_rank in urls:
            if url not in seen_urls:
                seen_urls.add(url)
                found.append(Candidate(url, "Open Library", doc_title,
                                       doc_author, url_rank))
    return found
