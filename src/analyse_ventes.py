"""Mini-projet Big Data : analyse de ventes en ligne avec Pandas et PySpark.

Lancez depuis le dossier projet : python src/analyse_ventes.py
Le jeu de données est téléchargé depuis UCI au premier lancement.
"""

from __future__ import annotations

import json
import logging
import argparse
import re
import unicodedata
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Permet de créer les graphiques sans fenêtre interactive.
import matplotlib.pyplot as plt
import pandas as pd
import requests
from pyspark.sql import SparkSession, functions as F


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
SOURCE_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
ZIP_PATH = DATA_DIR / "online_retail.zip"
EXCEL_PATH = DATA_DIR / "Online Retail.xlsx"
CSV_PATH = OUTPUT_DIR / "ventes_nettoyees.csv"

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
LOG = logging.getLogger("analyse_ventes")


def telecharger_donnees() -> None:
    """Télécharge et extrait le fichier original si nécessaire."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if EXCEL_PATH.exists():
        LOG.info("Fichier source déjà présent : %s", EXCEL_PATH.name)
        return

    LOG.info("Téléchargement du jeu de données UCI (connexion Internet requise)…")
    response = requests.get(SOURCE_URL, timeout=120)
    response.raise_for_status()
    ZIP_PATH.write_bytes(response.content)

    # Le ZIP contient normalement Online Retail.xlsx. On repère le fichier Excel
    # sans dépendre de la casse exacte du nom.
    import zipfile

    with zipfile.ZipFile(ZIP_PATH) as archive:
        excel_member = next(
            (name for name in archive.namelist() if name.lower().endswith(".xlsx")),
            None,
        )
        if excel_member is None:
            raise FileNotFoundError("Aucun fichier .xlsx trouvé dans l’archive UCI.")
        EXCEL_PATH.write_bytes(archive.read(excel_member))
    LOG.info("Données téléchargées et extraites.")


def normaliser_colonnes(df: pd.DataFrame) -> pd.DataFrame:
    """Reconnaît quelques noms de colonnes anglais et français courants."""
    aliases = {
        "invoiceno": "invoice_no", "invoice": "invoice_no", "invoice_number": "invoice_no",
        "invoice_no": "invoice_no", "numero_facture": "invoice_no",
        "numero_de_facture": "invoice_no", "facture": "invoice_no",
        "stockcode": "stock_code", "stock_code": "stock_code", "product_code": "stock_code",
        "code_produit": "stock_code", "description": "description", "produit": "description",
        "nom_produit": "description", "quantity": "quantity", "quantite": "quantity",
        "invoicedate": "invoice_date", "invoice_date": "invoice_date", "date": "invoice_date",
        "date_facture": "invoice_date", "unitprice": "unit_price", "unit_price": "unit_price",
        "prix_unitaire": "unit_price", "customerid": "customer_id", "customer_id": "customer_id",
        "id_client": "customer_id", "country": "country", "pays": "country",
    }

    def normaliser(nom: object) -> str:
        texte = unicodedata.normalize("NFKD", str(nom).strip().lower())
        texte = "".join(car for car in texte if not unicodedata.combining(car))
        texte = re.sub(r"[^a-z0-9]+", "_", texte).strip("_")
        return aliases.get(texte, texte)

    df.columns = [normaliser(col) for col in df.columns]
    if len(set(df.columns)) != len(df.columns):
        raise ValueError("Deux colonnes deviennent identiques après normalisation.")
    return df


def preparer_donnees(fichier_source: Path | None = None) -> dict[str, int]:
    """Lit UCI ou un CSV/XLSX personnel, puis nettoie les lignes de vente."""
    if fichier_source is None:
        telecharger_donnees()
        LOG.info("Lecture du jeu UCI avec Pandas…")
        df = pd.read_excel(EXCEL_PATH, engine="openpyxl")
    else:
        fichier_source = fichier_source.expanduser().resolve()
        if not fichier_source.is_file():
            raise FileNotFoundError(f"Fichier introuvable : {fichier_source}")
        extension = fichier_source.suffix.lower()
        if extension == ".csv":
            df = pd.read_csv(fichier_source, sep=None, engine="python", encoding="utf-8-sig")
        elif extension == ".xlsx":
            df = pd.read_excel(fichier_source)
        else:
            raise ValueError("Format non pris en charge. Choisis un fichier .csv ou .xlsx.")
        LOG.info("Lecture de ton fichier : %s", fichier_source.name)

    df = normaliser_colonnes(df)

    required = {"invoice_no", "stock_code", "quantity", "invoice_date", "unit_price", "country"}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(
            "Colonnes nécessaires absentes : " + ", ".join(sorted(missing_columns)) +
            ". Vérifie les noms de colonnes décrits dans le README."
        )
    if "description" not in df.columns:
        df["description"] = "Description inconnue"
    if "customer_id" not in df.columns:
        df["customer_id"] = pd.NA

    # Conserver un bilan avant nettoyage pour documenter les problèmes observés.
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    initial_rows = len(df)
    LOG.info("Lignes initiales : %s", f"{initial_rows:,}".replace(",", " "))
    LOG.info("Cellules manquantes : %s", f"{missing_cells:,}".replace(",", " "))
    LOG.info("Lignes dupliquées exactes : %s", f"{duplicate_rows:,}".replace(",", " "))

    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce", dayfirst=True)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["invoice_no"] = df["invoice_no"].astype("string").str.strip()
    df["stock_code"] = df["stock_code"].astype("string").str.strip()
    df["country"] = df["country"].astype("string").str.strip()

    required = ["invoice_no", "stock_code", "invoice_date", "quantity", "unit_price", "country"]
    df = df.dropna(subset=required)
    df["description"] = df["description"].fillna("Description inconnue").astype(str).str.strip()
    df["description"] = df["description"].replace("", "Description inconnue")
    df = df.drop_duplicates()

    # Les factures commençant par C sont des annulations dans ce jeu de données.
    # Quantités négatives et prix nuls/négatifs ne sont pas des ventes positives.
    df = df[~df["invoice_no"].str.upper().str.startswith("C", na=False)]
    df = df[(df["quantity"] > 0) & (df["unit_price"] > 0)]
    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)

    keep = [
        "invoice_no", "stock_code", "description", "quantity", "invoice_date",
        "unit_price", "customer_id", "country", "line_total",
    ]
    df[keep].to_csv(CSV_PATH, index=False, encoding="utf-8")
    stats = {
        "lignes_initiales": int(initial_rows),
        "cellules_manquantes_initiales": missing_cells,
        "doublons_exacts_initiaux": duplicate_rows,
        "lignes_apres_nettoyage": int(len(df)),
    }
    (OUTPUT_DIR / "bilan_nettoyage.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOG.info("Lignes conservées après nettoyage : %s", f"{len(df):,}".replace(",", " "))
    LOG.info("CSV propre enregistré dans outputs/ventes_nettoyees.csv")
    return stats


def creer_graphiques(mensuel: pd.DataFrame, produits: pd.DataFrame,
                     pays: pd.DataFrame, jours: pd.DataFrame) -> None:
    """Crée quatre graphiques à partir des agrégations Spark."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(mensuel["mois"], mensuel["chiffre_affaires"], marker="o", color="#176B87")
    ax.set(title="Chiffre d’affaires par mois", xlabel="Mois", ylabel="Montant (GBP)")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_chiffre_affaires_mensuel.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = produits.sort_values("chiffre_affaires")
    ax.barh(ordered["description"], ordered["chiffre_affaires"], color="#64CCC5")
    ax.set(title="10 produits au chiffre d’affaires le plus élevé", xlabel="Montant (GBP)")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_top_produits.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = pays.sort_values("chiffre_affaires")
    ax.barh(ordered["country"], ordered["chiffre_affaires"], color="#DAA520")
    ax.set(title="Chiffre d’affaires des 10 premiers pays", xlabel="Montant (GBP)")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_ventes_par_pays.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(jours["jour"], jours["chiffre_affaires"], color="#8E7DBE")
    ax.set(title="Chiffre d’affaires selon le jour de la semaine", xlabel="Jour", ylabel="Montant (GBP)")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "04_ventes_par_jour.png", dpi=160)
    plt.close(fig)
    LOG.info("Quatre graphiques enregistrés dans outputs/.")


def analyser_avec_spark() -> dict[str, object]:
    """Charge le CSV nettoyé dans Spark, agrège et exporte les indicateurs."""
    spark = (
        SparkSession.builder
        .appName("MiniProjetAnalyseVentes")
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    try:
        ventes = (
            spark.read.option("header", True).option("inferSchema", True)
            .csv(str(CSV_PATH))
            .withColumn("invoice_date", F.to_timestamp("invoice_date"))
            .filter(F.col("invoice_date").isNotNull())
        )
        ventes.cache()
        total_rows = ventes.count()
        totals = ventes.agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires_total"),
            F.countDistinct("invoice_no").alias("nombre_factures"),
            F.countDistinct("customer_id").alias("nombre_clients_identifies"),
            F.round(F.avg("line_total"), 2).alias("montant_moyen_ligne"),
            F.sum("quantity").alias("quantites_vendues"),
        ).first().asDict()

        monthly_sdf = ventes.withColumn("mois", F.date_format("invoice_date", "yyyy-MM"))
        monthly = monthly_sdf.groupBy("mois").agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        ).orderBy("mois")
        top_products = ventes.groupBy("stock_code", "description").agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires")
        ).orderBy(F.desc("chiffre_affaires")).limit(10)
        top_countries = ventes.groupBy("country").agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires")
        ).orderBy(F.desc("chiffre_affaires")).limit(10)
        day_order = F.array(
            F.lit("Lundi"), F.lit("Mardi"), F.lit("Mercredi"), F.lit("Jeudi"),
            F.lit("Vendredi"), F.lit("Samedi"), F.lit("Dimanche"),
        )
        weekdays = ventes.withColumn("jour_num", F.dayofweek("invoice_date"))
        # Spark numérote dimanche=1; l'index ci-dessous donne lundi=1…dimanche=7.
        weekdays = weekdays.withColumn("jour_index", F.pmod(F.col("jour_num") + 5, F.lit(7)))
        weekdays = weekdays.withColumn("jour", F.element_at(day_order, F.col("jour_index") + 1))
        weekday_sales = weekdays.groupBy("jour", "jour_index").agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires")
        ).orderBy("jour_index").drop("jour_index")

        mensuel_pd = monthly.toPandas()
        produits_pd = top_products.toPandas()
        pays_pd = top_countries.toPandas()
        jours_pd = weekday_sales.toPandas()
        for data, name in [
            (mensuel_pd, "ventes_mensuelles.csv"),
            (produits_pd, "top_produits.csv"),
            (pays_pd, "ventes_par_pays.csv"),
            (jours_pd, "ventes_par_jour.csv"),
        ]:
            data.to_csv(OUTPUT_DIR / name, index=False, encoding="utf-8")

        stats: dict[str, object] = {"lignes_analysees": int(total_rows)}
        for key, value in totals.items():
            stats[key] = float(value) if isinstance(value, float) else (int(value) if value is not None else None)
        stats["pays_avec_ventes"] = int(ventes.select("country").distinct().count())
        stats["premier_mois"] = mensuel_pd["mois"].min() if not mensuel_pd.empty else None
        stats["dernier_mois"] = mensuel_pd["mois"].max() if not mensuel_pd.empty else None
        (OUTPUT_DIR / "indicateurs.json").write_text(
            json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        creer_graphiques(mensuel_pd, produits_pd, pays_pd, jours_pd)
        LOG.info("Indicateurs calculés :\n%s", json.dumps(stats, ensure_ascii=False, indent=2))
        return stats
    finally:
        spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyse les ventes UCI ou un fichier personnel.")
    parser.add_argument(
        "--input", type=Path, default=None,
        help="chemin vers ton fichier de ventes en CSV ou XLSX (facultatif)",
    )
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    preparer_donnees(fichier_source=args.input)
    analyser_avec_spark()
    LOG.info("Terminé. Consultez le dossier outputs/ et le rapport.md.")


if __name__ == "__main__":
    main()
