# Scraper de couvertures de livres

Pour chaque livre de `Livres.txt`, trouve la meilleure couverture
disponible sur des sources legales et gratuites, et l'enregistre dans
`couvertures/` **sous le nom du livre** :

```
couvertures/Le_Secret.jpg
couvertures/Réfléchissez_et_devenez_riche.jpg
couvertures/Les_48_lois_du_pouvoir.jpg
```

## Installation

```bash
python3 -m venv --without-pip .venv
.venv/bin/python https://bootstrap.pypa.io/get-pip.py
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Dependances : `httpx` (HTTP moderne) et `Pillow` (analyse d'images).
Rien d'autre, aucun compte obligatoire.

## Usage

```bash
.venv/bin/python Scraper-Couvertures.py
.venv/bin/python Scraper-Couvertures.py --livres Livres.txt --sortie couvertures
.venv/bin/python Scraper-Couvertures.py --limite 10     # test rapide
.venv/bin/python Scraper-Couvertures.py --force         # tout re-telecharger
```

Format de `Livres.txt` : une ligne par livre, `Titre - Auteur`.
L'auteur est optionnel (`Titre -` tout seul marche aussi, et les
tirets internes des titres comme `post-quantique` sont preserves).

Un deuxieme lancement reprend ou il s'etait arrete : les couvertures
deja presentes ne sont pas re-telechargees (sauf `--force`).

## Sources (toutes legales, gratuites, sans cle obligatoire)

1. **Audnexus / Audible** - pochette du livre audio en 1200x1200.
   Le domaine peut etre injoignable selon le reseau : la source se
   desactive alors proprement pour la session.
2. **iTunes Audiobook** - recherche `media=audiobook`, pochette
   `artworkUrl100` forcee en 1200x1200bb.
3. **Google Books** - `imageLinks` forcees en haute resolution
   (`zoom=0`). Sans cle, le quota journalier partage est vite atteint :
   la source se desactive alors proprement pour la session et les
   autres prennent le relais. Avec une cle gratuite dans `.env`
   (`GOOGLE_BOOKS_API_KEY`), les couvertures sont souvent plus grandes.
4. **Open Library** - recherche par titre/auteur + API Covers
   (couverture `cover_i` prioritaire, ISBN en secours).
5. **Internet Archive** - recherche `advancedsearch` + couverture du
   service `archive.org/services/img`.

Toutes les sources sont interrogees en parallele pour chaque livre ;
une source en panne n'arrete jamais le programme.

## Qualite : la bonne couverture, pas n'importe laquelle

- **Filtre de pertinence** : une couverture n'est gardee que si le titre
  du document trouve correspond vraiment au titre demande. Un seuil
  trop bas livrait de mauvais livres (ex. la grammaire
  « La détermination nominale » pour un livre de motivation) :
  aujourd'hui, mieux vaut un echec explicite qu'une mauvaise couverture.
- **Score image** : resolution, nettete (variance du Laplacien), ratio
  de couverture. Les placeholders (images blanches, 1x1, miniatures)
  sont rejetes.
- **Ponderation par la pertinence au carre** : une enorme couverture
  d'un autre livre ne bat jamais la bonne couverture.
- **Secours « petite »** : si seule une petite couverture reelle existe
  (ex. 180 px), elle est gardee et signalee `petite` dans le rapport,
  plutot que de ne rien livrer.
- Telechargement par lots (ordre de pertinence) avec arret anticipe des
  qu'une bonne couverture est trouvee. `WORKERS=3` est le reglage
  mesure le plus rapide sur Open Library (plus de parallelisme rend le
  serveur plus lent).

## Sorties

- `couvertures/<Titre>[_<Auteur>].jpg` - la meilleure couverture,
  re-encodee en JPEG propre. Le nom de fichier EST le nom du livre.
- `couvertures/_rapport.json` - detail par livre : statut
  (`ok`, `petite`, `deja_present`, `echec`), dimensions, source,
  titre du document trouve, pertinence, URL.
- `couvertures/_echecs.txt` - livres sans couverture exploitable,
  a revoir manuellement.

Code de sortie : `0` si tout est trouve, `1` s'il y a des echecs,
`2` si le fichier de livres est introuvable ou vide.

## Configuration (.env)

Voir `.env.example` pour la liste complete. Les plus utiles :

| Variable | Defaut | Role |
| --- | --- | --- |
| `INPUT_FILE` | `Livres.txt` | Liste des livres |
| `OUTPUT_DIR` | `couvertures` | Dossier de sortie |
| `GOOGLE_BOOKS_API_KEY` | vide | Cle Google Books gratuite (optionnelle) |
| `CONTACT_EMAIL` | vide | Email pour le User-Agent poli Open Library |
| `WORKERS` | `3` | Telechargements paralleles par livre |
| `MIN_WIDTH` / `MIN_HEIGHT` | `250` | Taille minimale d'une couverture « pleine » |
| `MIN_SIMILARITY` | `0.50` | Pertinence minimale titre demande / trouve |
| `MAX_CANDIDATES` | `30` | Candidates testees par livre |
| `FORCE_REDOWNLOAD` | `0` | `1` equivaut a `--force` |

## Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

18 tests sans reseau : nommage des fichiers, parsing (tirets internes,
auteur vide, doublons), fonctions de pertinence (cas reels de mauvais
livres), scoring (petite, vierge, illisible) et reprise sur existant.
