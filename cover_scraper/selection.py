"""Telechargement par lots et choix de la meilleure couverture."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace as dc_replace

from .scoring import score_image
from .sources.common import Candidate


def _download_one(client, cfg, cand):
    data = client.get_bytes(cand.url)
    if data is None:
        return cand, None, None
    score = score_image(data, cfg.min_width, cfg.min_height)
    # Pertinence au carre : une couverture enorme d'un mauvais livre ne
    # doit jamais battre celle, plus petite, du bon livre.
    weighted = score.score * (max(cand.relevance, 0.05) ** 2)
    return cand, dc_replace(score, score=weighted), data


def download_candidates(client, cfg, kept: list[Candidate]):
    """Par lots dans l'ordre de pertinence, arret anticipe si satisfait."""
    outcomes = []
    tried = 0
    with ThreadPoolExecutor(max_workers=cfg.workers) as executor:
        for start in range(0, len(kept), cfg.workers):
            batch = kept[start:start + cfg.workers]
            outcomes.extend(executor.map(
                lambda c: _download_one(client, cfg, c), batch))
            tried += len(batch)
            valids = [s for _, s, d in outcomes
                      if s is not None and d is not None and s.valid]
            if valids:
                best = max(valids, key=lambda s: s.score)
                if (best.height >= 800 or best.width >= 1000
                        or tried >= 12):
                    break
    return outcomes, tried


def choose_best(outcomes):
    """(meilleure valide, meilleure petite en secours, nb de valides)."""
    best = best_small = None
    valid_count = 0
    seen_hashes: set[str] = set()
    for cand, score, data in outcomes:
        if score is None or data is None or score.score <= 0:
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen_hashes:
            continue
        seen_hashes.add(digest)
        if score.valid:
            valid_count += 1
            if best is None or score.score > best[0].score:
                best = (score, data, cand)
        elif score.small:
            # Vraie couverture mais petite : gardee en secours, mieux
            # qu'aucune couverture pour ce livre.
            if best_small is None or score.score > best_small[0].score:
                best_small = (score, data, cand)
    return best, best_small, valid_count
