"""Point d'entree CLI : lit la liste, traite chaque livre, ecrit les rapports."""

import argparse
import json
import sys
import time
from pathlib import Path

from . import __version__
from .config import Config
from .http_client import HttpClient
from .parser import find_input_file, parse_livres_file
from .pipeline import process_book


def _elapsed(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes} min {secs:02d} s" if minutes else f"{secs} s"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scraper de couvertures de livres (meilleure qualite)"
    )
    parser.add_argument("--livres", dest="input_file", default=None,
                        help="fichier liste (defaut : .env INPUT_FILE ou Livres.txt)")
    parser.add_argument("--sortie", dest="output_dir", default=None,
                        help="dossier de sortie (defaut : .env OUTPUT_DIR ou couvertures)")
    parser.add_argument("--force", action="store_true",
                        help="re-telecharger meme si la couverture existe deja")
    parser.add_argument("--limite", type=int, default=None,
                        help="ne traiter que les N premiers livres (test rapide)")
    args = parser.parse_args(argv)

    cfg = Config.from_env()
    if args.input_file:
        cfg = _replace(cfg, input_file=Path(args.input_file))
    if args.output_dir:
        cfg = _replace(cfg, output_dir=Path(args.output_dir))
    if args.force:
        cfg = _replace(cfg, force=True)

    input_path = find_input_file(cfg.input_file)
    livres = parse_livres_file(input_path)
    if args.limite:
        livres = livres[: args.limite]
    if not livres:
        print(f"Aucun livre trouve dans {input_path}")
        print("Format attendu : une ligne par livre, 'Titre - Auteur' "
              "(l'auteur est optionnel).")
        return 2

    out_dir = cfg.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Scraper couvertures v{__version__} - {len(livres)} livres")
    print(f"Entree : {input_path} | Sortie : {out_dir}/ | "
          f"workers : {cfg.workers} | force : {'oui' if cfg.force else 'non'}")

    started = time.monotonic()
    results: list[dict] = []
    client = HttpClient(cfg)
    try:
        for titre, auteur in livres:
            results.append(process_book(client, cfg, titre, auteur, out_dir))
    finally:
        client.close()

    report_path = out_dir / "_rapport.json"
    report_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    echecs = [r for r in results if r["statut"] == "echec"]
    echecs_path = out_dir / "_echecs.txt"
    echecs_path.write_text(
        "".join(
            f"{r['titre']} - {r['auteur']} ({r.get('raison', '?')})\n"
            if r["auteur"] else f"{r['titre']} ({r.get('raison', '?')})\n"
            for r in echecs
        ),
        encoding="utf-8",
    )
    ok = sum(1 for r in results
             if r["statut"] in ("ok", "deja_present", "petite"))
    print(f"\nTermine en {_elapsed(time.monotonic() - started)} : "
          f"{ok}/{len(results)} couvertures, {len(echecs)} echecs")
    print(f"Rapport : {report_path}")
    print(f"Echecs a revoir manuellement : {echecs_path}")
    return 0 if echecs == [] else 1


def _replace(cfg: Config, **changes) -> Config:
    from dataclasses import replace

    return replace(cfg, **changes)


if __name__ == "__main__":
    sys.exit(main())
