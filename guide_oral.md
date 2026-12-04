# Guide pour comprendre et présenter le projet

## Le projet en une minute

« J’analyse des transactions d’une boutique en ligne avec un jeu de données public du dépôt UCI. J’utilise Pandas pour lire et préparer le fichier, puis PySpark pour traiter les lignes et calculer des regroupements. Je présente les résultats avec quatre graphiques : ventes par mois, produit, pays et jour de la semaine. Le but est de décrire les ventes de cette boutique, sans prétendre expliquer toutes les causes ni parler de tous les commerces. »

## Le chemin des données

```text
Source UCI (classeur Excel)
        ↓ Pandas : exploration et nettoyage
CSV nettoyé + bilan de nettoyage
        ↓ PySpark : lecture, filtres, agrégations
Indicateurs + quatre petits tableaux de résultats
        ↓ Matplotlib
Quatre graphiques et résultats pour le rapport
```

## Notions à savoir expliquer

### Qu’est-ce qu’une ligne du jeu de données ?

Une ligne décrit un article inscrit sur une facture. Une facture peut donc avoir plusieurs lignes, une par produit ou ligne de produit.

### Qu’est-ce que le chiffre d’affaires utilisé ici ?

Pour chaque ligne, le programme multiplie la quantité par le prix unitaire, puis additionne ces montants. Comme les prix du fichier sont en livres sterling, les résultats sont en GBP. Ce calcul ne tient pas compte des coûts : ce n’est pas un bénéfice.

### Pourquoi utiliser Pandas puis PySpark ?

Pandas permet de lire simplement le classeur Excel et de préparer le fichier. PySpark sert ensuite à faire les regroupements et agrégations demandés avec Spark. Le jeu comprend environ 542 000 lignes : c’est assez grand pour pratiquer Spark, même si ce n’est pas un volume comparable aux très grands systèmes de production.

### Qu’est-ce qu’un DataFrame Spark ?

C’est une table de données distribuée que Spark peut traiter avec des opérations comme `filter`, `groupBy` et `agg`. Dans ce projet, Spark fonctionne en mode local sur l’ordinateur (`local[*]`), en utilisant les cœurs disponibles.

### Pourquoi nettoyer les données ?

Les données brutes peuvent contenir des lignes répétées, des champs absents, des annulations et des lignes avec une quantité ou un prix non positif. Le nettoyage rend les règles de calcul explicites. Il faut toujours dire quelles lignes ont été retirées et pourquoi.

### Pourquoi garder les lignes sans identifiant client ?

On peut encore calculer les ventes, le produit, le pays et la date sans connaître le client. Ces lignes sont donc conservées pour les analyses de ventes ; elles ne comptent pas comme clients identifiés.

### Que montrent les quatre graphiques ?

- **Mois :** évolution du chiffre d’affaires au fil de la période.
- **Produits :** les dix produits au chiffre d’affaires le plus élevé.
- **Pays :** les dix pays au chiffre d’affaires le plus élevé dans ce jeu.
- **Jour :** le chiffre d’affaires regroupé par jour de la semaine.

Pour chaque résultat, je décris ce que le graphique montre et je rappelle que cette observation ne prouve pas sa cause.

## Questions possibles du formateur

**Pourquoi ce sujet ?**  
Les transactions sont concrètes et permettent de pratiquer toutes les étapes : collecte, exploration, nettoyage, transformations Spark, agrégations et visualisation.

**Quelle est la source ?**  
Le jeu Online Retail du UCI Machine Learning Repository. La page UCI décrit une boutique en ligne britannique et une période allant de décembre 2010 à décembre 2011. La source est citée dans le cahier des charges et le rapport.

**Comment calculez-vous le montant d’une ligne ?**  
Quantité multipliée par prix unitaire. La somme de ces montants donne le chiffre d’affaires retenu par l’analyse.

**Pourquoi les factures qui commencent par C sont-elles retirées ?**  
La documentation UCI explique que les numéros commençant par C correspondent à des annulations. Le périmètre de cette version est l’analyse des ventes positives, donc ces lignes sont exclues.

**Quelle est une limite du projet ?**  
Les données concernent une seule boutique et une période ancienne. Elles ne donnent ni les coûts ni les raisons des variations. Les résultats ne représentent pas tout le commerce en ligne.

**Quelles améliorations proposeriez-vous ?**  
Ajouter l’analyse séparée des annulations et retours, intégrer les coûts pour estimer la marge, et utiliser des données plus récentes pour comparer les périodes.

## Avant de présenter

1. Lancer le programme et vérifier que les fichiers ont été créés dans `outputs/`.
2. Lire `indicateurs.json` et compléter les valeurs du rapport.
3. Ouvrir chaque graphique et noter une observation appuyée par une valeur.
4. Expliquer une règle de nettoyage et une limite sans lire le texte mot à mot.
5. Être capable de dire où Pandas intervient et où PySpark intervient.
