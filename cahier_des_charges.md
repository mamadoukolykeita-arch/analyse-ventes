# Cahier des charges — Analyse Big Data des ventes en ligne

## 1. Contexte

Dans une boutique, les données de ventes s’accumulent sous forme de lignes de facture. Leur analyse permet de suivre l’activité, de repérer les périodes importantes et de mieux comprendre les produits et marchés. Ce mini-projet met en pratique Python, Pandas, Apache Spark/PySpark et Matplotlib dans Visual Studio Code (VS Code).

## 2. Problématique

**Comment les ventes d’une boutique en ligne évoluent-elles dans le temps et comment se répartissent-elles entre produits, pays et jours de la semaine ?**

## 3. Objectifs

- Charger et explorer un jeu de données de transactions.
- Identifier les données manquantes, les doublons et les lignes qui ne correspondent pas à une vente positive.
- Préparer une table propre et calculer le montant de chaque ligne de vente.
- Utiliser PySpark pour filtrer, transformer, regrouper et agréger les données.
- Produire des indicateurs et au moins quatre graphiques lisibles.
- Interpréter les résultats avec prudence et proposer des recommandations concrètes.

## 4. Questions d’analyse

1. Comment le chiffre d’affaires évolue-t-il d’un mois à l’autre ?
2. Quels produits génèrent le chiffre d’affaires le plus élevé ?
3. Quels pays contribuent le plus au chiffre d’affaires enregistré ?
4. Quels jours de la semaine enregistrent le chiffre d’affaires le plus élevé ?

## 5. Données et source

**Source :** [UCI Machine Learning Repository, Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail). Le jeu contient 541 909 lignes de transactions d’une boutique en ligne britannique, entre le 1er décembre 2010 et le 9 décembre 2011. Les variables décrivent notamment les factures, produits, quantités, dates, prix, clients et pays. Le prix unitaire est indiqué en livres sterling.

Le programme accepte aussi un fichier de ventes personnel au format CSV ou XLSX pour tester l’analyse, à condition qu’il contienne les champs nécessaires (facture, produit, quantité, date, prix et pays). Le jeu UCI reste la source principale des résultats présentés dans ce rapport.

**Référence :** Chen, D. (2015). *Online Retail* [jeu de données]. UCI Machine Learning Repository. DOI : [10.24432/C5BW33](https://doi.org/10.24432/C5BW33). Licence indiquée par UCI : CC BY 4.0.

## 6. Méthodologie et outils

| Étape | Méthode | Outil |
|---|---|---|
| Collecte | Téléchargement de l’archive officielle et lecture du classeur | Python, requests, Pandas |
| Exploration | Dimensions, types, valeurs manquantes, doublons | Pandas |
| Nettoyage | Conversion des types, retrait des lignes invalides et doublons exacts, calcul du montant de ligne | Pandas |
| Traitement | Chargement du CSV propre, filtres, groupes et agrégations | PySpark en mode local |
| Visualisation | Quatre graphiques issus des tableaux agrégés | Matplotlib |
| Exécution | Environnement de développement local | Visual Studio Code (VS Code) |

## 7. Indicateurs attendus

- Nombre de lignes analysées après nettoyage.
- Chiffre d’affaires total calculé comme quantité × prix unitaire.
- Nombre de factures et de clients identifiés.
- Quantité totale vendue et montant moyen d’une ligne.
- Chiffre d’affaires mensuel, par produit, par pays et par jour de semaine.

## 8. Règles de qualité et de nettoyage

- Mesurer les valeurs manquantes et doublons avant le nettoyage.
- Retirer les lignes sans valeurs pour les champs indispensables au calcul des ventes.
- Conserver les clients inconnus et remplacer une description manquante par une valeur explicite.
- Enlever les doublons parfaitement identiques.
- Écarter les annulations (numéro de facture commençant par C), quantités ≤ 0 et prix ≤ 0 de l’analyse des ventes positives.
- Créer `line_total = quantity × unit_price`.

Les choix de nettoyage modifient le périmètre des résultats et doivent être expliqués à l’oral.

## 9. Livrables

- Code source Python exécutable dans VS Code.
- Cahier des charges et rapport de résultats.
- Fichier CSV nettoyé, bilan de nettoyage et indicateurs calculés.
- Quatre graphiques minimum.
- Présentation orale construite à partir des résultats effectivement obtenus.

## 10. Limites et précautions

Le jeu porte sur une seule boutique et une période de 13 mois en 2010–2011. Le chiffre d’affaires n’est pas le bénéfice car les coûts ne sont pas disponibles. L’analyse exclut les annulations et retours dans sa première version. Une association observée entre période et ventes n’explique pas à elle seule la cause de cette évolution. Les résultats ne doivent donc pas être généralisés à tous les commerces.

## 11. Critères de réussite

- Le script termine sans erreur dans l’environnement configuré.
- Le bilan de nettoyage et les indicateurs sont générés.
- Les regroupements Spark produisent les quatre tableaux et graphiques attendus.
- Les conclusions du rapport citent les chiffres du lancement réel et respectent les limites des données.
- L’apprenant peut expliquer la source, les règles de préparation, le rôle de Spark, chaque graphique et au moins trois recommandations.
