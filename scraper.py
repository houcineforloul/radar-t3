"""Annonces de location (In'li, CDC Habitat…) : T3 <= BUDGET_MAX € CC à Paris, dans le 92, le 78, le 94, le 93 et le 95.

Chaque site est un module de sources/ ; ce fichier les lance, filtre, dédoublonne et exporte.
"""

import os
import time
from datetime import datetime, timedelta

import pandas as pd

from sources import SOURCES
from sources.commun import AccesBloque

DEPARTEMENTS = ["75", "92", "78"]
PIECES = 3
BUDGET_MAX = 1300
CSV = "annonces.csv"
CARTE = "annonces.html"
DUREE_NOUVEAU = timedelta(hours=24)  # une annonce reste marquée « NEW » 24 h après sa première détection
COLONNES = ["source", "id", "ville", "code_postal", "loyer", "charges_comprises", "loyer_hc",
            "charges", "stationnement", "pieces", "surface_m2", "latitude", "longitude", "position", "photo", "url",
            "vu_le", "nouveau"]


def dates_precedentes():
    """(source, id) -> date de première détection, lues dans le CSV du relevé précédent ;
    None s'il n'y a pas de relevé précédent (premier passage : aucune annonce marquée « NEW »)."""
    if not os.path.exists(CSV):
        return None
    try:
        df = pd.read_csv(CSV, sep=";", encoding="utf-8-sig", dtype=str)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        return None
    if "source" not in df or "id" not in df:
        return None
    vu_le = df["vu_le"] if "vu_le" in df else pd.Series("", index=df.index)
    return {
        (str(s), str(i)): (v.strip() if isinstance(v, str) else "")
        for s, i, v in zip(df["source"], df["id"], vu_le)
    }


def marquer_nouveautes(resultats, precedentes):
    """Date de première détection et indicateur « nouveau » (vue depuis moins de DUREE_NOUVEAU)."""
    maintenant = datetime.now()
    for a in resultats:
        if precedentes is None:
            a["vu_le"] = ""  # date inconnue : on ne sait pas si l'annonce est récente
            a["nouveau"] = False
        elif (a["source"], str(a["id"])) not in precedentes:
            a["vu_le"] = maintenant.isoformat(timespec="minutes")
            a["nouveau"] = True
        else:
            a["vu_le"] = precedentes[(a["source"], str(a["id"]))]
            a["nouveau"] = False
            if a["vu_le"]:
                age = maintenant - datetime.fromisoformat(a["vu_le"])
                a["nouveau"] = age >= timedelta(0) and age < DUREE_NOUVEAU


def ecrire_carte(df):
    """Remplit carte_template.html avec les annonces et écrit la page à ouvrir dans un navigateur."""
    gabarit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carte_template.html")
    with open(gabarit, encoding="utf-8") as f:
        page = f.read()
    donnees = df.to_json(orient="records", force_ascii=False).replace("</", "<\\/")
    page = (page.replace("__DATA__", donnees)
                .replace("__DATE__", time.strftime("%d/%m/%Y à %H:%M"))
                .replace("__BUDGET__", str(BUDGET_MAX))
                .replace("__PIECES__", str(PIECES)))
    with open(CARTE, "w", encoding="utf-8") as f:
        f.write(page)


def exporter(resultats):
    df = pd.DataFrame(resultats).reindex(columns=COLONNES)
    if len(df):
        df = df.sort_values("loyer")
    df.to_csv(CSV, index=False, encoding="utf-8-sig", sep=";")
    ecrire_carte(df)
    return df


def main():
    precedentes = dates_precedentes()
    toutes, erreurs = {}, []
    for source in SOURCES:
        try:
            for a in source.scrape(DEPARTEMENTS):
                toutes.setdefault((a["source"], a["id"] or a["url"]), a)  # dédoublonnage par site
        except AccesBloque as e:
            erreurs.append(f"{source.NOM} : {e}")
            print(f"ERREUR {source.NOM} : {e}")

    if not toutes:
        print("Aucune annonce récupérée : tous les sites ont échoué (voir les erreurs ci-dessus).")
        raise SystemExit(1)

    print(f"{len(toutes)} annonces uniques récupérées.")
    resultats = [
        a for a in toutes.values()
        if a["type"] == "appartement" and a["pieces"] == PIECES
        and (a["code_postal"] or "")[:2] in DEPARTEMENTS
        and a["loyer"] is not None and a["loyer"] <= BUDGET_MAX
    ]
    if not resultats:
        exporter([])
        print(f"Aucun appartement T{PIECES} à {BUDGET_MAX} € maximum dans les départements "
              f"{', '.join(DEPARTEMENTS)} pour le moment.")
        return

    print(f"Lecture du détail de {len(resultats)} annonce(s)...")
    modules = {s.NOM: s for s in SOURCES}
    for a in resultats:
        modules[a["source"]].enrichir(a)

    marquer_nouveautes(resultats, precedentes)
    df = exporter(resultats)
    with pd.option_context("display.max_columns", None, "display.width", 250, "display.max_colwidth", 60):
        print(df.drop(columns=["photo"]).to_string(index=False))
    print(f"\n{len(df)} annonce(s) exportée(s) dans {CSV} et {CARTE} (ouvrez-le dans votre navigateur), "
          f"dont {int(df['nouveau'].sum())} nouvelle(s)")
    if erreurs:
        print("Attention, sites en échec : " + " ; ".join(erreurs))


if __name__ == "__main__":
    main()
