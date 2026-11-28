-- Étape 4 : la finalité du prêt influence-t-elle le défaut "à grade égal" ?
-- Utilisation : sqlite3 lending_club.db < 04_finalite_a_grade_egal.sql

.headers on
.mode column

-- REQUÊTE A : taux de défaut (%) par grade, pour les finalités qui t'intéressent.
-- Lecture : compare les colonnes sur une même ligne (= à grade égal).
-- AVG(CASE ... END) ignore les lignes qui ne correspondent pas (NULL).
SELECT grade,
       ROUND(100.0 * AVG(CASE WHEN purpose = 'small_business'     THEN defaut END), 1) AS small_business,
       ROUND(100.0 * AVG(CASE WHEN purpose = 'moving'             THEN defaut END), 1) AS moving,
       ROUND(100.0 * AVG(CASE WHEN purpose = 'debt_consolidation' THEN defaut END), 1) AS debt_consol,
       ROUND(100.0 * AVG(CASE WHEN purpose = 'credit_card'        THEN defaut END), 1) AS credit_card,
       ROUND(100.0 * AVG(CASE WHEN purpose = 'car'                THEN defaut END), 1) AS car,
       ROUND(100.0 * AVG(defaut), 1)                                                    AS tous_prets,
       SUM(CASE WHEN purpose = 'small_business' THEN 1 ELSE 0 END)                      AS n_small_business
FROM loans
GROUP BY grade
ORDER BY grade;

-- REQUÊTE B : taux observé vs taux "attendu" compte tenu du mélange de grades.
-- taux attendu = ce que donnerait la finalité si ses emprunteurs avaient,
--                grade par grade, le même défaut que l'ensemble du portefeuille.
-- ecart_points > 0 : la finalité est plus risquée que ne l'explique son profil de grades.
-- ecart_points ~ 0 : l'écart vu précédemment vient surtout du grade.
WITH taux_grade AS (
  SELECT grade, AVG(defaut) AS taux
  FROM loans
  GROUP BY grade
)
SELECT l.purpose,
       COUNT(*)                                          AS nb_prets,
       ROUND(100.0 * AVG(l.defaut), 1)                   AS observe_pct,
       ROUND(100.0 * AVG(g.taux), 1)                     AS attendu_pct,
       ROUND(100.0 * (AVG(l.defaut) - AVG(g.taux)), 1)   AS ecart_points
FROM loans l
JOIN taux_grade g ON l.grade = g.grade
GROUP BY l.purpose
HAVING COUNT(*) >= 1000
ORDER BY ecart_points DESC;
