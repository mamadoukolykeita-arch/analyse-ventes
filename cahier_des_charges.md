# Cahier des charges — Analyse Big Data des ventes au Mali

## 1. Contexte

Dans une entreprise de distribution malienne, les ventes s’accumulent sous forme
de lignes de facture. Leur analyse permet de suivre l’activité, de repérer les
périodes importantes et de mieux comprendre les produits et les marchés
locaux. Ce mini-projet met en pratique Python, Pandas, Apache Spark/PySpark et
Matplotlib dans Visual Studio Code (VS Code), puis publie une application web
installable (PWA).

> **Nature des données.** Le jeu utilisé est **entièrement simulé** à des fins
> pédagogiques. L’entreprise « Sahel Distribution » est fictive. Les montants
> sont en **francs CFA (FCFA)** et ne représentent aucune activité réelle au
> Mali.

## 2. Problématique

**Comment les ventes d’un distributeur malien évoluent-elles dans le temps et
comment se répartissent-elles entre les produits, les régions, les villes et les
jours de la semaine ?**

## 3. Objectifs

- Charger et explorer un jeu de données de transactions maliennes simulées.
- Identifier les données manquantes, les doublons et les lignes qui ne
  correspondent pas à une vente positive.
- Préparer une table propre et calculer le montant de chaque ligne de vente en
  FCFA.
- Utiliser PySpark pour filtrer, transformer, regrouper et agréger les données.
- Produire des indicateurs et **cinq graphiques** lisibles : mois, produits,
  régions, villes et jours.
- Interpréter les résultats avec prudence et proposer des recommandations
  adaptées au contexte malien.
- Publier une application PWA installable, dynamique et utilisable hors ligne.

## 4. Questions d’analyse

1. Comment le chiffre d’affaires évolue-t-il d’un mois à l’autre ?
2. Quels produits locaux génèrent le chiffre d’affaires le plus élevé ?
3. Quelles régions du Mali contribuent le plus au chiffre d’affaires ?
4. Quelles villes du Mali concentrent le plus de ventes ?
5. Quels jours de la semaine enregistrent le chiffre d’affaires le plus élevé ?

## 5. Données et source

**Source :** jeu de données **simulé** produit par
`src/generer_donnees_mali.py`. Il contient **155 264 lignes brutes** de
transactions d’un distributeur malien fictif, du 1er janvier 2023 au
31 décembre 2024.

Les variables décrivent :

- la facture et sa date ;
- le code et la description du produit ;
- la quantité et le prix unitaire en **FCFA** ;
- l’identifiant client (parfois manquant) ;
- la ville, la région et le pays (`Mali`).

Le générateur couvre **10 régions** et **15 villes** du Mali, avec **35
produits** courants (riz, mil, sorgho, huile d’arachide, savon, thé, bazin,
bogolan, téléphone, kit solaire, etc.) et **deux lignes de service** (livraison
et frais de dossier).

Il introduit volontairement une saisonnalité (Ramadan, Tabaski, Mawlid, fêtes de
fin d’année, saison des pluies), un effet jour de la semaine, ainsi que des
défauts réalistes : avoirs, annulations, quantités ou prix nuls, descriptions et
régions manquantes, doublons exacts.

**Reproductibilité :** graine fixe `20241231`. Le fichier produit est identique
à chaque exécution.

## 6. Méthodologie et outils

| Étape | Méthode | Outil |
|---|---|---|
| Génération | Création d’un CSV simulé reproductible | Python, NumPy, Pandas |
| Exploration | Dimensions, types, valeurs manquantes, doublons | Pandas |
| Nettoyage | Conversion des types, retrait des lignes invalides et doublons, calcul du montant de ligne | Pandas |
| Traitement | Chargement du CSV propre, filtres, groupes et agrégations | PySpark en mode local |
| Visualisation | Cinq graphiques issus des tableaux agrégés | Matplotlib |
| Publication | Application PWA dynamique, installable et hors ligne | HTML, Plotly, GitHub Pages |

## 7. Indicateurs attendus

- Nombre de lignes analysées après nettoyage.
- Chiffre d’affaires total en FCFA, calculé comme quantité × prix unitaire.
- Nombre de factures et de clients identifiés.
- Quantité totale vendue et montant moyen d’une ligne.
- Chiffre d’affaires mensuel, par produit, par région, par ville et par jour de
  semaine.
- Nombre de régions et de villes avec des ventes.

## 8. Règles de qualité et de nettoyage

- Mesurer les valeurs manquantes et les doublons avant le nettoyage.
- Retirer les lignes sans valeurs pour les champs indispensables au calcul des
  ventes : facture, produit, date, quantité, prix, ville et région.
- Conserver les clients inconnus et remplacer une description manquante par
  « Description inconnue ».
- Enlever les doublons parfaitement identiques.
- Écarter les avoirs (`AV`), les annulations (`C`), les quantités ≤ 0 et les
  prix ≤ 0 de l’analyse des ventes positives.
- Créer `line_total = quantity × unit_price`.
- Exclure les codes de service `LIV001` et `FRA001` du classement des produits,
  tout en les conservant dans le chiffre d’affaires total.

Les choix de nettoyage modifient le périmètre des résultats et doivent être
expliqués à l’oral.

## 9. Livrables

- Code source Python exécutable dans VS Code.
- Cahier des charges et rapport de résultats.
- Fichier CSV nettoyé, bilan de nettoyage et indicateurs calculés.
- **Cinq graphiques** : chiffre d’affaires mensuel, produits, régions, villes et
  jours.
- Présentation orale PPTX construite à partir des résultats effectivement
  obtenus.
- Application PWA publique, installable, dynamique et utilisable hors ligne.
- Version HTML autonome et pack ZIP téléchargeables.

## 10. Limites et précautions

Le jeu est **entièrement simulé** : il ne décrit aucune entreprise réelle au
Mali. Le chiffre d’affaires n’est pas le bénéfice, car les coûts ne sont pas
disponibles. La saisonnalité suit les hypothèses du générateur et non une étude
de marché malienne. Une association observée entre période et ventes n’explique
pas à elle seule la cause de cette évolution. Les résultats ne doivent donc pas
être généralisés à tous les commerces du Mali.

## 11. Critères de réussite

- Le script termine sans erreur dans l’environnement configuré.
- Le bilan de nettoyage et les indicateurs sont générés.
- Les regroupements Spark produisent les cinq tableaux et graphiques attendus.
- Les conclusions du rapport citent les chiffres du lancement réel et
  respectent les limites des données.
- L’application publique s’installe, analyse un fichier importé et fonctionne
  hors ligne.
- L’apprenant peut expliquer la source simulée, les règles de préparation, le
  rôle de Spark, chaque graphique et au moins trois recommandations.
