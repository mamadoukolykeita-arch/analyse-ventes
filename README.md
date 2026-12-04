# Mini-projet Big Data — Analyse des ventes en ligne

**Tableau de bord public :** <https://mamadoukolykeita-arch.github.io/analyse-ventes/>

Ce projet analyse les transactions d’une boutique en ligne britannique avec
**Pandas**, **PySpark** et **Matplotlib**, puis publie un **tableau de bord
interactif** accessible à tous. Les données proviennent du jeu public
[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)
(Chen, 2015, licence CC BY 4.0).

## Problématique

**Comment les ventes de cette boutique évoluent-elles dans le temps et comment se
répartissent-elles entre produits, pays et jours de la semaine ?**

## Résultats du dernier lancement

| Indicateur | Valeur |
|---|---:|
| Lignes analysées après nettoyage | 524 878 |
| Chiffre d’affaires total | 10 642 110,80 GBP |
| Factures distinctes | 19 960 |
| Clients identifiés | 4 338 |
| Produits distincts | 3 900 |
| Quantités vendues | 5 572 420 |
| Montant moyen d’une ligne | 20,28 GBP |
| Pays avec des ventes | 38 |
| Période couverte | décembre 2010 → décembre 2011 |

Ces chiffres sont recalculés à chaque exécution et écrits dans
`outputs/indicateurs.json`. Le rapport complet est dans [`rapport.md`](rapport.md).

## Ce que le programme génère

- `data/Online Retail.xlsx` et `data/online_retail.zip` : données originales UCI.
- `outputs/ventes_nettoyees.csv` : table propre utilisée par Spark (non publiée).
- `outputs/bilan_nettoyage.json` : manquants, doublons et volumes avant/après.
- `outputs/indicateurs.json` : indicateurs généraux calculés par Spark.
- `outputs/ventes_mensuelles.csv`, `top_produits.csv`, `ventes_par_pays.csv`,
  `ventes_par_jour.csv` : tableaux agrégés.
- Quatre graphiques PNG dans `outputs/`.
- `outputs/presentation_analyse_ventes.pptx` : présentation orale de 12 slides.
- `docs/` : tableau de bord statique autonome prêt pour GitHub Pages.

## Démarrage rapide

### Prérequis

- **Python 3.11 à 3.13** (testé avec Python 3.13).
- **Java 17 ou 21** pour PySpark 4. Vérifier avec `java -version`.

Sur macOS, si Java 17 n’est pas installé :

```bash
brew install openjdk@17
export JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"
```

### Installation et exécution

```bash
cd Projet_analyse_ventes
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python src/analyse_ventes.py
```

Au premier lancement, Internet est nécessaire pour télécharger l’archive UCI
(environ 23 Mo). L’exécution complète prend quelques minutes : lecture du fichier
Excel, nettoyage Pandas, agrégations Spark, graphiques et rapport.

### Raccourcis (Makefile)

```bash
make install   # crée .venv et installe les dépendances
make run       # lance le pipeline complet
make test      # lance pytest
make serve     # prévisualise docs/ sur http://localhost:8765
make presentation  # régénère uniquement le PPTX
```

Le Makefile détecte Java 17 via Homebrew, ou utilise `JAVA_HOME` s’il est déjà
défini.

### Lancer les tests

```bash
source .venv/bin/activate
pytest -q
```

Les tests couvrent les règles de nettoyage, le calcul des montants, les
agrégations PySpark (mois, produits, pays, jours) et la génération du tableau de
bord. Java 17/21 doit être disponible pour les tests Spark.

### Voir le tableau de bord en local

```bash
python -m http.server 8765 --directory docs
```

Puis ouvrir <http://localhost:8765/>. Le site fonctionne aussi en ouvrant
directement `docs/index.html` : les données sont embarquées et Plotly est copié
en local.

## Présentation orale

`make presentation` génère `outputs/presentation_analyse_ventes.pptx` (12 slides)
à partir des résultats réels : problématique, données, méthode, nettoyage,
indicateurs, quatre graphiques, recommandations et limites. Le fichier est aussi
copié dans `docs/assets/` et téléchargeable depuis le tableau de bord public.

## Structure du projet

```text
Projet_analyse_ventes/
├── src/
│   ├── analyse_ventes.py        # pipeline complet (collecte → dashboard)
│   ├── generer_presentation.py  # présentation PPTX de 12 slides
│   └── dashboard_template.html  # modèle du tableau de bord
├── tests/
│   ├── test_nettoyage.py        # règles Pandas
│   └── test_agregations.py      # Spark + génération du dashboard
├── data/                        # données brutes (ignorées par Git)
├── outputs/                     # résultats du lancement (ignorés par Git)
├── docs/                        # site publié par GitHub Pages
├── cahier_des_charges.md/.pdf
├── rapport.md                   # rempli automatiquement avec les vrais chiffres
├── guide_oral.md
├── notebook_vscode.ipynb
├── requirements.txt
├── Makefile
├── LICENSE
└── pytest.ini
```

## Comment lire le code

1. `telecharger_donnees()` récupère l’archive UCI et extrait le classeur Excel.
2. `nettoyer_ventes()` applique les règles de qualité et calcule
   `line_total = quantity × unit_price`.
3. `agreger_ventes()` utilise Spark pour produire les indicateurs et les
   regroupements mensuels, produits, pays et jours.
4. `creer_graphiques()` génère les quatre PNG du rapport.
5. `remplir_rapport()` écrit `rapport.md` avec les chiffres réellement calculés.
6. `generer_dashboard()` construit `docs/` (HTML + Plotly + JSON + images).
7. `main()` orchestre l’ensemble.

## Règles de préparation

- Les lignes sans numéro de facture, code produit, date, quantité, prix ou pays
  sont retirées.
- Les descriptions absentes sont remplacées par « Description inconnue ».
- Les doublons de ligne strictement identiques sont retirés.
- Les factures commençant par `C` (annulations), les quantités ≤ 0 et les prix
  ≤ 0 sont exclus de l’analyse des ventes positives.
- Les identifiants clients manquants sont conservés : ils n’empêchent pas de
  calculer le chiffre d’affaires.
- Le classement des produits ne retient que les références produit
  (`5 chiffres`, éventuellement suivis de lettres). Le port, les frais et les
  bons cadeaux restent dans le chiffre d’affaires total mais sont exclus du top
  produits.

## Publier le tableau de bord (GitHub Pages)

Le dossier `docs/` est déjà prêt. Pour le republier après une nouvelle analyse :

```bash
git add docs rapport.md
git commit -m "Mise à jour des résultats"
git push
```

Sur GitHub : **Settings → Pages → Source : Deploy from a branch → main / docs**.
Le lien public reste stable et n’expire pas tant que le dépôt existe.

## Limites

Le jeu décrit une seule entreprise et une période historique courte
(2010-2011). Le chiffre d’affaires calculé n’est pas le bénéfice : les coûts ne
sont pas fournis. Une valeur élevée peut venir du nombre d’articles, du prix, ou
des deux. Les résultats ne permettent pas de conclure sur l’ensemble du commerce
en ligne. Les annulations et retours ne sont pas étudiés dans cette version.

## Référence

Chen, D. (2015). *Online Retail* [jeu de données]. UCI Machine Learning
Repository. DOI : [10.24432/C5BW33](https://doi.org/10.24432/C5BW33).
Licence CC BY 4.0 indiquée par UCI.

Le code de ce projet est distribué sous licence MIT (voir [`LICENSE`](LICENSE)).
