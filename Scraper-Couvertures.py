"""
Scraper de couvertures de livres - meilleure qualite (v2).

Sources legales et gratuites, sans cle obligatoire :
  - Open Library (recherche + API Covers)
  - Google Books (imageLinks haute resolution, cle optionnelle via .env)
  - Internet Archive (advancedsearch + service de couverture)

Pour chaque livre de Livres.txt, la meilleure couverture trouvee est
enregistree dans couvertures/ sous le nom du livre, par exemple :
  couvertures/Le_Secret.jpg
  couvertures/Réfléchissez_et_devenez_riche.jpg

Usage :
  python Scraper-Couvertures.py [--livres Livres.txt] [--sortie couvertures]
                                [--force] [--limite 5]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cover_scraper.cli import main

if __name__ == "__main__":
    sys.exit(main())
