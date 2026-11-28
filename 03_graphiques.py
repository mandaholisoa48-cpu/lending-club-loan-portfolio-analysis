"""
Étape 3 : produire les graphiques du projet (enregistrés en PNG dans le dossier figures/).

Utilisation :
    python3 03_graphiques.py

Prérequis : avoir exécuté 01_preparer_donnees.py (fichier lending_club.db présent).
Installation de matplotlib si besoin : sudo apt install python3-matplotlib
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : on enregistre directement des images
import matplotlib.pyplot as plt
import pandas as pd

BASE_SQLITE = "lending_club.db"
DOSSIER = Path("figures")
DOSSIER.mkdir(exist_ok=True)

COULEUR = "#1f4e79"
COULEUR_ALERTE = "#c0392b"

plt.rcParams.update({
    "figure.dpi": 100,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.axisbelow": True,
    "font.size": 11,
})


def lire(requete: str) -> pd.DataFrame:
    with sqlite3.connect(BASE_SQLITE) as con:
        return pd.read_sql_query(requete, con)


def enregistrer(fig, nom: str) -> None:
    chemin = DOSSIER / nom
    fig.savefig(chemin, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Enregistré : {chemin}")


def graphique_defaut_par_grade() -> None:
    df = lire("""
        SELECT grade,
               ROUND(100.0 * AVG(defaut), 1) AS taux_defaut_pct,
               COUNT(*) AS nb_prets
        FROM loans GROUP BY grade ORDER BY grade
    """)
    fig, ax = plt.subplots(figsize=(8, 5))
    barres = ax.bar(df["grade"], df["taux_defaut_pct"], color=COULEUR)
    ax.bar_label(barres, fmt="%.1f %%", padding=3)
    ax.set_title("Le taux de défaut augmente avec le grade de risque")
    ax.set_xlabel("Grade du prêt (A = moins risqué)")
    ax.set_ylabel("Taux de défaut (%)")
    ax.set_ylim(0, df["taux_defaut_pct"].max() * 1.15)
    enregistrer(fig, "01_defaut_par_grade.png")


def graphique_rendement_par_grade() -> None:
    df = lire("""
        SELECT grade,
               ROUND(100.0 * SUM(gain_net) / SUM(loan_amnt), 2) AS rendement_pct
        FROM loans GROUP BY grade ORDER BY grade
    """)
    couleurs = [COULEUR if v >= 0 else COULEUR_ALERTE for v in df["rendement_pct"]]
    fig, ax = plt.subplots(figsize=(8, 5))
    barres = ax.bar(df["grade"], df["rendement_pct"], color=couleurs)
    ax.bar_label(barres, fmt="%.1f %%", padding=3)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Les grades B et C offrent le meilleur rendement net")
    ax.set_xlabel("Grade du prêt")
    ax.set_ylabel("Gain net / montant prêté (%, non annualisé)")
    enregistrer(fig, "02_rendement_par_grade.png")


def graphique_defaut_par_finalite() -> None:
    """Taux de défaut observé vs taux attendu compte tenu du mélange de grades."""
    df = lire("""
        WITH taux_grade AS (
          SELECT grade, AVG(defaut) AS taux FROM loans GROUP BY grade
        )
        SELECT l.purpose,
               COUNT(*)                        AS nb_prets,
               ROUND(100.0 * AVG(l.defaut), 1) AS observe_pct,
               ROUND(100.0 * AVG(g.taux), 1)   AS attendu_pct
        FROM loans l
        JOIN taux_grade g ON l.grade = g.grade
        GROUP BY l.purpose
        HAVING COUNT(*) >= 1000
        ORDER BY observe_pct - attendu_pct
    """)
    positions = list(range(len(df)))
    fig, ax = plt.subplots(figsize=(10, 7))
    b_obs = ax.barh([p + 0.2 for p in positions], df["observe_pct"],
                    height=0.4, color=COULEUR, label="Observé")
    b_att = ax.barh([p - 0.2 for p in positions], df["attendu_pct"],
                    height=0.4, color="#a6a6a6", label="Attendu (selon les grades)")
    ax.bar_label(b_obs, fmt="%.1f %%", padding=3, fontsize=9)
    ax.bar_label(b_att, fmt="%.1f %%", padding=3, fontsize=9)
    etiquettes = [f"{p} (n = {n:,})".replace(",", " ")
                  for p, n in zip(df["purpose"], df["nb_prets"])]
    ax.set_yticks(positions)
    ax.set_yticklabels(etiquettes)
    ax.set_xlim(0, max(df["observe_pct"].max(), df["attendu_pct"].max()) * 1.15)
    ax.set_title("À grade égal, petite entreprise et déménagement\n"
                 "ne sont pas plus risqués que prévu")
    ax.set_xlabel("Taux de défaut (%)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
    enregistrer(fig, "03_defaut_par_finalite.png")


def graphique_emissions_mensuelles() -> None:
    df = lire("""
        SELECT mois_emission, SUM(loan_amnt) / 1e6 AS montant_millions
        FROM loans GROUP BY mois_emission ORDER BY mois_emission
    """)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["mois_emission"], df["montant_millions"], color=COULEUR, linewidth=2)
    pas = max(1, len(df) // 12)  # une étiquette sur "pas" pour rester lisible
    ax.set_xticks(range(0, len(df), pas))
    ax.set_xticklabels(df["mois_emission"].iloc[::pas], rotation=45, ha="right")
    ax.set_title("Montants émis par mois (prêts terminés, échantillon)\n"
                 "Croissance irrégulière, avec des pics récurrents présents dès les données brutes")
    ax.set_ylabel("Montant émis (millions $)")
    enregistrer(fig, "04_emissions_mensuelles.png")


def graphique_defaut_par_revenu() -> None:
    df = lire("""
        SELECT CASE
                 WHEN annual_inc < 30000  THEN '< 30 k'
                 WHEN annual_inc < 60000  THEN '30-60 k'
                 WHEN annual_inc < 100000 THEN '60-100 k'
                 ELSE                          '> 100 k'
               END AS tranche,
               ROUND(100.0 * AVG(defaut), 1) AS taux_defaut_pct
        FROM loans GROUP BY tranche
    """)
    ordre = ["< 30 k", "30-60 k", "60-100 k", "> 100 k"]
    df = df.set_index("tranche").reindex(ordre).reset_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    barres = ax.bar(df["tranche"], df["taux_defaut_pct"], color=COULEUR)
    ax.bar_label(barres, fmt="%.1f %%", padding=3)
    ax.set_title("Le défaut baisse nettement à partir de 60 000 $ de revenu annuel")
    ax.set_xlabel("Tranche de revenu annuel ($)")
    ax.set_ylabel("Taux de défaut (%)")
    ax.set_ylim(0, df["taux_defaut_pct"].max() * 1.15)
    enregistrer(fig, "05_defaut_par_revenu.png")


if __name__ == "__main__":
    graphique_defaut_par_grade()
    graphique_rendement_par_grade()
    graphique_defaut_par_finalite()
    graphique_emissions_mensuelles()
    graphique_defaut_par_revenu()
    print("\nTerminé : ouvre le dossier figures/ pour voir les images.")
