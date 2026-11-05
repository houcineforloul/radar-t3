# Radar T3 (In'li, CDC Habitat — 75 / 92 / 78 / 94 / 93 / 95)

Relevé des appartements T3 à louer à 1 300 € maximum charges comprises à Paris, dans les Hauts-de-Seine, les Yvelines, le Val-de-Marne, la Seine-Saint-Denis et le Val-d'Oise, sur les sites des bailleurs In'li et CDC Habitat. Le résultat est une carte interactive publiée sur GitHub Pages et mise à jour automatiquement toutes les 6 heures :

**https://houcineforloul.github.io/radar-t3/** (CSV : [`annonces.csv`](https://houcineforloul.github.io/radar-t3/annonces.csv))

## Fonctionnement

1. Chaque site (`sources/`) liste les annonces des départements de `DEPARTEMENTS`.
2. `scraper.py` dédoublonne, garde les appartements de `PIECES` pièces à `BUDGET_MAX` € maximum, puis lit le détail de chaque annonce retenue (charges, stationnement, coordonnées GPS ; à défaut, centre de la commune via geo.api.gouv.fr).
3. Les annonces absentes du relevé précédent sont marquées **NEW** pendant 24 h (colonne `vu_le` = date de première détection).
4. Export dans `annonces.csv` (séparateur `;`) et `annonces.html` (carte Leaflet générée à partir de `carte_template.html`) : curseur de budget, filtres par site et « NEW », liste triée par loyer.

Les requêtes sont espacées d'une seconde, se limitent aux pages autorisées par les `robots.txt` des sites et s'arrêtent sur un refus (HTTP 403/429) ou un CAPTCHA, sans tentative de contournement.

## Utilisation en local (Windows, PowerShell)

```powershell
python -m venv .venv   # Python 3.12+ recommandé (3.11 fonctionne aussi)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scraper.py
```

Résultats : tableau dans le terminal, `annonces.csv` et `annonces.html` (à ouvrir dans le navigateur). Ces fichiers ne sont pas versionnés. Si un `annonces.csv` existe déjà, il sert de relevé précédent pour repérer les nouvelles annonces ; au tout premier passage, aucune annonce n'est marquée NEW.

## Mise à jour automatique (GitHub Actions)

Le workflow `.github/workflows/actualiser.yml` tourne toutes les 6 h (à 00:07, 06:07, 12:07 et 18:07 UTC) et peut être lancé à la main depuis l'onglet *Actions* (« Run workflow »). Il :

- récupère le CSV déjà publié sur Pages comme relevé précédent ;
- lance `scraper.py` (fuseau Europe/Paris) ;
- publie `annonces.html` (en `index.html`) et `annonces.csv` sur GitHub Pages.

Si tous les sites échouent, le script s'arrête en erreur et la page déjà en ligne est conservée. Si un seul site échoue, les annonces des autres sont publiées et l'erreur apparaît dans les logs.

## Réglages

En haut de `scraper.py` : `DEPARTEMENTS`, `PIECES`, `BUDGET_MAX`, `DUREE_NOUVEAU` (durée du marquage NEW). Le délai entre requêtes (`DELAI`) est dans `sources/commun.py`.

Pour ajouter un département, il faut aussi ajouter son URL dans le dictionnaire `PAGES` de chaque module de `sources/`.

## Structure

| Fichier | Rôle |
| --- | --- |
| `scraper.py` | Lance les sources, filtre, marque les nouveautés, exporte CSV et carte |
| `sources/commun.py` | Requêtes HTTP polies, conversion des montants, coordonnées GPS |
| `sources/inli.py` | In'li : pages de résultats HTML (24 annonces par page) |
| `sources/cdc_habitat.py` | CDC Habitat : pages de résultats SEO (16 par page) ; le moteur de recherche, interdit par `robots.txt`, n'est pas utilisé |
| `carte_template.html` | Gabarit de la carte (`__DATA__`, `__DATE__`, `__BUDGET__`, `__PIECES__` remplacés à l'export) |
| `.github/workflows/actualiser.yml` | Relevé planifié et publication sur GitHub Pages |

## Ajouter un site

Créer `sources/<site>.py` sur le modèle de `sources/inli.py`, avec :

- `NOM` : nom affiché ;
- `scrape(departements)` : liste de dictionnaires (`source`, `id`, `type`, `ville`, `code_postal`, `loyer`, `pieces`, `surface_m2`, `photo`, `url`…) ;
- `enrichir(annonce)` : complète une annonce retenue à partir de sa page de détail ;
- lever `AccesBloque` (de `sources/commun.py`) en cas de blocage, pour que les autres sites continuent.

Puis l'ajouter à `SOURCES` dans `sources/__init__.py`.
