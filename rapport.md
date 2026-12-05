# Rapport — Analyse des ventes au Mali

> Résultats générés automatiquement le 05/12/2026 à 09:54 UTC
> à partir d’un jeu de données **entièrement simulé** à des fins pédagogiques.

> ⚠️ **Nature des données.** L’entreprise « Sahel Distribution » est fictive.
> Les transactions, clients et montants sont générés par un programme
> reproductible (`src/generer_donnees_mali.py`, graine 20241231). Ils ne
> représentent aucune activité commerciale réelle au Mali. Les montants sont en
> francs CFA (FCFA).

## Résumé

Ce projet analyse les ventes simulées d’un distributeur malien fictif avec
Pandas et PySpark. Après nettoyage, Spark calcule les ventes par mois, produit,
région, ville et jour de la semaine. Le jeu couvre la période du
**2023-01** au **2024-12**. Le chiffre
d’affaires total retenu est de **2 216 636 300 FCFA**
pour **151 379 lignes** nettoyées.

## 1. Problématique et objectifs

La question étudiée est : **comment les ventes d’un distributeur malien
évoluent-elles dans le temps et comment se répartissent-elles selon les
produits, les régions, les villes et les jours de la semaine ?**

Les objectifs sont de préparer les transactions, de calculer des indicateurs
avec PySpark, de visualiser les principaux regroupements et d’en tirer des
recommandations prudentes, adaptées au contexte malien.

## 2. Source et description des données

Le jeu de données est simulé par `src/generer_donnees_mali.py`. Il contient
155 264 lignes brutes, réparties sur
52 265 factures environ, dans les
10 régions du Mali retenues. Les
produits sont des biens courants (riz, mil, sorgho, huile, savon, thé, tissu
bazin, téléphone, équipement solaire, etc.) avec des prix en FCFA.

Le générateur introduit volontairement :

- une **saisonnalité** (Ramadan, Tabaski, fêtes de fin d’année, saison des
  pluies) et un effet **jour de la semaine** (vendredi plus calme, samedi jour
  de marché) ;
- des **avoirs** (factures préfixées `AV`) et des **annulations** (préfixe `C`) ;
- des **quantités ou prix nuls**, des **descriptions manquantes**, des
  **régions manquantes** et des **doublons exacts**.

## 3. Méthodologie

1. **Génération** du CSV simulé avec une graine fixe (reproductibilité).
2. **Nettoyage Pandas** : contrôle des types, gestion des manquants, suppression
   des doublons, exclusion des avoirs/annulations et des lignes non positives,
   calcul de `line_total = quantité × prix unitaire`.
3. **Agrégation PySpark** en mode local : totaux, chiffre d’affaires mensuel,
   top produits, chiffre d’affaires par région, par ville et par jour.
4. **Visualisation** avec Matplotlib et Plotly.
5. **Publication** d’une application web installable (PWA) sur GitHub Pages.

## 4. Nettoyage

| Mesure | Résultat |
|---|---:|
| Lignes au départ | 155 264 |
| Cellules manquantes au départ | 28 774 |
| Doublons exacts détectés | 618 |
| Lignes après nettoyage | 151 379 |
| Taux de conservation | 97,5 % |

Les ventes analysées excluent les avoirs, les annulations et les lignes à
quantité ou prix nul/négatif. Les clients dont l’identifiant manque sont
conservés : le chiffre d’affaires reste calculable même lorsque l’identité du
client n’est pas connue.

## 5. Résultats et graphiques

### 5.1 Évolution mensuelle

![Chiffre d’affaires par mois](docs/assets/01_chiffre_affaires_mensuel.png)

Le mois au chiffre d’affaires le plus élevé est **2024-12** avec
**113 434 700 FCFA**. Le mois le plus faible est
**2023-02** avec **69 295 750 FCFA**.
Ces variations reflètent les hypothèses de saisonnalité du générateur
(Ramadan, Tabaski, fêtes, saison des pluies) : elles ne décrivent pas la réalité
du marché malien.

### 5.2 Produits

![Top produits](docs/assets/02_top_produits.png)

Le produit en tête selon le chiffre d’affaires est
**Smartphone Android** (code P1026) avec
**154 530 000 FCFA**. Ce classement mesure le
chiffre d’affaires total, pas la marge ni la popularité seule. Les lignes de
service (`LIV001` frais de livraison, `FRA001` frais de dossier) sont exclues du
top produits, mais restent comptées dans le chiffre d’affaires total.

### 5.3 Régions

![Ventes par région](docs/assets/03_ventes_par_region.png)

La région au chiffre d’affaires le plus élevé est **Bamako**
avec **649 858 950 FCFA**, soit
29,3 % du top 10 des régions. Cette observation décrit le jeu de
données simulé uniquement ; elle ne reflète pas les ventes réelles des régions du
Mali.

### 5.4 Villes

![Ventes par ville](docs/assets/05_ventes_par_ville.png)

La ville au chiffre d’affaires le plus élevé est **Bamako**
avec **649 858 950 FCFA**, soit
32,4 % du top 10 des villes. Les villes proviennent des régions du
Mali retenues par le générateur (Bamako, Sikasso, Ségou, Mopti, Kayes, Gao,
Tombouctou, Kidal, Ménaka, Koulikoro). Là encore, il s’agit du jeu simulé et non
d’une observation du marché malien.

### 5.5 Jour de la semaine

![Ventes par jour](docs/assets/04_ventes_par_jour.png)

Le chiffre d’affaires le plus élevé apparaît le **Samedi** avec
**389 652 950 FCFA**. Une analyse complémentaire
pourrait comparer le nombre de factures et le panier moyen par jour.

## 6. Indicateurs principaux

| Indicateur | Valeur |
|---|---:|
| Lignes analysées | 151 379 |
| Chiffre d’affaires total (FCFA) | 2 216 636 300 |
| Factures distinctes | 52 265 |
| Clients identifiés | 3 672 |
| Produits distincts | 35 |
| Lignes de produits | 145 161 |
| CA des produits (FCFA) | 2 205 792 300 |
| Part des produits dans le CA | 99,5 % |
| Quantités vendues | 668 364 |
| Montant moyen d’une ligne (FCFA) | 14 643 |
| Régions avec des ventes | 10 |
| Villes avec des ventes | 15 |

Les valeurs sont aussi disponibles dans `outputs/indicateurs.json`.

## 7. Recommandations

1. **Suivi mensuel :** suivre chaque mois le chiffre d’affaires et le nombre de
   factures avant de modifier les stocks ou les promotions.
2. **Approvisionnement :** vérifier la disponibilité des produits qui
   contribuent le plus au chiffre d’affaires (riz, huile, thé, sucre) et
   sécuriser les quantités avant les périodes de forte demande.
3. **Couverture géographique :** comparer les régions et les villes en tenant
   compte du nombre de clients, des frais de livraison et des retours avant
   d’ouvrir un nouveau point de vente.
4. **Organisation :** comparer ventes, commandes et capacité de préparation
   selon les jours observés afin d’ajuster le planning si le motif se répète.

## 8. Conclusion et limites

L’analyse montre comment PySpark peut regrouper plus de cent mille lignes et
produire des indicateurs utiles. Elle illustre aussi l’importance du nettoyage :
avoirs, quantités nulles, prix nuls, doublons et régions manquantes sont exclus
avant l’agrégation.

Les limites sont importantes :

- les données sont **simulées** : elles ne décrivent aucune entreprise réelle ;
- le chiffre d’affaires n’est **pas le bénéfice** (les coûts ne sont pas fournis) ;
- les hypothèses de saisonnalité sont celles du générateur, pas une vérité sur le
  marché malien ;
- une corrélation observée ne prouve pas une **cause**.

## 9. Reproductibilité et référence

Le jeu est généré par :

```bash
python src/generer_donnees_mali.py
```

La graine `20241231` garantit un fichier identique à chaque exécution. Le projet
s’inspire, pour la démarche (nettoyage, agrégations, visualisation), d’un
exercice pédagogique classique d’analyse de ventes — mais **n’utilise aucune
donnée britannique ou issue d’UCI**.
