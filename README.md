# Analyse du risque et du rendement d'un portefeuille de prêts (Lending Club, 2013-2015)

Analyse de bout en bout (SQL + Python) de 200 000 prêts émis entre 2013 et 2015 sur la plateforme Lending Club : quels segments rapportent le plus, lesquels sont les plus risqués, et quelles décisions en tirer ?

---

## Problématique

> Comment orienter un portefeuille de prêts pour **limiter les pertes sur défauts** tout en **maintenant un bon rendement** ?

## Résultats clés

- **Les grades B et C offrent le meilleur rendement net** (8,7 % et 8,6 %), devant le grade A (7,5 %), alors que le grade A est le moins risqué (5,3 % de défaut).
- **Le taux de défaut augmente de façon continue avec le grade** : de 5,3 % (A) à 47,4 % (G). Les grades E à G restent rentables (4,1 % à 1,7 %), mais pour un risque très élevé.
- **Une première lecture trompeuse corrigée** : les prêts « petite entreprise » (26,4 % de défaut) et « déménagement » (23,7 %) paraissent risqués, mais à grade égal ils ne le sont pas plus que prévu (écarts de −2,6 et −3,2 points par rapport au taux attendu).
- **Le revenu de l'emprunteur** est associé au défaut : 22,2 % sous 30 000 $ contre 14,3 % au-dessus de 100 000 $, avec une baisse nette à partir de 60 000 $.

## Données

- **Source** : jeu de données « Lending Club » (fichier `accepted_2007_to_2018Q4`), disponible sur Kaggle. Les conditions d'utilisation sont à consulter sur la page du jeu de données.
- **Périmètre retenu** : prêts émis de 2013 à 2015, dont l'issue est connue (remboursés ou en défaut), soit un **échantillon aléatoire de 200 000 prêts** (graine fixée pour la reproductibilité).
- **Variables utilisées** : 22 colonnes parmi les ~150 d'origine (montant, taux, grade, durée, revenu, finalité, statut du prêt, dates, etc.).
- Les données brutes ne sont pas incluses dans ce dépôt (fichier trop volumineux).

## Méthode

1. **Préparation (Python / pandas)** : lecture par blocs, filtrage sur les années et les statuts finaux, échantillonnage, nettoyage (taux, durée, ancienneté d'emploi), création des variables `defaut` (0/1) et `gain_net` (total remboursé moins montant prêté).
2. **Stockage et analyse (SQL / SQLite)** : agrégations par grade, finalité et tranche de revenu, fonctions de fenêtre (cumul, classement), jointures.
3. **Contrôle du grade** : comparaison du taux de défaut observé par finalité au taux attendu compte tenu de son mélange de grades.
4. **Visualisation (matplotlib)** : cinq graphiques, enregistrés dans `figures/`.

## Résultats détaillés

### Défaut et rendement par grade
![Taux de défaut par grade](figures/01_defaut_par_grade.png)
![Rendement net par grade](figures/02_rendement_par_grade.png)

Le défaut croît régulièrement du grade A au grade G. Le rendement, lui, est maximal pour les grades B et C, puis décroît : le risque supplémentaire des grades inférieurs n'est pas compensé par des intérêts plus élevés.

### Finalité du prêt : observé contre attendu
![Défaut par finalité, observé et attendu](figures/03_defaut_par_finalite.png)

Pour chaque finalité, le **taux attendu** est celui qu'on obtiendrait si ses emprunteurs avaient, grade par grade, le défaut moyen du portefeuille. Les écarts observés sont faibles pour les finalités les plus fréquentes (consolidation de dettes : +0,6 point, carte de crédit : +0,5) et négatifs pour petite entreprise (−2,6) et déménagement (−3,2). Le taux élevé de ces deux finalités s'explique donc surtout par des grades plus faibles.

### Revenu de l'emprunteur
![Défaut par tranche de revenu](figures/05_defaut_par_revenu.png)

### Émissions mensuelles
![Montants émis par mois](figures/04_emissions_mensuelles.png)

Les émissions présentent des pics récurrents (par exemple octobre 2014 et octobre 2015), **présents dès les données brutes** et non créés par l'échantillonnage. Leur cause n'est pas établie.

## Recommandations

1. **Concentrer l'effort sur les grades B et C** : meilleur rendement net (8,7 % et 8,6 %) pour un défaut modéré (12,1 % et 20,7 %).
   *Limite : le rendement n'est pas annualisé ; le classement n'a pas encore été vérifié séparément pour les durées de 36 et 60 mois.*
2. **Revoir la tarification ou l'exposition aux grades E, F et G** : 37,5 % à 47,4 % de défaut pour un rendement de 4,1 % à 1,7 %. Relever les taux sur ces segments ou plafonner leur part dans le portefeuille.
   *Limite : le rendement ne tient pas compte du coût du capital ni de la durée de recouvrement.*
3. **Ne pas durcir les critères sur la seule finalité du prêt** : à grade égal, petite entreprise et déménagement ne sont pas plus risqués que prévu. Le grade capte l'essentiel de l'information.
   *Limite : effectifs modestes (environ 1 800 et 1 150 prêts), écarts proches de la marge d'incertitude ; le grade étant fixé par la plateforme, il peut déjà intégrer la finalité.*
4. **Utiliser le revenu comme critère complémentaire, pas isolé** : le défaut baisse nettement à partir de 60 000 $.
   *Limite : association observée, pas lien de cause à effet ; le revenu est probablement déjà pris en compte dans le grade.*

## Limites de l'analyse

- Seuls les prêts à l'issue connue sont retenus : les prêts encore en cours en sont exclus, ce qui peut biaiser les taux de la fin de période (2015).
- `gain_net` est une approximation (non annualisée, sans coût du capital).
- L'analyse est descriptive : elle met en évidence des associations, pas des relations de cause à effet.
- Pour les segments à faibles effectifs, les taux sont peu précis.

## Reproduire l'analyse

Prérequis : Python 3, `pandas`, `matplotlib` et SQLite.

```bash
# 1. Télécharger le fichier source (Kaggle) dans le dossier du projet
# 2. Préparer les données et créer la base SQLite
python3 01_preparer_donnees.py accepted_2007_to_2018Q4.csv

# 3. Lancer les requêtes d'analyse
sqlite3 lending_club.db < 02_requetes_analyse.sql
sqlite3 lending_club.db < 04_finalite_a_grade_egal.sql

# 4. Générer les graphiques
python3 03_graphiques.py
```

## Structure du dépôt

```
├── 01_preparer_donnees.py        # nettoyage, échantillonnage, création de la base SQLite
├── 02_requetes_analyse.sql       # requêtes d'analyse (grade, finalité, revenu, fenêtres)
├── 03_graphiques.py              # génération des graphiques
├── 04_finalite_a_grade_egal.sql  # contrôle : finalité à grade égal
├── figures/                      # graphiques produits
└── README.md
```

## Auteure

**Mandaniaina** — [À COMPLÉTER : lien LinkedIn] — [À COMPLÉTER : adresse e-mail professionnelle]
