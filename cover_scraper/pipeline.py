"""Traitement d'un livre : collecte, meilleure couverture, sauvegarde."""

from collections import Counter
from pathlib import Path

from .config import Config
from .http_client import HttpClient
from .naming import filename_for, unique_path
from .scoring import save_as_jpeg, valid_size
from .selection import choose_best, download_candidates
from .sources import collect_candidates
from .sources.common import filter_candidates


def _result(titre, auteur, statut, raison="", **extra):
    base = {"titre": titre, "auteur": auteur, "statut": statut}
    if raison:
        base["raison"] = raison
    base.update(extra)
    return base


def _existing_result(titre, auteur, target: Path, cfg: Config):
    """Resultat de reprise si une couverture exploitable est deja la."""
    if cfg.force or not target.exists():
        return None
    size = valid_size(target, cfg.min_width, cfg.min_height)
    if size:
        print(f"   [skip] deja presente : {target.name} ({size[0]}x{size[1]})")
        return _result(titre, auteur, "deja_present", "",
                       fichier=target.name, largeur=size[0], hauteur=size[1])
    petite = valid_size(target, 120, 120)
    if petite:
        print(f"   [skip] deja presente (petite) : {target.name} "
              f"({petite[0]}x{petite[1]})")
        return _result(titre, auteur, "petite", "sous le seuil de taille",
                       fichier=target.name, largeur=petite[0],
                       hauteur=petite[1])
    return None


def process_book(
    client: HttpClient, cfg: Config, titre: str, auteur: str, out_dir: Path
) -> dict:
    print(f"\n📖 {titre} - {auteur}" if auteur else f"\n📖 {titre}")
    target = out_dir / filename_for(titre, auteur)
    existing = _existing_result(titre, auteur, target, cfg)
    if existing is not None:
        return existing

    raw = collect_candidates(client, cfg, titre, auteur)
    counts = Counter(c.source for c in raw)
    kept = filter_candidates(raw, titre, auteur, cfg)
    print(f"   candidats : {dict(counts)} -> {len(kept)} apres filtre titre")
    if not kept:
        print("   [echec] aucun document assez proche du titre")
        return _result(titre, auteur, "echec",
                       "aucun document assez proche du titre",
                       candidats=len(raw))

    outcomes, tried = download_candidates(client, cfg, kept)
    best, best_small, valid_count = choose_best(outcomes)
    petite = best is None and best_small is not None
    if petite:
        best = best_small
        print(f"   [warn] aucune grande couverture, petite gardee "
              f": {best[0].width}x{best[0].height}")
    if best is None:
        print(f"   [echec] {tried} candidates testees, aucune exploitable"
              f" (min {cfg.min_width}x{cfg.min_height}, placeholders exclus)")
        return _result(titre, auteur, "echec",
                       "aucune image exploitable", candidats=tried)

    score, data, cand = best
    # Force ou fichier illisible : on ecrase. Hors force, un fichier valide
    # de meme nom appartient a un autre livre : suffixe (-2, -3...).
    if target.exists() and not cfg.force and valid_size(target, 120, 120):
        out_path = unique_path(target)
    else:
        out_path = target
    try:
        save_as_jpeg(data, out_path)
    except Exception:
        out_path.write_bytes(data)
    print(f"   [OK] {score.width}x{score.height} - {out_path.name} "
          f"({valid_count} valides, {tried} candidates testees)")
    print(f"        source : {cand.source} | titre doc : {cand.doc_title} "
          f"| pertinence {cand.relevance:.2f}")
    print(f"        url : {cand.url}")
    return _result(
        titre, auteur, "petite" if petite else "ok",
        "sous le seuil de taille" if petite else "",
        fichier=out_path.name, largeur=score.width, hauteur=score.height,
        format=score.fmt, score=int(score.score), source=cand.source,
        titre_document=cand.doc_title, auteur_document=cand.doc_author,
        pertinence=cand.relevance, url=cand.url,
        candidats=tried, images_valides=valid_count,
    )
