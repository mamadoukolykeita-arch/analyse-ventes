# Analyse des ventes au Mali — Mini-projet Big Data

**Application publique :** <https://mamadoukolykeita-arch.github.io/analyse-ventes/>

> ⚠️ **Données entièrement simulées à des fins pédagogiques.** L’entreprise
> « Sahel Distribution » est fictive. Les transactions, clients et montants
> sont générés par un programme reproductible et ne représentent **aucune**
> activité commerciale réelle au Mali.

Ce projet analyse les ventes d’un distributeur malien fictif avec **Pandas**,
**PySpark** et **Matplotlib**, puis publie une **application web installable
(PWA)** accessible à tous. L’application est **dynamique** : elle permet
d’importer ses propres fichiers CSV, TSV ou Excel et de recalculer immédiatement
les indicateurs et les graphiques dans le navigateur, sans envoyer les données à
un serveur. Elle fonctionne aussi **hors ligne** après la première visite.

Tous les montants sont exprimés en **francs CFA (FCFA)**.

## En bref

| Élément | Valeur |
|---|---:|
| Entreprise simulée | Sahel Distribution (fictive) |
| Période | janvier 2023 → décembre 2024 |
| Lignes brutes simulées | 155 264 |
| Lignes analysées après nettoyage | 151 379 |
| Chiffre d’affaires retenu | 2 216 636 300 FCFA |
| Régions du Mali représentées | 10 |
| Villes représentées | 15 |
| Produits distincts | 35 |
| Factures distinctes | 52 265 |

## Problématique

**Comment les ventes d’un distributeur malien évoluent-elles dans le temps et
comment se répartissent-elles entre les produits, les régions, les villes et les
jours de la semaine ?**

Quatre questions guident l’analyse :

1. Comment le chiffre d’affaires évolue-t-il d’un mois à l’autre ?
2. Quels produits locaux génèrent le chiffre d’affaires le plus élevé ?
3. Quelles régions et quelles villes du Mali contribuent le plus ?
4. Quels jours de la semaine concentrent les ventes ?

## Les données

Le jeu est généré par `src/generer_donnees_mali.py` avec une **graine fixe**
(`20241231`) : le fichier produit est identique à chaque exécution.

- **155 264 lignes brutes**, une ligne = un article facturé.
- **10 régions** : Bamako, Koulikoro, Sikasso, Ségou, Mopti, Kayes, Gao,
  Tombouctou, Kidal, Ménaka.
- **15 villes** : Bamako, Kati, Koulikoro, Sikasso, Koutiala, Ségou, San, Mopti,
  Sévaré, Kayes, Kita, Gao, Tombouctou, Kidal, Ménaka.
- **35 produits maliens ou courants au Mali** : riz, mil, sorgho, maïs, haricot
  niébé, huile d’arachide, savon, thé vert, sucre, bazin, bogolan, boubou,
  téléphone, kit solaire, marmite, panier tressé, etc.
- **Deux lignes de service** : livraison (`LIV001`) et frais de dossier
  (`FRA001`). Elles comptent dans le chiffre d’affaires total, mais sont
  exclues du classement des produits.
- **Saisonnalité simulée** : Ramadan, Tabaski, Mawlid, fêtes de fin d’année,
  saison des pluies, vendredi plus calme et samedi jour de marché.
- **Défauts volontaires** pour la phase de nettoyage : avoirs (`AV`),
  annulations (`C`), quantités ou prix nuls, descriptions manquantes, régions
  manquantes et doublons exacts.

## Application publique (PWA)

L’application est publiée par **GitHub Pages** à l’adresse :

**<https://mamadoukolykeita-arch.github.io/analyse-ventes/>**

Elle permet de :

- consulter les indicateurs et les cinq graphiques de l’analyse simulée ;
- **importer un fichier CSV, TSV, XLS ou XLSX** et recalculer les résultats
  localement dans le navigateur ;
- filtrer les indicateurs et télécharger les tableaux en CSV ;
- **installer l’application** sur ordinateur ou mobile (menu du navigateur →
  « Installer ») ;
- l’utiliser **hors ligne** après une première visite ;
- télécharger un **exemple de fichier**, une **version HTML autonome** et un
  **pack ZIP** complet.

Aucune donnée importée n’est envoyée à un serveur : tout le calcul se fait dans
le navigateur.

Dans l’application web, les dates ISO (`2024-12-05`) et françaises
(`05/12/2024`) sont reconnues, les montants peuvent contenir des espaces, des
points ou des virgules et le suffixe `FCFA`. La région et la ville sont
optionnelles : les graphiques s’adaptent aux colonnes présentes. Si le prix
unitaire manque, il est déduit du montant de ligne ; inversement, la quantité
peut être déduite du montant et du prix. Le préfixe `C`/`AV` n’est pas utilisé
pour écarter une facture importée, afin de ne pas supprimer une référence réelle
qui commencerait par ces lettres ; les quantités et prix négatifs restent exclus.

## Structure du projet

```text
Projet_analyse_ventes/
├── data/
│   ├── ventes_mali_simulees.csv        # jeu brut simulé (généré)
│   ├── ventes_mali_simulees_meta.json  # métadonnées du générateur
│   └── exemple_ventes.csv              # extrait pour essai rapide
├── docs/                               # site publié par GitHub Pages
│   ├── index.html                      # application PWA
│   ├── manifest.webmanifest
│   ├── sw.js                           # service worker hors ligne
│   ├── data/dashboard.json
│   └── assets/                         # graphiques, CSV, PPTX, bibliothèques
├── outputs/                            # résultats du dernier lancement
│   ├── ventes_nettoyees.csv
│   ├── bilan_nettoyage.json
│   ├── indicateurs.json
│   ├── ventes_mensuelles.csv
│   ├── top_produits.csv
│   ├── ventes_par_region.csv
│   ├── ventes_par_ville.csv
│   ├── ventes_par_jour.csv
│   ├── 01_chiffre_affaires_mensuel.png
│   ├── 02_top_produits.png
│   ├── 03_ventes_par_region.png
│   ├── 04_ventes_par_jour.png
│   ├── 05_ventes_par_ville.png
│   └── presentation_analyse_ventes.pptx
├── src/
│   ├── analyse_ventes.py               # pipeline principal
│   ├── generer_donnees_mali.py         # générateur du jeu simulé
│   ├── dashboard_template.html         # interface PWA
│   ├── generer_presentation.py         # présentation PPTX
│   ├── generer_icones.py               # icônes PWA
│   ├── manifest.webmanifest
│   ├── sw.js
│   └── vendor/                         # Plotly, PapaParse, SheetJS
├── tests/                              # tests de nettoyage et d’agrégation
├── rapport.md                          # rapport de résultats
├── cahier_des_charges.md
├── guide_oral.md
├── notebook_vscode.ipynb
├── Makefile
└── requirements.txt
```

## Lancer le projet

### Prérequis

- Python 3.11 ou plus récent (testé avec Python 3.13) ;
- Java 17 ou 21 pour PySpark ;
- macOS, Linux ou Windows.

Sous macOS avec Homebrew :

```bash
brew install openjdk@17
```

### Installation et exécution

```bash
cd ~/Desktop/Projet_analyse_ventes

make install   # crée .venv et installe requirements.txt
make run       # génère les données, nettoie, agrège, crée le site et le PPTX
make test      # lance les tests pytest
make serve     # sert docs/ sur http://localhost:8765
```

Équivalent sans `make` :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"

python src/analyse_ventes.py
```

### Options utiles

```bash
# Analyser un fichier fourni par l’utilisateur
python src/analyse_ventes.py --fichier mon_export.csv
python src/analyse_ventes.py --fichier mon_export.xlsx

# Essai rapide avec l’extrait data/exemple_ventes.csv
python src/analyse_ventes.py --demo

# Régénérer le jeu simulé complet
python src/analyse_ventes.py --force-donnees

# Ne pas régénérer la présentation PPTX
python src/analyse_ventes.py --sans-presentation
```

Les fichiers acceptés doivent contenir au minimum : facture, code produit,
date, quantité, prix unitaire et région. Les en-têtes français et anglais sont
reconnus (`facture`/`invoice`, `prix_unitaire`/`unit_price`, etc.). Une
description manquante devient « Description inconnue ».

## Règles de nettoyage

Le pipeline applique des règles explicites et mesurées :

- suppression des lignes sans facture, produit, date, quantité, prix, ville ou
  région ;
- remplacement des descriptions manquantes par « Description inconnue » ;
- suppression des **doublons exacts** ;
- exclusion des **avoirs** (factures préfixées `AV`) et des **annulations**
  (préfixe `C`) ;
- exclusion des lignes à **quantité ≤ 0** ou **prix ≤ 0** ;
- calcul de `line_total = quantité × prix unitaire` ;
- conservation des clients inconnus : le chiffre d’affaires reste calculable.

Bilan du dernier lancement :

| Mesure | Résultat |
|---|---:|
| Lignes au départ | 155 264 |
| Cellules manquantes au départ | 28 774 |
| Doublons exacts détectés | 618 |
| Lignes supprimées pour valeurs manquantes | 232 |
| Doublons exacts supprimés | 617 |
| Avoirs / annulations exclus | 2 275 |
| Quantités ou prix non positifs exclus | 761 |
| Lignes après nettoyage | 151 379 |
| Taux de conservation | 97,5 % |

## Méthodologie

1. **Génération** d’un CSV simulé reproductible (graine fixe).
2. **Nettoyage Pandas** : types, dates, manquants, doublons, avoirs,
   annulations, lignes non positives, montant de ligne.
3. **Agrégation PySpark** en mode local : totaux, chiffre d’affaires mensuel,
   top produits, régions, villes et jours de la semaine.
4. **Visualisation** : cinq graphiques Matplotlib et graphiques interactifs
   Plotly dans l’application.
5. **Publication** : application PWA statique sur GitHub Pages, installable et
   utilisable hors ligne.

Le classement des produits exclut les codes de service `LIV001` et `FRA001`.
Le chiffre d’affaires total, lui, les inclut.

## Résultats principaux

| Indicateur | Valeur |
|---|---:|
| Chiffre d’affaires total | 2 216 636 300 FCFA |
| Factures distinctes | 52 265 |
| Clients identifiés | 3 672 |
| Quantités vendues | 668 364 |
| Montant moyen d’une ligne | 14 643 FCFA |
| Régions avec des ventes | 10 |
| Villes avec des ventes | 15 |
| Mois le plus élevé | décembre 2024 — 113 434 700 FCFA |
| Mois le plus faible | février 2023 — 69 295 750 FCFA |
| Premier produit | Smartphone Android (P1026) — 154 530 000 FCFA |
| Première région | Bamako — 649 858 950 FCFA |
| Première ville | Bamako — 649 858 950 FCFA |
| Meilleur jour | samedi — 389 652 950 FCFA |

Ces montants décrivent **uniquement le jeu simulé**. Les variations mensuelles
suivent les hypothèses de saisonnalité du générateur ; elles ne constituent pas
une observation du marché malien.

## Publication sur GitHub Pages

Le dossier `docs/` est la source du site. Après une modification :

```bash
git add -A
git commit -m "Mise à jour de l’analyse des ventes au Mali"
git push origin main
```

Dans GitHub : **Settings → Pages → Source : Deploy from a branch → main /docs**.
Le site est ensuite disponible à l’adresse publique indiquée en haut de ce
fichier. Le lien reste actif tant que le dépôt et GitHub Pages existent.

## Limites

- Les données sont **entièrement simulées** : elles ne décrivent aucune
  entreprise réelle au Mali.
- Le chiffre d’affaires n’est **pas le bénéfice** : les coûts ne sont pas
  fournis.
- La saisonnalité suit les hypothèses du générateur, pas une étude de marché.
- Une corrélation observée ne prouve pas une **cause**.
- Le classement des produits mesure le chiffre d’affaires, pas la marge ni la
  satisfaction client.

## Reproductibilité et licence

```bash
python src/generer_donnees_mali.py
```

La graine `20241231` garantit un fichier identique à chaque exécution. Le projet
est publié sous licence **MIT** (voir `LICENSE`). La démarche pédagogique
s’inspire d’un exercice classique d’analyse de ventes, mais **aucune donnée
britannique ou issue d’UCI n’est utilisée** dans ce projet.
