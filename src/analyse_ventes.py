"""Mini-projet Big Data : analyse de ventes en ligne avec Pandas et PySpark.

Lancement depuis la racine du projet :

    python src/analyse_ventes.py

Le jeu de données public UCI « Online Retail » est téléchargé au premier
lancement, nettoyé avec Pandas, agrégé avec PySpark, puis transformé en
graphiques et en tableau de bord statique publiable sur GitHub Pages.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Créer les graphiques sans fenêtre interactive.

import matplotlib.pyplot as plt
import pandas as pd
import requests
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
SITE_DIR = ROOT / "docs"  # Dossier publié par GitHub Pages.
SOURCE_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
ZIP_PATH = DATA_DIR / "online_retail.zip"
EXCEL_PATH = DATA_DIR / "Online Retail.xlsx"
CSV_PATH = OUTPUT_DIR / "ventes_nettoyees.csv"
RAPPORT_PATH = ROOT / "rapport.md"

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
LOG = logging.getLogger("analyse_ventes")

# Colonnes attendues dans le fichier source UCI.
EXPECTED_COLUMNS = {
    "invoiceno", "stockcode", "description", "quantity",
    "invoicedate", "unitprice", "customerid", "country",
}

RENAMES = {
    "invoiceno": "invoice_no",
    "stockcode": "stock_code",
    "invoicedate": "invoice_date",
    "unitprice": "unit_price",
    "customerid": "customer_id",
}

COLONNES_PROPRES = [
    "invoice_no", "stock_code", "description", "quantity",
    "invoice_date", "unit_price", "customer_id", "country", "line_total",
]

# Références produit : 5 chiffres, éventuellement suivis de 1 à 3 lettres.
# Exclut le port, les frais, les ajustements et les bons cadeaux du classement
# des produits, tout en les laissant dans le chiffre d'affaires total facturé.
REGEX_PRODUIT = r"^[0-9]{5}[A-Za-z]{0,3}$"


# ---------------------------------------------------------------------------
# 1. Collecte
# ---------------------------------------------------------------------------
def telecharger_donnees(force: bool = False) -> None:
    """Télécharge et extrait le classeur source UCI si nécessaire."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if EXCEL_PATH.exists() and not force:
        LOG.info("Fichier source déjà présent : %s", EXCEL_PATH.name)
        return

    LOG.info("Téléchargement du jeu de données UCI (connexion Internet requise)…")
    response = requests.get(
        SOURCE_URL,
        timeout=180,
        headers={"User-Agent": "projet-analyse-ventes/1.0 (usage pedagogique)"},
    )
    response.raise_for_status()
    ZIP_PATH.write_bytes(response.content)

    with zipfile.ZipFile(ZIP_PATH) as archive:
        excel_member = next(
            (name for name in archive.namelist() if name.lower().endswith(".xlsx")),
            None,
        )
        if excel_member is None:
            raise FileNotFoundError("Aucun fichier .xlsx trouvé dans l’archive UCI.")
        EXCEL_PATH.write_bytes(archive.read(excel_member))
    LOG.info("Données téléchargées et extraites dans %s.", DATA_DIR)


# ---------------------------------------------------------------------------
# 2. Exploration et nettoyage (Pandas)
# ---------------------------------------------------------------------------
def charger_donnees_excel(chemin: Path | None = None) -> pd.DataFrame:
    """Lit le classeur Excel source et normalise les noms de colonnes."""
    chemin = chemin or EXCEL_PATH
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier source introuvable : {chemin}")
    LOG.info("Lecture du fichier Excel avec Pandas…")
    df = pd.read_excel(chemin, engine="openpyxl")
    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]
    manquantes = EXPECTED_COLUMNS - set(df.columns)
    if manquantes:
        raise ValueError(
            "Colonnes inattendues. Manquantes : "
            f"{sorted(manquantes)}. Reçues : {sorted(df.columns)}"
        )
    return df


def nettoyer_ventes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Nettoie les lignes de vente et renvoie la table propre + le bilan.

    Règles appliquées :
    - suppression des lignes sans facture, produit, date, quantité, prix ou pays ;
    - description manquante remplacée par « Description inconnue » ;
    - doublons exacts supprimés ;
    - annulations (facture commençant par C), quantités <= 0 et prix <= 0 exclus ;
    - calcul de ``line_total = quantity * unit_price``.
    """
    df = df.copy()
    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]
    manquantes = EXPECTED_COLUMNS - set(df.columns)
    if manquantes:
        raise ValueError(
            "Colonnes inattendues. Manquantes : "
            f"{sorted(manquantes)}. Reçues : {sorted(df.columns)}"
        )

    stats: dict[str, int] = {
        "lignes_initiales": int(len(df)),
        "cellules_manquantes_initiales": int(df.isna().sum().sum()),
        "doublons_exacts_initiaux": int(df.duplicated().sum()),
    }

    df = df.rename(columns=RENAMES)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    for colonne in ("invoice_no", "stock_code", "country"):
        df[colonne] = df[colonne].astype("string").str.strip()

    required = [
        "invoice_no", "stock_code", "invoice_date",
        "quantity", "unit_price", "country",
    ]
    avant = len(df)
    df = df.dropna(subset=required)
    stats["lignes_supprimees_valeurs_manquantes"] = int(avant - len(df))

    df["description"] = (
        df["description"].fillna("Description inconnue").astype(str).str.strip()
    )
    df["description"] = df["description"].replace("", "Description inconnue")

    avant = len(df)
    df = df.drop_duplicates()
    stats["doublons_exacts_supprimes"] = int(avant - len(df))

    # Les factures commençant par C sont des annulations dans ce jeu de données.
    est_annulation = df["invoice_no"].str.upper().str.startswith("C", na=False)
    avant = len(df)
    df = df[~est_annulation]
    stats["annulations_exclues"] = int(avant - len(df))

    avant = len(df)
    df = df[(df["quantity"] > 0) & (df["unit_price"] > 0)]
    stats["lignes_non_positives_exclues"] = int(avant - len(df))

    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)
    df = df[COLONNES_PROPRES].sort_values(
        ["invoice_date", "invoice_no", "stock_code"], kind="stable"
    ).reset_index(drop=True)

    stats["lignes_apres_nettoyage"] = int(len(df))
    stats["part_conservee_pct"] = round(
        100 * len(df) / stats["lignes_initiales"], 2
    ) if stats["lignes_initiales"] else 0.0
    return df, stats


def preparer_donnees() -> dict[str, int]:
    """Télécharge, nettoie et écrit le CSV propre utilisé par Spark."""
    telecharger_donnees()
    brut = charger_donnees_excel()
    propre, stats = nettoyer_ventes(brut)
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    propre.to_csv(CSV_PATH, index=False, encoding="utf-8")
    (OUTPUT_DIR / "bilan_nettoyage.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOG.info("Lignes conservées après nettoyage : %s", f"{len(propre):,}".replace(",", " "))
    LOG.info("CSV propre enregistré : %s", CSV_PATH)
    return stats


# ---------------------------------------------------------------------------
# 3. Agrégations distribuées (PySpark)
# ---------------------------------------------------------------------------
SCHEMA_VENTES = StructType(
    [
        StructField("invoice_no", StringType(), True),
        StructField("stock_code", StringType(), True),
        StructField("description", StringType(), True),
        StructField("quantity", LongType(), True),
        StructField("invoice_date", TimestampType(), True),
        StructField("unit_price", DoubleType(), True),
        StructField("customer_id", DoubleType(), True),
        StructField("country", StringType(), True),
        StructField("line_total", DoubleType(), True),
    ]
)


def creer_session_spark() -> SparkSession:
    """Crée une session Spark locale adaptée à un poste de travail."""
    # Évite le conflit « Python in worker has different version » lorsque
    # plusieurs Python sont installés (le venv doit être utilisé partout).
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    spark = (
        SparkSession.builder
        .appName("MiniProjetAnalyseVentes")
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def agreger_ventes(ventes: DataFrame) -> dict[str, object]:
    """Calcule tous les indicateurs et tableaux à partir des ventes propres."""
    total_rows = int(ventes.count())
    if total_rows == 0:
        raise ValueError("Aucune ligne exploitable après nettoyage.")

    totaux = ventes.agg(
        F.round(F.sum("line_total"), 2).alias("chiffre_affaires_total"),
        F.countDistinct("invoice_no").alias("nombre_factures"),
        F.countDistinct("customer_id").alias("nombre_clients_identifies"),
        F.round(F.avg("line_total"), 2).alias("montant_moyen_ligne"),
        F.sum("quantity").alias("quantites_vendues"),
    ).first().asDict()

    # Le classement des produits ignore le port, les frais et les bons cadeaux.
    ventes_produits = ventes.filter(F.col("stock_code").rlike(REGEX_PRODUIT))
    infos_produits = ventes_produits.agg(
        F.countDistinct("stock_code").alias("nombre_produits"),
        F.count("*").alias("lignes_produits"),
        F.round(F.sum("line_total"), 2).alias("chiffre_affaires_produits"),
    ).first().asDict()

    mensuel = (
        ventes.withColumn("mois", F.date_format("invoice_date", "yyyy-MM"))
        .groupBy("mois")
        .agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        )
        .orderBy("mois")
        .toPandas()
    )

    top_produits = (
        ventes_produits.groupBy("stock_code", "description")
        .agg(F.round(F.sum("line_total"), 2).alias("chiffre_affaires"))
        .orderBy(F.desc("chiffre_affaires"), "stock_code")
        .limit(10)
        .toPandas()
    )

    ventes_pays = (
        ventes.groupBy("country")
        .agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        )
        .orderBy(F.desc("chiffre_affaires"), "country")
        .toPandas()
    )
    top_pays = ventes_pays.head(10).copy()

    ordre_jours = F.array(
        F.lit("Lundi"), F.lit("Mardi"), F.lit("Mercredi"), F.lit("Jeudi"),
        F.lit("Vendredi"), F.lit("Samedi"), F.lit("Dimanche"),
    )
    jours = (
        ventes.withColumn("jour_num", F.dayofweek("invoice_date"))
        # Spark : dimanche=1 … samedi=7. L'index donne lundi=1 … dimanche=7.
        .withColumn("jour_index", F.pmod(F.col("jour_num") + 5, F.lit(7)))
        .withColumn("jour", F.element_at(ordre_jours, F.col("jour_index") + 1))
        .groupBy("jour", "jour_index")
        .agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        )
        .orderBy("jour_index")
        .drop("jour_index")
        .toPandas()
    )

    stats: dict[str, object] = {"lignes_analysees": total_rows}
    for cle, valeur in {**totaux, **infos_produits}.items():
        if valeur is None:
            stats[cle] = None
        elif isinstance(valeur, float):
            stats[cle] = float(valeur)
        else:
            stats[cle] = int(valeur)
    if stats.get("chiffre_affaires_total"):
        stats["part_produits_pct"] = round(
            100 * float(stats["chiffre_affaires_produits"])
            / float(stats["chiffre_affaires_total"]),
            2,
        )
    stats["pays_avec_ventes"] = int(ventes.select("country").distinct().count())
    stats["premier_mois"] = str(mensuel["mois"].min()) if not mensuel.empty else None
    stats["dernier_mois"] = str(mensuel["mois"].max()) if not mensuel.empty else None

    return {
        "stats": stats,
        "mensuel": mensuel,
        "top_produits": top_produits,
        "top_pays": top_pays,
        "tous_pays": ventes_pays,
        "jours": jours,
    }


def analyser_avec_spark() -> dict[str, object]:
    """Charge le CSV propre dans Spark, agrège et exporte les résultats."""
    spark = creer_session_spark()
    try:
        ventes = (
            spark.read
            .option("header", True)
            .schema(SCHEMA_VENTES)
            .csv(str(CSV_PATH))
            .filter(F.col("invoice_date").isNotNull())
        )
        ventes.cache()
        resultats = agreger_ventes(ventes)
        stats = resultats["stats"]

        exports = {
            "ventes_mensuelles.csv": resultats["mensuel"],
            "top_produits.csv": resultats["top_produits"],
            "ventes_par_pays.csv": resultats["top_pays"],
            "ventes_par_jour.csv": resultats["jours"],
        }
        for nom, tableau in exports.items():
            tableau.to_csv(OUTPUT_DIR / nom, index=False, encoding="utf-8")

        (OUTPUT_DIR / "indicateurs.json").write_text(
            json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        LOG.info(
            "Indicateurs calculés :\n%s",
            json.dumps(stats, ensure_ascii=False, indent=2),
        )
        return resultats
    finally:
        spark.stop()


# ---------------------------------------------------------------------------
# 4. Visualisations (Matplotlib)
# ---------------------------------------------------------------------------
def creer_graphiques(
    mensuel: pd.DataFrame, produits: pd.DataFrame,
    pays: pd.DataFrame, jours: pd.DataFrame,
) -> dict[str, Path]:
    """Crée quatre graphiques PNG à partir des agrégations Spark."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    chemins: dict[str, Path] = {}

    def enregistrer(fig: plt.Figure, nom: str) -> None:
        chemin = OUTPUT_DIR / nom
        fig.tight_layout()
        fig.savefig(chemin, dpi=160, bbox_inches="tight")
        plt.close(fig)
        chemins[nom] = chemin

    fig, ax = plt.subplots(figsize=(11, 5))
    positions = range(len(mensuel))
    ax.plot(
        positions, mensuel["chiffre_affaires"],
        marker="o", linewidth=2.2, color="#176B87",
    )
    ax.fill_between(
        positions, mensuel["chiffre_affaires"],
        color="#176B87", alpha=0.12,
    )
    ax.set_xticks(list(positions))
    ax.set_xticklabels(mensuel["mois"], rotation=45)
    ax.set(
        title="Chiffre d’affaires par mois",
        xlabel="Mois", ylabel="Montant (GBP)",
    )
    enregistrer(fig, "01_chiffre_affaires_mensuel.png")

    fig, ax = plt.subplots(figsize=(10, 6))
    ordonne = produits.sort_values("chiffre_affaires")
    ax.barh(ordonne["description"], ordonne["chiffre_affaires"], color="#64CCC5")
    ax.set(
        title="10 produits au chiffre d’affaires le plus élevé",
        xlabel="Montant (GBP)",
    )
    enregistrer(fig, "02_top_produits.png")

    fig, ax = plt.subplots(figsize=(10, 6))
    ordonne = pays.sort_values("chiffre_affaires")
    ax.barh(ordonne["country"], ordonne["chiffre_affaires"], color="#DAA520")
    ax.set(
        title="Chiffre d’affaires des 10 premiers pays",
        xlabel="Montant (GBP)",
    )
    enregistrer(fig, "03_ventes_par_pays.png")

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(jours["jour"], jours["chiffre_affaires"], color="#8E7DBE")
    ax.set(
        title="Chiffre d’affaires selon le jour de la semaine",
        xlabel="Jour", ylabel="Montant (GBP)",
    )
    ax.tick_params(axis="x", rotation=25)
    enregistrer(fig, "04_ventes_par_jour.png")

    LOG.info("Quatre graphiques enregistrés dans outputs/.")
    return chemins


# ---------------------------------------------------------------------------
# 5. Rapport et tableau de bord public
# ---------------------------------------------------------------------------
def _fmt_int(valeur: object) -> str:
    try:
        return f"{int(valeur):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—"


def _fmt_gbp(valeur: object) -> str:
    try:
        return f"{float(valeur):,.2f}".replace(",", " ").replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def remplir_rapport(
    stats: dict[str, object], resultats: dict[str, object]
) -> None:
    """Écrit rapport.md avec les chiffres réellement calculés."""
    mensuel: pd.DataFrame = resultats["mensuel"]  # type: ignore[assignment]
    produits: pd.DataFrame = resultats["top_produits"]  # type: ignore[assignment]
    pays: pd.DataFrame = resultats["top_pays"]  # type: ignore[assignment]
    jours: pd.DataFrame = resultats["jours"]  # type: ignore[assignment]

    meilleur_mois = mensuel.loc[mensuel["chiffre_affaires"].idxmax()]
    pire_mois = mensuel.loc[mensuel["chiffre_affaires"].idxmin()]
    meilleur_produit = produits.iloc[0]
    meilleur_pays = pays.iloc[0]
    meilleur_jour = jours.loc[jours["chiffre_affaires"].idxmax()]

    contenu = f"""# Rapport — Analyse des ventes en ligne

> Résultats générés automatiquement le {datetime.now(timezone.utc):%d/%m/%Y à %H:%M} UTC
> à partir du jeu de données public UCI Online Retail.

## Résumé

Ce projet analyse les transactions d’une boutique en ligne britannique avec Pandas
et PySpark. Après exploration et nettoyage, Spark calcule les ventes par mois,
produit, pays et jour de la semaine. Le jeu couvre la période du
**{stats.get('premier_mois')}** au **{stats.get('dernier_mois')}**. Le chiffre
d’affaires total retenu est de **{_fmt_gbp(stats.get('chiffre_affaires_total'))} GBP**
pour **{_fmt_int(stats.get('lignes_analysees'))} lignes** nettoyées.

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
| Lignes au départ | {_fmt_int(stats.get('lignes_initiales'))} |
| Cellules manquantes au départ | {_fmt_int(stats.get('cellules_manquantes_initiales'))} |
| Doublons exacts détectés | {_fmt_int(stats.get('doublons_exacts_initiaux'))} |
| Lignes après nettoyage | {_fmt_int(stats.get('lignes_apres_nettoyage'))} |

Les ventes analysées excluent les annulations et les lignes à quantité ou prix
nul/négatif. Les clients dont l’identifiant manque sont conservés : le chiffre
d’affaires reste calculable même lorsque l’identité du client n’est pas connue.

## 5. Résultats et graphiques

### 5.1 Évolution mensuelle

![Chiffre d’affaires par mois](docs/assets/01_chiffre_affaires_mensuel.png)

Le mois au chiffre d’affaires le plus élevé est **{meilleur_mois['mois']}** avec
**{_fmt_gbp(meilleur_mois['chiffre_affaires'])} GBP**. Le mois le plus faible est
**{pire_mois['mois']}** avec **{_fmt_gbp(pire_mois['chiffre_affaires'])} GBP**.
Le jeu ne donne pas directement la cause de ces variations ; il faut les
rapprocher d’événements commerciaux ou de données plus récentes.

### 5.2 Produits

![Top produits](docs/assets/02_top_produits.png)

Le produit en tête selon le chiffre d’affaires est
**{meilleur_produit['description']}** (code {meilleur_produit['stock_code']}) avec
**{_fmt_gbp(meilleur_produit['chiffre_affaires'])} GBP**. Ce classement mesure le
chiffre d’affaires total, pas la marge ni la popularité seule. Il ne retient que
les références produit (5 chiffres, éventuellement suivis de lettres) : le port,
les frais et les bons cadeaux sont donc exclus du top, mais restent comptés dans
le chiffre d’affaires total facturé.

### 5.3 Pays

![Ventes par pays](docs/assets/03_ventes_par_pays.png)

Le pays au chiffre d’affaires le plus élevé est **{meilleur_pays['country']}** avec
**{_fmt_gbp(meilleur_pays['chiffre_affaires'])} GBP**. Cette observation décrit
les ventes de la boutique étudiée uniquement.

### 5.4 Jour de la semaine

![Ventes par jour](docs/assets/04_ventes_par_jour.png)

Le chiffre d’affaires le plus élevé apparaît le **{meilleur_jour['jour']}** avec
**{_fmt_gbp(meilleur_jour['chiffre_affaires'])} GBP**. Une analyse complémentaire
pourrait comparer le nombre de factures et le panier moyen par jour.

## 6. Indicateurs principaux

| Indicateur | Valeur |
|---|---:|
| Lignes analysées | {_fmt_int(stats.get('lignes_analysees'))} |
| Chiffre d’affaires total (GBP) | {_fmt_gbp(stats.get('chiffre_affaires_total'))} |
| Factures distinctes | {_fmt_int(stats.get('nombre_factures'))} |
| Clients identifiés | {_fmt_int(stats.get('nombre_clients_identifies'))} |
| Produits distincts | {_fmt_int(stats.get('nombre_produits'))} |
| Lignes de produits | {_fmt_int(stats.get('lignes_produits'))} |
| CA des produits (GBP) | {_fmt_gbp(stats.get('chiffre_affaires_produits'))} |
| Part des produits dans le CA | {str(stats.get('part_produits_pct', '—')).replace('.', ',')} % |
| Quantités vendues | {_fmt_int(stats.get('quantites_vendues'))} |
| Montant moyen d’une ligne (GBP) | {_fmt_gbp(stats.get('montant_moyen_ligne'))} |
| Pays avec des ventes | {_fmt_int(stats.get('pays_avec_ventes'))} |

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
"""
    RAPPORT_PATH.write_text(contenu, encoding="utf-8")
    LOG.info("Rapport complété avec les résultats réels : %s", RAPPORT_PATH)


def generer_dashboard(
    resultats: dict[str, object], site_dir: Path | None = None
) -> Path:
    """Construit un site statique autonome dans docs/ (GitHub Pages)."""
    modele = ROOT / "src" / "dashboard_template.html"
    if not modele.exists():
        raise FileNotFoundError(f"Modèle de tableau de bord introuvable : {modele}")
    site = site_dir or SITE_DIR

    (site / "assets").mkdir(parents=True, exist_ok=True)
    (site / "data").mkdir(parents=True, exist_ok=True)

    stats: dict[str, object] = resultats["stats"]  # type: ignore[assignment]
    donnees = {
        "genere_le": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"),
        "indicateurs": stats,
        "mensuel": json.loads(resultats["mensuel"].to_json(orient="records")),  # type: ignore[union-attr]
        "produits": json.loads(resultats["top_produits"].to_json(orient="records")),  # type: ignore[union-attr]
        "pays": json.loads(resultats["top_pays"].to_json(orient="records")),  # type: ignore[union-attr]
        "jours": json.loads(resultats["jours"].to_json(orient="records")),  # type: ignore[union-attr]
    }
    (site / "data" / "dashboard.json").write_text(
        json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Copier les graphiques PNG et le CSV agrégé pour les téléchargements.
    for png in OUTPUT_DIR.glob("*.png"):
        shutil.copy2(png, site / "assets" / png.name)
    for csv in OUTPUT_DIR.glob("*.csv"):
        if csv.name != CSV_PATH.name:  # Ne pas publier les transactions détaillées.
            shutil.copy2(csv, site / "assets" / csv.name)

    # Plotly est embarqué pour que le site fonctionne sans CDN externe.
    try:
        import plotly
        source_plotly = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
        if source_plotly.exists():
            shutil.copy2(source_plotly, site / "assets" / "plotly.min.js")
            LOG.info("Plotly embarqué : %s", source_plotly)
    except Exception as exc:  # pragma: no cover - dépend de l'installation
        LOG.warning("Plotly local indisponible (%s). Le CDN sera utilisé.", exc)

    html = modele.read_text(encoding="utf-8").replace(
        "/*__DONNEES__*/", f"const D = {json.dumps(donnees, ensure_ascii=False)};"
    )
    (site / "index.html").write_text(html, encoding="utf-8")
    LOG.info("Tableau de bord généré : %s", site / "index.html")
    return site / "index.html"


# ---------------------------------------------------------------------------
# 6. Orchestration
# ---------------------------------------------------------------------------
def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    bilan = preparer_donnees()
    resultats = analyser_avec_spark()
    stats = {**bilan, **resultats["stats"]}  # type: ignore[arg-type]
    resultats["stats"] = stats
    creer_graphiques(
        resultats["mensuel"],  # type: ignore[arg-type]
        resultats["top_produits"],  # type: ignore[arg-type]
        resultats["top_pays"],  # type: ignore[arg-type]
        resultats["jours"],  # type: ignore[arg-type]
    )
    (OUTPUT_DIR / "indicateurs.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    remplir_rapport(stats, resultats)
    generer_dashboard(resultats)
    try:
        try:
            from generer_presentation import generer_presentation
        except ImportError:  # exécution via « python -m src.analyse_ventes »
            from src.generer_presentation import generer_presentation
        presentation = generer_presentation()
        LOG.info("Présentation générée : %s", presentation)
    except Exception as exc:  # pragma: no cover - dépend de l'installation
        LOG.warning("Présentation non générée : %s", exc)
    LOG.info("Terminé. Consultez outputs/, rapport.md et docs/index.html.")


if __name__ == "__main__":
    main()
