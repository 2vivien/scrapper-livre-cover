"""Configuration lue depuis l'environnement et le fichier .env."""

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ[name])
    except (KeyError, ValueError):
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.environ[name])
    except (KeyError, ValueError):
        return default


@dataclass(frozen=True)
class Config:
    input_file: Path = Path("Livres.txt")
    output_dir: Path = Path("couvertures")
    user_agent: str = "BookCoverScraper/2.0"
    contact_email: str = ""
    google_books_api_key: str = ""
    timeout: float = 20.0
    retries: int = 3
    workers: int = 3  # 3 = optimum mesure (Open Library penalise plus)
    max_candidates: int = 30
    min_width: int = 250
    min_height: int = 250
    min_similarity: float = 0.50
    force: bool = False

    @classmethod
    def from_env(cls, dotenv: Path = Path(".env")) -> "Config":
        _load_dotenv(dotenv)
        email = os.environ.get("CONTACT_EMAIL", "").strip()
        ua = os.environ.get("USER_AGENT", "").strip() or "BookCoverScraper/2.0"
        if email and "mailto:" not in ua:
            ua = f"{ua} (+mailto:{email})"
        return cls(
            input_file=Path(os.environ.get("INPUT_FILE", "Livres.txt")),
            output_dir=Path(os.environ.get("OUTPUT_DIR", "couvertures")),
            user_agent=ua,
            contact_email=email,
            google_books_api_key=os.environ.get("GOOGLE_BOOKS_API_KEY", "").strip(),
            timeout=_float("HTTP_TIMEOUT", 20.0),
            retries=_int("MAX_RETRIES", 3),
            workers=max(1, _int("WORKERS", 3)),
            max_candidates=max(1, _int("MAX_CANDIDATES", 30)),
            min_width=_int("MIN_WIDTH", 250),
            min_height=_int("MIN_HEIGHT", 250),
            min_similarity=_float("MIN_SIMILARITY", 0.50),
            force=os.environ.get("FORCE_REDOWNLOAD", "0") == "1",
        )
