"""Client HTTP robuste : retries, backoff, blocage propre du quota Google."""

import time
import urllib.parse

import httpx

from .config import Config


def _is_image(data: bytes) -> bool:
    return (
        data[:3] == b"\xff\xd8\xff"
        or data[:8] == b"\x89PNG\r\n\x1a\n"
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
        or data[:6] in (b"GIF87a", b"GIF89a")
    )


class HttpClient:
    def __init__(self, cfg: Config):
        self._cfg = cfg
        self._blocked_hosts: set[str] = set()
        self._client = httpx.Client(
            headers={
                "User-Agent": cfg.user_agent,
                "Accept": "application/json, image/*, */*",
                "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
            },
            timeout=cfg.timeout,
            follow_redirects=True,
            max_redirects=5,
        )

    def close(self) -> None:
        self._client.close()

    def _request(
        self, url: str, retries: int | None = None, timeout: float | None = None
    ) -> httpx.Response | None:
        host = urllib.parse.urlparse(url).netloc
        if host in self._blocked_hosts:
            return None
        max_retries = self._cfg.retries if retries is None else retries
        for attempt in range(max_retries + 1):
            try:
                response = (
                    self._client.get(url, timeout=timeout)
                    if timeout is not None
                    else self._client.get(url)
                )
            except httpx.HTTPError as exc:
                if attempt < max_retries:
                    time.sleep(min(2**attempt, 8))
                    continue
                print(f"   [warn] HTTP fail {url[:80]} : {exc}")
                return None
            if response.status_code == 200:
                return response
            if response.status_code == 429:
                if "googleapis" in host:
                    print("   [warn] Google Books : quota 429 atteint, source "
                          "desactivee pour cette session (ajoute "
                          "GOOGLE_BOOKS_API_KEY dans .env)")
                    self._blocked_hosts.add(host)
                    return None
                if attempt < max_retries:
                    time.sleep(min(2**attempt, 8))
                    continue
            if response.status_code >= 500 and attempt < max_retries:
                time.sleep(min(2**attempt, 8))
                continue
            print(f"   [warn] HTTP {response.status_code} {url[:80]}")
            return None
        return None

    def get_json(self, url: str) -> dict | None:
        response = self._request(url)
        if response is None:
            return None
        try:
            data = response.json()
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    def get_bytes(self, url: str) -> bytes | None:
        # Images : aucun retry et timeout court (il y a presque toujours
        # d'autres candidates ; un retry sur un serveur lent coute 10 s).
        # Les requetes JSON gardent leurs retries complets.
        response = self._request(url, retries=0, timeout=min(self._cfg.timeout, 10.0))
        if response is None:
            return None
        data = response.content
        if len(data) < 1500 or not _is_image(data):
            return None
        return data
