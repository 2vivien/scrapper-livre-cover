"""Validation et score qualite d'une couverture (Pillow)."""

import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

_LAPLACIAN = ImageFilter.Kernel(
    (3, 3), [-1, -1, -1, -1, 8, -1, -1, -1, -1], scale=1, offset=0
)


@dataclass(frozen=True)
class ImageScore:
    score: float
    width: int
    height: int
    fmt: str
    sharpness: float
    valid: bool
    reason: str = ""
    small: bool = False  # vraie couverture, mais sous le seuil de taille


def _invalid(w: int, h: int, fmt: str, reason: str) -> ImageScore:
    return ImageScore(0.0, w, h, fmt, 0.0, False, reason)


def score_image(data: bytes, min_w: int, min_h: int) -> ImageScore:
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:
        return _invalid(0, 0, "?", "image illisible")
    w, h = img.size
    fmt = img.format or "?"
    if fmt not in ("JPEG", "PNG", "WEBP", "GIF"):
        return _invalid(w, h, fmt, "format non image")
    if w < 120 or h < 120:
        return _invalid(w, h, fmt, "trop petite")
    small = w < min_w or h < min_h
    gray = img.convert("L")
    lo, hi = gray.getextrema()
    if hi - lo < 8:
        return _invalid(w, h, fmt, "image vierge (placeholder)")
    hist = gray.histogram()
    total = max(sum(hist), 1)
    if max(hist) / total > 0.995:
        return _invalid(w, h, fmt, "image vierge (placeholder)")
    ratio = h / max(w, 1)
    if ratio < 0.5 or ratio > 2.6:
        return _invalid(w, h, fmt, "ratio improbable pour une couverture")
    ratio_bonus = 1.0 if 1.15 <= ratio <= 1.85 else 0.75
    thumb = gray.resize((min(w, 400), min(h, 600)))
    variances = ImageStat.Stat(thumb.filter(_LAPLACIAN)).var
    sharpness = variances[0] if variances else 0.0
    sharp_factor = 1.0 + min(sharpness, 900.0) / 300.0
    score = min(w, 2200) * min(h, 2200) * sharp_factor * ratio_bonus
    return ImageScore(score, w, h, fmt, sharpness, not small, "", small)


def valid_size(path: Path, min_w: int, min_h: int) -> tuple[int, int] | None:
    """Dimensions si le fichier existant est une couverture exploitable."""
    try:
        if path.stat().st_size < 1500:
            return None
        with Image.open(path) as img:
            w, h = img.size
            img.verify()
    except Exception:
        return None
    if w < min_w or h < min_h:
        return None
    return w, h


def save_as_jpeg(data: bytes, path: Path) -> None:
    """Re-encode en JPEG propre (fond blanc si transparence)."""
    img = Image.open(io.BytesIO(data))
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        background = Image.new("RGBA", img.size, (255, 255, 255, 255))
        background.alpha_composite(img)
        img = background.convert("RGB")
    else:
        img = img.convert("RGB")
    img.save(path, "JPEG", quality=92, optimize=True, progressive=True)
