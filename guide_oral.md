# Guide pour comprendre et présenter le projet

## Le projet en une minute

« J’analyse les ventes d’un distributeur malien fictif à partir d’un jeu de
données **entièrement simulé**. J’utilise Pandas pour générer, lire et préparer
les transactions, puis PySpark pour calculer les regroupements. Je présente les
résultats avec **cinq graphiques** : chiffre d’affaires par mois, produits,
régions, villes et jours de la semaine. Tous les montants sont en **FCFA**.
L’analyse est aussi publiée sous forme d’application web installable qui peut
importer un fichier CSV ou Excel et fonctionner hors ligne. Le but est de
décrire ce jeu simulé, sans prétendre expliquer toutes les causes ni parler de
tous les commerces du Mali. »

## Le chemin des données

```text
Générateur Python (graine fixe)
        ↓ CSV simulé : 155 264 lignes, 10 régions, 15 villes, FCFA
Pandas : exploration, nettoyage, montant de ligne
        ↓ CSV propre : 151 379 lignes
PySpark : filtres, groupBy, agrégations
        ↓ Indicateurs + tableaux mensuel, produits, régions, villes, jours
Matplotlib + Plotly
        ↓ Cinq graphiques + application PWA publiée sur GitHub Pages
```

## Notions à savoir expliquer

### Pourquoi des données simulées ?

Le projet est pédagogique. Il n’y avait pas d’accès à un export réel
d’entreprise malienne. Plutôt que de renommer des données britanniques, le choix
est de générer un jeu **malien, en FCFA, avec des produits et des villes du
Mali**, et d’indiquer clairement qu’il est fictif. C’est la seule option
honnête : les résultats illustrent la méthode, pas le marché réel.

### Qu’est-ce qu’une ligne du jeu de données ?

Une ligne décrit un article inscrit sur une facture : facture, date, code
produit, description, quantité, prix unitaire en FCFA, client, ville, région et
pays. Une facture peut avoir plusieurs lignes, une par produit ou service.

### Qu’est-ce que le chiffre d’affaires utilisé ici ?

Pour chaque ligne, le programme multiplie la quantité par le prix unitaire, puis
additionne ces montants. Les prix sont en **FCFA**. Ce calcul ne tient pas
compte des coûts : ce n’est donc **pas un bénéfice**.

### Pourquoi utiliser Pandas puis PySpark ?

Pandas permet de générer, lire et préparer le fichier, de gérer les dates, les
manquants et les doublons. PySpark sert ensuite à faire les regroupements et
agrégations demandés avec Spark. Le jeu comprend environ 151 000 lignes après
nettoyage : c’est assez grand pour pratiquer Spark, même si ce n’est pas un
volume de production.

### Qu’est-ce qu’un DataFrame Spark ?

C’est une table de données distribuée que Spark peut traiter avec des opérations
comme `filter`, `groupBy` et `agg`. Dans ce projet, Spark fonctionne en mode
local (`local[*]`), en utilisant les cœurs disponibles sur l’ordinateur.

### Pourquoi nettoyer les données ?

Les données brutes contiennent volontairement des lignes répétées, des champs
absents, des avoirs, des annulations et des lignes avec une quantité ou un prix
non positif. Le nettoyage rend les règles de calcul explicites. Il faut toujours
dire quelles lignes ont été retirées et pourquoi :

- 155 264 lignes au départ ;
- 232 lignes sans valeur indispensable ;
- 617 doublons exacts ;
- 2 275 avoirs ou annulations ;
- 761 lignes à quantité ou prix non positif ;
- **151 379 lignes conservées**, soit 97,5 %.

### Pourquoi garder les lignes sans identifiant client ?

On peut encore calculer les ventes, le produit, la ville, la région et la date
sans connaître le client. Ces lignes sont donc conservées pour les analyses de
ventes ; elles ne comptent pas comme clients identifiés.

### Que montrent les cinq graphiques ?

- **Mois :** évolution du chiffre d’affaires au fil de la période 2023-2024.
- **Produits :** les dix produits au chiffre d’affaires le plus élevé, hors
  livraison et frais de dossier.
- **Régions :** les dix régions du Mali au chiffre d’affaires le plus élevé.
- **Villes :** les dix villes du Mali au chiffre d’affaires le plus élevé.
- **Jour :** le chiffre d’affaires regroupé par jour de la semaine.

Pour chaque résultat, je décris ce que le graphique montre et je rappelle que
cette observation ne prouve pas sa cause.

### Quels sont les résultats principaux ?

- Chiffre d’affaires total : **2 216 636 300 FCFA**.
- Mois le plus fort : **décembre 2024**, 113 434 700 FCFA.
- Mois le plus faible : **février 2023**, 69 295 750 FCFA.
- Premier produit : **Smartphone Android** (P1026), 154 530 000 FCFA.
- Première région et première ville : **Bamako**, 649 858 950 FCFA.
- Meilleur jour : **samedi**, 389 652 950 FCFA.

### Comment fonctionne l’application publique ?

L’application est un site statique publié sur GitHub Pages. Elle est
**installable** (PWA) et **hors ligne** après la première visite. Elle peut
importer un fichier CSV, TSV, XLS ou XLSX : le calcul se fait dans le navigateur,
sans envoi à un serveur. Elle propose aussi le téléchargement des tableaux en
CSV, d’un exemple de fichier, d’une version HTML autonome et d’un pack ZIP.

## Questions possibles du formateur

**Pourquoi ce sujet ?**  
Les transactions sont concrètes et permettent de pratiquer toutes les étapes :
génération, exploration, nettoyage, transformations Spark, agrégations,
visualisation et publication.

**Quelle est la source ?**  
Un jeu **simulé** créé pour le projet par `src/generer_donnees_mali.py`, avec
une graine fixe. Il ne provient pas d’une entreprise réelle. Le projet
s’inspire d’une démarche pédagogique classique, mais n’utilise pas de données
britanniques.

**Comment calculez-vous le montant d’une ligne ?**  
Quantité multipliée par prix unitaire, en FCFA. La somme de ces montants donne
le chiffre d’affaires retenu par l’analyse.

**Pourquoi les factures qui commencent par AV ou C sont-elles retirées ?**  
`AV` correspond aux avoirs et `C` aux annulations. Le périmètre de cette version
est l’analyse des ventes positives, donc ces lignes sont exclues.

**Pourquoi exclure la livraison du top produits ?**  
Les codes `LIV001` et `FRA001` sont des services, pas des produits. Ils restent
dans le chiffre d’affaires total, mais fausseraient le classement des produits.

**Quelle est une limite du projet ?**  
Les données sont entièrement simulées. Elles ne donnent ni les coûts ni les
raisons réelles des variations. Les résultats ne représentent pas tout le
commerce au Mali.

**Quelles améliorations proposeriez-vous ?**  
Travailler avec un export réel anonymisé, ajouter les coûts pour estimer la
marge, analyser séparément les retours, et comparer plusieurs années.

## Avant de présenter

1. Lancer `make run` et vérifier que les fichiers ont été créés dans `outputs/`.
2. Lire `indicateurs.json` et vérifier les valeurs du rapport.
3. Ouvrir les cinq graphiques et noter une observation appuyée par une valeur.
4. Expliquer une règle de nettoyage et une limite sans lire le texte mot à mot.
5. Ouvrir l’application publique, installer-la si possible, et montrer un import
   de fichier ainsi que le mode hors ligne.
6. Être capable de dire où Pandas intervient, où PySpark intervient et comment
   le site est publié.
