# Rapport — Analyse des ventes en ligne

> Résultats générés automatiquement le 04/12/2026 à 20:56 UTC
> à partir du jeu de données public UCI Online Retail.

## Résumé

Ce projet analyse les transactions d’une boutique en ligne britannique avec Pandas
et PySpark. Après exploration et nettoyage, Spark calcule les ventes par mois,
produit, pays et jour de la semaine. Le jeu couvre la période du
**2010-12** au **2011-12**. Le chiffre
d’affaires total retenu est de **10 642 110,80 GBP**
pour **524 878 lignes** nettoyées.

> Le dernier mois (décembre 2011) est partiel : les transactions s’arrêtent au
> 9 décembre 2011.

## 1. Problématique et objectifs

La question étudiée est : **comment les ventes évoluent-elles dans le temps et
comment se répartissent-elles selon les produits, les pays et les jours de la
semaine ?**

Les objectifs sont de préparer les transactions, de calculer des indicateurs avec
PySpark, de visualiser les principaux regroupements et d’en tirer des
recommandations prudentes.

## 2. Source et description des données

Source : [Online Retail du dépôt UCI](https://archive.ics.uci.edu/dataset/352/online+retail),
541 909 lignes d’une boutique en ligne britannique. Une ligne correspond à un
article facturé. La période documentée va du 1er décembre 2010 au 9 décembre 2011.
Les prix sont en livres sterling (GBP). La licence indiquée par UCI est CC BY 4.0.

## 3. Méthodologie

Le script télécharge les données, puis Pandas inspecte les colonnes, compte les
valeurs manquantes et les doublons, convertit les types et applique les règles de
nettoyage. Il calcule le montant de chaque ligne par `quantité × prix unitaire`.
Le CSV nettoyé est ensuite lu dans un DataFrame Spark. PySpark calcule les
agrégats, qui sont exportés pour être dessinés avec Matplotlib et présentés dans
le tableau de bord public.

## 4. Nettoyage

| Mesure | Résultat |
|---|---:|
| Lignes au départ | 541 909 |
| Cellules manquantes au départ | 136 534 |
| Doublons exacts détectés | 5 268 |
| Lignes après nettoyage | 524 878 |

Les ventes analysées excluent les annulations et les lignes à quantité ou prix
nul/négatif. Les clients dont l’identifiant manque sont conservés : le chiffre
d’affaires reste calculable même lorsque l’identité du client n’est pas connue.

## 5. Résultats et graphiques

### 5.1 Évolution mensuelle

![Chiffre d’affaires par mois](docs/assets/01_chiffre_affaires_mensuel.png)

Le mois au chiffre d’affaires le plus élevé est **2011-11** avec
**1 503 866,78 GBP**. Le mois le plus faible est
**2011-02** avec **522 545,56 GBP**.
Le jeu ne donne pas directement la cause de ces variations ; il faut les
rapprocher d’événements commerciaux ou de données plus récentes.

### 5.2 Produits

![Top produits](docs/assets/02_top_produits.png)

Le produit en tête selon le chiffre d’affaires est
**REGENCY CAKESTAND 3 TIER** (code 22423) avec
**174 156,54 GBP**. Ce classement mesure le
chiffre d’affaires total, pas la marge ni la popularité seule. Il ne retient que
les références produit (5 chiffres, éventuellement suivis de lettres) : le port,
les frais et les bons cadeaux sont donc exclus du top, mais restent comptés dans
le chiffre d’affaires total facturé.

### 5.3 Pays

![Ventes par pays](docs/assets/03_ventes_par_pays.png)

Le pays au chiffre d’affaires le plus élevé est **United Kingdom** avec
**9 001 744,09 GBP**. Cette observation décrit
les ventes de la boutique étudiée uniquement.

### 5.4 Jour de la semaine

![Ventes par jour](docs/assets/04_ventes_par_jour.png)

Le chiffre d’affaires le plus élevé apparaît le **Jeudi** avec
**2 199 292,57 GBP**. Une analyse complémentaire
pourrait comparer le nombre de factures et le panier moyen par jour.

## 6. Indicateurs principaux

| Indicateur | Valeur |
|---|---:|
| Lignes analysées | 524 878 |
| Chiffre d’affaires total (GBP) | 10 642 110,80 |
| Factures distinctes | 19 960 |
| Clients identifiés | 4 338 |
| Produits distincts | 3 900 |
| Lignes de produits | 522 504 |
| CA des produits (GBP) | 10 246 820,87 |
| Part des produits dans le CA | 96,29 % |
| Quantités vendues | 5 572 420 |
| Montant moyen d’une ligne (GBP) | 20,28 |
| Pays avec des ventes | 38 |

Les valeurs sont aussi disponibles dans `outputs/indicateurs.json`.

## 7. Recommandations

1. **Suivi des périodes :** suivre chaque mois l’évolution du chiffre d’affaires
   et comparer plusieurs périodes avant de modifier les stocks ou les promotions.
2. **Gestion des produits :** vérifier la disponibilité des produits qui
   contribuent le plus au chiffre d’affaires, puis examiner leur marge avant de
   prioriser les achats.
3. **Planification :** comparer ventes, commandes et capacité de préparation
   selon les jours observés afin d’ajuster le planning si le motif se répète.
4. **Analyse des marchés :** étudier les pays en tenant compte des frais de
   livraison, des retours et du nombre de clients avant d’investir.

## 8. Conclusion et limites

L’analyse montre que le chiffre d’affaires se concentre sur certains mois,
produits et marchés. Elle illustre comment PySpark peut regrouper plusieurs
centaines de milliers de lignes. Cependant, le jeu porte sur une seule boutique
et une période historique limitée. Le chiffre d’affaires n’est pas un bénéfice,
et les annulations ne sont pas incluses dans les indicateurs de ventes positives.
Les recommandations doivent être confirmées par des données plus récentes et des
informations de coûts.

## 9. Référence

Chen, D. (2015). *Online Retail* [jeu de données]. UCI Machine Learning
Repository. [https://doi.org/10.24432/C5BW33](https://doi.org/10.24432/C5BW33).
Licence CC BY 4.0 indiquée par UCI.
