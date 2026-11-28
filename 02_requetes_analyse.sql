-- Étape 2 : premières requêtes d'analyse (SQLite)
-- Utilisation : sqlite3 lending_club.db < 02_requetes_analyse.sql
-- (ou copie-colle chaque requête dans DB Browser for SQLite / DBeaver)

.headers on
.mode column

-- 1) Vue d'ensemble du portefeuille
SELECT COUNT(*)                          AS nb_prets,
       ROUND(SUM(loan_amnt) / 1e6, 1)    AS montant_total_millions,
       ROUND(AVG(int_rate), 2)           AS taux_moyen_pct,
       ROUND(100.0 * AVG(defaut), 1)     AS taux_defaut_pct
FROM loans;

-- 2) Taux de défaut et rentabilité par grade de risque
SELECT grade,
       COUNT(*)                                            AS nb_prets,
       ROUND(AVG(int_rate), 2)                             AS taux_moyen_pct,
       ROUND(100.0 * AVG(defaut), 1)                       AS taux_defaut_pct,
       ROUND(100.0 * SUM(gain_net) / SUM(loan_amnt), 2)    AS rendement_net_pct
FROM loans
GROUP BY grade
ORDER BY grade;

-- 3) Défaut par finalité du prêt (on écarte les petits segments)
SELECT purpose,
       COUNT(*)                       AS nb_prets,
       ROUND(100.0 * AVG(defaut), 1)  AS taux_defaut_pct
FROM loans
GROUP BY purpose
HAVING COUNT(*) >= 1000
ORDER BY taux_defaut_pct DESC;

-- 4) Défaut par tranche de revenu annuel (CASE WHEN)
SELECT CASE
         WHEN annual_inc < 30000  THEN '1. < 30 k'
         WHEN annual_inc < 60000  THEN '2. 30-60 k'
         WHEN annual_inc < 100000 THEN '3. 60-100 k'
         ELSE                          '4. > 100 k'
       END                            AS tranche_revenu,
       COUNT(*)                       AS nb_prets,
       ROUND(100.0 * AVG(defaut), 1)  AS taux_defaut_pct
FROM loans
GROUP BY tranche_revenu
ORDER BY tranche_revenu;

-- 5) Évolution mensuelle des émissions avec cumul (fonction de fenêtre)
WITH mensuel AS (
  SELECT mois_emission, SUM(loan_amnt) AS montant
  FROM loans
  GROUP BY mois_emission
)
SELECT mois_emission,
       montant,
       SUM(montant) OVER (ORDER BY mois_emission) AS montant_cumule
FROM mensuel
ORDER BY mois_emission;

-- 6) Classement des finalités par taux de défaut au sein de chaque année (RANK)
WITH base AS (
  SELECT annee_emission, purpose,
         COUNT(*)                       AS nb_prets,
         ROUND(100.0 * AVG(defaut), 1)  AS taux_defaut_pct
  FROM loans
  GROUP BY annee_emission, purpose
  HAVING COUNT(*) >= 500
)
SELECT annee_emission, purpose, nb_prets, taux_defaut_pct,
       RANK() OVER (PARTITION BY annee_emission ORDER BY taux_defaut_pct DESC) AS rang
FROM base
ORDER BY annee_emission, rang;

-- 7) Segments les plus rentables : grade x durée (term_mois)
SELECT grade, term_mois,
       COUNT(*)                                            AS nb_prets,
       ROUND(100.0 * AVG(defaut), 1)                       AS taux_defaut_pct,
       ROUND(100.0 * SUM(gain_net) / SUM(loan_amnt), 2)    AS rendement_net_pct
FROM loans
GROUP BY grade, term_mois
HAVING COUNT(*) >= 500
ORDER BY rendement_net_pct DESC;
