# Mini-projet Big Data — Analyse des ventes en ligne

Ce dossier contient le code, le cahier des charges et un modèle de rapport. Le programme peut télécharger les données UCI ou lire un CSV/XLSX personnel, les examiner et les nettoyer avec Pandas, puis réaliser les agrégations avec PySpark et produire quatre graphiques.

## Sujet

**Problématique :** comment les ventes de cette boutique en ligne évoluent-elles selon le temps, le produit, le pays et le jour de la semaine ?

Le jeu UCI Online Retail décrit 541 909 lignes de transactions d’une boutique britannique, du 1er décembre 2010 au 9 décembre 2011. Une ligne représente un article inscrit sur une facture. Les montants sont en livres sterling (GBP). Source et citation : [UCI Machine Learning Repository — Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), Chen (2015), DOI 10.24432/C5BW33. La licence indiquée par UCI est CC BY 4.0.

## Ce que le programme génère

- `data/Online Retail.xlsx` et `data/online_retail.zip` : données originales téléchargées depuis UCI.
- `outputs/ventes_nettoyees.csv` : table nettoyée utilisée par Spark.
- `outputs/bilan_nettoyage.json` : nombre de lignes, valeurs manquantes et doublons avant/après nettoyage.
- `outputs/indicateurs.json` : indicateurs généraux calculés par Spark.
- `outputs/ventes_mensuelles.csv`, `top_produits.csv`, `ventes_par_pays.csv`, `ventes_par_jour.csv` : tableaux d’agrégats.
- Quatre fichiers PNG : chiffre d’affaires mensuel, produits, pays et jour de la semaine.
- `data/test_ventes.csv` : petit exemple fictif pour essayer l’import d’un fichier personnel.

## Lancer dans VS Code

### 1. Préparer l’environnement

Ouvre le dossier `projet_analyse_ventes` dans VS Code. Il faut Python 3.10 ou 3.11 et Java 17. Vérifie que Java est accessible dans le terminal de VS Code avec `java -version`.

Dans le terminal intégré, crée l’environnement Python :

```bash
python -m venv .venv
```

Active-le :

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Installe les bibliothèques :

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Dans VS Code, choisis l’interpréteur situé dans `.venv`, puis lance `src/analyse_ventes.py` avec le bouton Run ou cette commande :

```bash
python src/analyse_ventes.py
```

Sans option, le programme télécharge et analyse le fichier UCI. Pour analyser ton propre fichier, place un CSV ou un classeur XLSX dans le dossier `data/`, puis passe son chemin avec `--input` :

```bash
python src/analyse_ventes.py --input data/test_ventes.csv
```

Tu peux aussi passer un chemin complet, par exemple `--input "/chemin/vers/mes_ventes.xlsx"`. Les colonnes obligatoires sont le numéro de facture, le code produit, la quantité, la date, le prix unitaire et le pays. Le programme reconnaît notamment `InvoiceNo`/`invoice_no`/`numero_de_facture`, `StockCode`/`code_produit`, `Quantity`/`quantite`, `InvoiceDate`/`date_facture`, `UnitPrice`/`prix_unitaire`, `Country`/`pays`. La description du produit et l’identifiant client sont facultatifs. Pour les CSV, utilise des nombres avec un point décimal, comme `5.00`.

Le fichier `data/test_ventes.csv` contient uniquement des valeurs fictives. Avec les règles de nettoyage du programme, il doit rester 5 lignes de vente et le chiffre d’affaires correspondant doit être de 37 GBP. C’est un contrôle rapide de l’import ; utilise ton propre fichier ou le jeu UCI pour ton analyse finale.

Dans les deux modes, le fichier nettoyé, les indicateurs et les graphiques sont créés dans `outputs/`. Au premier lancement sans `--input`, Internet est nécessaire pour récupérer le fichier UCI. Si macOS affiche une erreur Java, installe un JDK 17 puis redémarre VS Code.

## Utiliser le notebook dans VS Code

Le fichier `notebook_vscode.ipynb` est facultatif : il permet de suivre les étapes dans un notebook Jupyter ouvert directement dans VS Code. Installe l’extension Jupyter dans VS Code, ouvre le notebook, sélectionne l’interpréteur `.venv`, puis exécute les cellules dans l’ordre. Le script `src/analyse_ventes.py` reste le lancement principal.

## Comment lire le code

1. `telecharger_donnees()` récupère l’archive et en extrait le classeur.
2. `preparer_donnees()` utilise Pandas pour observer les manquants et doublons, convertir les types, retirer les lignes impropres à une analyse des ventes et calculer `line_total = quantity × unit_price`.
3. `analyser_avec_spark()` ouvre une session Spark locale, lit le CSV nettoyé et calcule les indicateurs et regroupements distribués.
4. `creer_graphiques()` transforme les petits tableaux agrégés en graphiques Matplotlib.
5. `main()` orchestre ces étapes dans l’ordre.

## Règles de préparation

- Les lignes sans numéro de facture, code produit, date, quantité, prix ou pays sont retirées.
- Les descriptions absentes sont remplacées par « Description inconnue ».
- Les doublons de ligne strictement identiques sont retirés.
- Les factures dont le numéro commence par `C`, les quantités négatives ou nulles et les prix nuls ou négatifs sont exclus des ventes positives.
- Les identifiants clients manquants sont gardés : ils n’empêchent pas de calculer les ventes.

Ces règles sont des choix d’analyse à expliquer. Les annulations et retours ne sont pas étudiés dans cette première version.

## Pour présenter le projet

Ne récite pas les résultats sans les comprendre. Après exécution, ouvre `outputs/indicateurs.json` et les quatre images. Pour chaque graphique, explique : la question posée, les axes, ce qui ressort, et une limite. Utilise `rapport.md` pour écrire les conclusions à partir des chiffres effectivement produits sur ton ordinateur.

## Limites

Le jeu décrit une seule entreprise et une période historique courte. Le chiffre d’affaires calculé n’est pas le bénéfice : les coûts ne sont pas fournis. Une valeur élevée peut venir du nombre d’articles, du prix, ou des deux. Les résultats ne permettent pas de conclure sur l’ensemble du commerce en ligne.
