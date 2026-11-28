"""
Étape 1 : préparer un échantillon léger de Lending Club et le charger dans SQLite.

Utilisation :
    python 01_preparer_donnees.py accepted_2007_to_2018Q4.csv

Le fichier source (Kaggle > "Lending Club" > accepted_2007_to_2018Q4.csv[.gz])
peut être donné compressé (.gz) : pandas le lit directement.
"""
import sqlite3
import sys

import pandas as pd

# ------------------------- Paramètres à adapter -------------------------
FICHIER_SOURCE = sys.argv[1] if len(sys.argv) > 1 else "accepted_2007_to_2018Q4.csv"
BASE_SQLITE = "lending_club.db"
ANNEES = range(2013, 2016)      # prêts émis de 2013 à 2015 (recul suffisant pour observer les défauts)
TAILLE_MAX = 200_000            # nombre maximal de lignes conservées
GRAINE = 42                     # pour que l'échantillon soit reproductible

COLONNES = [
    "id", "loan_amnt", "term", "int_rate", "installment", "grade", "sub_grade",
    "emp_length", "home_ownership", "annual_inc", "verification_status",
    "issue_d", "loan_status", "purpose", "addr_state", "dti", "delinq_2yrs",
    "revol_util", "total_pymnt", "total_rec_prncp", "total_rec_int", "recoveries",
]

# On ne garde que les prêts dont l'issue est connue
STATUTS_FINAUX = {"Fully Paid": 0, "Charged Off": 1, "Default": 1}


def en_nombre(serie: pd.Series) -> pd.Series:
    """Convertit '13.5%' ou ' 36 months' en nombre (sans planter si déjà numérique)."""
    texte = serie.astype(str).str.extract(r"([-+]?\d*\.?\d+)")[0]
    return pd.to_numeric(texte, errors="coerce")


def anciennete_emploi(serie: pd.Series) -> pd.Series:
    """'10+ years' -> 10 ; '< 1 year' -> 0 ; '3 years' -> 3 ; inconnu -> NaN."""
    s = serie.astype(str)
    resultat = en_nombre(s)
    resultat[s.str.startswith("<")] = 0
    return resultat


def main() -> None:
    # 1) Lecture par blocs pour ne pas saturer la mémoire
    morceaux = []
    for bloc in pd.read_csv(FICHIER_SOURCE, usecols=COLONNES, chunksize=100_000,
                            low_memory=False):
        bloc["issue_d"] = pd.to_datetime(bloc["issue_d"], format="%b-%Y", errors="coerce")
        bloc = bloc[bloc["issue_d"].dt.year.isin(ANNEES)]
        bloc = bloc[bloc["loan_status"].isin(STATUTS_FINAUX)]
        morceaux.append(bloc)

    df = pd.concat(morceaux, ignore_index=True)
    print(f"Prêts retenus avant échantillonnage : {len(df):,}")

    # 2) Échantillonnage reproductible
    if len(df) > TAILLE_MAX:
        df = df.sample(TAILLE_MAX, random_state=GRAINE).reset_index(drop=True)

    # 3) Nettoyage et variables dérivées
    df["term_mois"] = en_nombre(df["term"])
    df["int_rate"] = en_nombre(df["int_rate"])
    df["revol_util"] = en_nombre(df["revol_util"])
    df["emp_length_ans"] = anciennete_emploi(df["emp_length"])
    df["defaut"] = df["loan_status"].map(STATUTS_FINAUX)
    df["annee_emission"] = df["issue_d"].dt.year
    df["mois_emission"] = df["issue_d"].dt.to_period("M").astype(str)
    df["issue_d"] = df["issue_d"].dt.strftime("%Y-%m-%d")
    df["gain_net"] = df["total_pymnt"] - df["loan_amnt"]  # approximation du résultat par prêt
    df = df.drop(columns=["term", "emp_length"])

    # 4) Contrôles rapides (à documenter dans ton README : avant/après nettoyage)
    print("\nValeurs manquantes (top 5) :")
    print(df.isna().sum().sort_values(ascending=False).head(5))
    print(f"\nTaux de défaut global : {df['defaut'].mean():.1%}")

    # 5) Chargement dans SQLite + index pour accélérer les requêtes
    with sqlite3.connect(BASE_SQLITE) as con:
        df.to_sql("loans", con, if_exists="replace", index=False)
        for colonne in ("grade", "purpose", "annee_emission", "addr_state"):
            con.execute(f"CREATE INDEX IF NOT EXISTS idx_{colonne} ON loans({colonne})")

    print(f"\nBase créée : {BASE_SQLITE} (table 'loans', {len(df):,} lignes)")


if __name__ == "__main__":
    main()
