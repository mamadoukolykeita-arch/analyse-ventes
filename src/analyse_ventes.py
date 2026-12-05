"""Mini-projet Big Data : analyse des ventes simulées d’un distributeur malien.

Lancement principal depuis la racine du projet :

    python src/analyse_ventes.py

Le jeu de démonstration est **entièrement simulé** à des fins pédagogiques
(``data/ventes_mali_simulees.csv``). Le script peut aussi analyser un fichier
fourni par l’utilisateur (CSV, TSV ou Excel) avec ``--fichier``.

Pipeline :
1. génération ou lecture des données brutes ;
2. nettoyage avec Pandas et calcul du montant de ligne ;
3. agrégations avec PySpark en mode local ;
4. graphiques Matplotlib et tableau de bord web (PWA) ;
5. présentation orale PPTX.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Créer les graphiques sans fenêtre interactive.

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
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
SRC_DIR = ROOT / "src"
VENDOR_DIR = SRC_DIR / "vendor"

RAW_PATH = DATA_DIR / "ventes_mali_simulees.csv"
DEMO_PATH = DATA_DIR / "exemple_ventes.csv"
CLEAN_PATH = OUTPUT_DIR / "ventes_nettoyees.csv"

PUBLIC_URL = "https://mamadoukolykeita-arch.github.io/analyse-ventes/"
ENTREPRISE = "Sahel Distribution (entreprise fictive)"
DEVISE = "FCFA"
AVERTISSEMENT = (
    "Données entièrement simulées à des fins pédagogiques. "
    "« Sahel Distribution » est une entreprise fictive : les montants "
    "ne représentent aucune activité réelle au Mali."
)
SERVICES = ("LIV001", "FRA001")

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
LOG = logging.getLogger("analyse_ventes")

# Schéma de la table propre lue par Spark. Il correspond exactement aux
# colonnes écrites par ``nettoyer_ventes``.
SCHEMA_VENTES = StructType(
    [
        StructField("invoice_no", StringType(), True),
        StructField("stock_code", StringType(), True),
        StructField("description", StringType(), True),
        StructField("quantity", LongType(), True),
        StructField("invoice_date", TimestampType(), True),
        StructField("unit_price", DoubleType(), True),
        StructField("customer_id", DoubleType(), True),
        StructField("city", StringType(), True),
        StructField("region", StringType(), True),
        StructField("country", StringType(), True),
        StructField("line_total", DoubleType(), True),
    ]
)

# Alias acceptés en entrée : français, anglais et variantes courantes.
ALIASES = {
    "facture": "invoice_no",
    "invoice": "invoice_no",
    "invoice_no": "invoice_no",
    "invoice_number": "invoice_no",
    "numero_facture": "invoice_no",
    "no_facture": "invoice_no",
    "code_produit": "stock_code",
    "produit": "stock_code",
    "stock_code": "stock_code",
    "code": "stock_code",
    "reference": "stock_code",
    "description": "description",
    "designation": "description",
    "libelle": "description",
    "quantite": "quantity",
    "quantity": "quantity",
    "qte": "quantity",
    "date": "invoice_date",
    "invoice_date": "invoice_date",
    "date_facture": "invoice_date",
    "prix_unitaire": "unit_price",
    "prix": "unit_price",
    "unit_price": "unit_price",
    "price": "unit_price",
    "client": "customer_id",
    "customer_id": "customer_id",
    "customerid": "customer_id",
    "ville": "city",
    "city": "city",
    "region": "region",
    "pays": "country",
    "country": "country",
}

COLONNES_PROPRES = [
    "invoice_no",
    "stock_code",
    "description",
    "quantity",
    "invoice_date",
    "unit_price",
    "customer_id",
    "city",
    "region",
    "country",
    "line_total",
]


def _normaliser_entete(nom: object) -> str:
    """Transforme un en-tête lisible en identifiant simple sans accent."""
    texte = unicodedata.normalize("NFKD", str(nom))
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    texte = texte.strip().lower()
    texte = "".join(c if c.isalnum() else "_" for c in texte)
    return "_".join(part for part in texte.split("_") if part)


def _fmt_int(value: object) -> str:
    try:
        return f"{int(value):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—"


def _convertir_dates(serie: pd.Series) -> pd.Series:
    """Convertit les dates ISO (2024-01-31) ou françaises (31/01/2024)."""
    texte = serie.astype("string").str.strip()
    dates = pd.to_datetime(texte, errors="coerce", format="ISO8601")
    reste = dates.isna() & texte.notna() & (texte != "")
    if reste.any():
        dates.loc[reste] = pd.to_datetime(
            texte[reste], errors="coerce", dayfirst=True
        )
    return dates


def nettoyer_ventes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Nettoie un export de ventes et calcule le montant de chaque ligne.

    Règles appliquées :
    - colonnes obligatoires : facture, produit, date, quantité, prix, région ;
    - description manquante remplacée par « Description inconnue » ;
    - doublons exacts supprimés ;
    - avoirs (``AV``) et annulations (``C``) exclus ;
    - quantités et prix non positifs exclus ;
    - montant de ligne = quantité × prix unitaire.
    """
    df = df.copy()
    df.columns = [_normaliser_entete(col) for col in df.columns]
    df = df.rename(columns={c: ALIASES[c] for c in df.columns if c in ALIASES})

    obligatoires = [
        "invoice_no",
        "stock_code",
        "invoice_date",
        "quantity",
        "unit_price",
        "region",
    ]
    manquantes = [c for c in obligatoires if c not in df.columns]
    if manquantes:
        raise ValueError(
            "Colonnes obligatoires introuvables : " + ", ".join(manquantes)
        )

    if "description" not in df.columns:
        df["description"] = None
    if "customer_id" not in df.columns:
        df["customer_id"] = None
    if "city" not in df.columns:
        df["city"] = None
    if "country" not in df.columns:
        df["country"] = "Mali"

    stats: dict[str, object] = {
        "lignes_initiales": int(len(df)),
        "cellules_manquantes_initiales": int(df.isna().sum().sum()),
        "doublons_exacts_initiaux": int(df.duplicated().sum()),
    }

    df["invoice_date"] = _convertir_dates(df["invoice_date"])
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["invoice_no"] = df["invoice_no"].astype("string").str.strip()
    df["stock_code"] = df["stock_code"].astype("string").str.strip()
    df["region"] = df["region"].astype("string").str.strip()
    df["city"] = df["city"].astype("string").str.strip()
    df["country"] = df["country"].astype("string").str.strip().fillna("Mali")
    df.loc[df["country"] == "", "country"] = "Mali"

    avant = len(df)
    df = df.dropna(
        subset=[
            "invoice_no",
            "stock_code",
            "invoice_date",
            "quantity",
            "unit_price",
            "region",
            "city",
        ]
    )
    df = df[(df["region"] != "") & (df["city"] != "")]
    stats["lignes_supprimees_valeurs_manquantes"] = int(avant - len(df))

    avant = len(df)
    df = df.drop_duplicates()
    stats["doublons_exacts_supprimes"] = int(avant - len(df))

    df["description"] = (
        df["description"]
        .fillna("Description inconnue")
        .astype(str)
        .str.strip()
        .replace("", "Description inconnue")
    )

    # Avoirs (AV) et annulations (C) : jamais des ventes positives.
    prefixe = df["invoice_no"].str.upper()
    annulations = prefixe.str.startswith("C", na=False) | prefixe.str.startswith(
        "AV", na=False
    )
    stats["annulations_exclues"] = int(annulations.sum())
    df = df[~annulations]

    non_positives = (df["quantity"] <= 0) | (df["unit_price"] <= 0)
    stats["lignes_non_positives_exclues"] = int(non_positives.sum())
    df = df[~non_positives]

    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)
    df = df.sort_values("invoice_date").reset_index(drop=True)

    stats["lignes_apres_nettoyage"] = int(len(df))
    stats["part_conservee_pct"] = (
        round(100 * len(df) / stats["lignes_initiales"], 1)
        if stats["lignes_initiales"]
        else 0.0
    )

    return df[COLONNES_PROPRES], stats


def generer_jeu_simule(force: bool = False) -> Path:
    """Génère le jeu Mali simulé si nécessaire et renvoie son chemin."""
    if RAW_PATH.exists() and not force:
        LOG.info("Jeu de données simulé disponible : %s", RAW_PATH)
        return RAW_PATH

    from generer_donnees_mali import generer_jeu_donnees

    LOG.info("Génération du jeu de données simulé au Mali…")
    return generer_jeu_donnees(force=True)


def preparer_donnees(
    source: Path | None = None,
    demo: bool = False,
    force: bool = False,
) -> dict[str, object]:
    """Lit une source, nettoie les ventes et écrit le CSV propre."""
    if source is None:
        source = DEMO_PATH if demo else generer_jeu_simule(force=force)
    source = Path(source)
    if not source.exists():
        raise FileNotFoundError(f"Fichier source introuvable : {source}")

    LOG.info("Lecture du fichier source avec Pandas : %s", source.name)
    suffixe = source.suffix.lower()
    if suffixe in {".xlsx", ".xls"}:
        df = pd.read_excel(source, engine="openpyxl")
    elif suffixe == ".tsv":
        df = pd.read_csv(source, sep="\t")
    else:
        df = pd.read_csv(source)

    propre, stats = nettoyer_ventes(df)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    propre.to_csv(CLEAN_PATH, index=False, encoding="utf-8")
    (OUTPUT_DIR / "bilan_nettoyage.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOG.info("Lignes conservées après nettoyage : %s", _fmt_int(len(propre)))
    LOG.info("CSV propre enregistré : %s", CLEAN_PATH)
    return stats


def creer_session_spark() -> SparkSession:
    """Crée une session Spark locale, silencieuse et en UTC."""
    # Spark doit utiliser le même interpréteur Python que le pilote, sinon les
    # workers peuvent choisir un autre Python installé sur la machine.
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    spark = (
        SparkSession.builder.appName("AnalyseVentesMali")
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
        .config("spark.pyspark.python", sys.executable)
        .config("spark.pyspark.driver.python", sys.executable)
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def _arrondi(valeur: object) -> float:
    return round(float(valeur), 2) if valeur is not None else 0.0


def agreger_ventes(ventes: DataFrame) -> dict[str, object]:
    """Agrège les ventes avec PySpark et renvoie stats + tableaux."""
    if ventes.limit(1).count() == 0:
        raise ValueError("Aucune ligne à agréger : vérifiez le fichier source.")

    ventes = ventes.cache()
    lignes_analysees = ventes.count()

    totaux = ventes.agg(
        F.round(F.sum("line_total"), 2).alias("chiffre_affaires_total"),
        F.countDistinct("invoice_no").alias("nombre_factures"),
        F.countDistinct("customer_id").alias("nombre_clients_identifies"),
        F.round(F.avg("line_total"), 2).alias("montant_moyen_ligne"),
        F.sum("quantity").alias("quantites_vendues"),
    ).first().asDict()

    # Le top produits exclut les lignes de service, mais le CA total les garde.
    ventes_produits = ventes.filter(~F.col("stock_code").isin(*SERVICES))
    produits_agg = ventes_produits.agg(
        F.countDistinct("stock_code").alias("nombre_produits"),
        F.count(F.lit(1)).alias("lignes_produits"),
        F.round(F.sum("line_total"), 2).alias("chiffre_affaires_produits"),
    ).first().asDict()

    total_ca = _arrondi(totaux["chiffre_affaires_total"])
    ca_produits = _arrondi(produits_agg["chiffre_affaires_produits"])
    part_produits = round(100 * ca_produits / total_ca, 2) if total_ca else 0.0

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

    top_regions = (
        ventes.groupBy("region")
        .agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        )
        .orderBy(F.desc("chiffre_affaires"))
        .limit(10)
        .toPandas()
    )

    top_villes = (
        ventes.groupBy("city")
        .agg(
            F.round(F.sum("line_total"), 2).alias("chiffre_affaires"),
            F.countDistinct("invoice_no").alias("factures"),
        )
        .withColumnRenamed("city", "ville")
        .orderBy(F.desc("chiffre_affaires"))
        .limit(10)
        .toPandas()
    )

    ordre_jours = F.array(
        F.lit("Lundi"),
        F.lit("Mardi"),
        F.lit("Mercredi"),
        F.lit("Jeudi"),
        F.lit("Vendredi"),
        F.lit("Samedi"),
        F.lit("Dimanche"),
    )
    jours = (
        ventes.withColumn("jour_num", F.dayofweek("invoice_date"))
        # Spark : dimanche = 1. On veut lundi = 1 … dimanche = 7.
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

    stats: dict[str, object] = {
        "lignes_analysees": int(lignes_analysees),
        "chiffre_affaires_total": total_ca,
        "nombre_factures": int(totaux["nombre_factures"]),
        "nombre_clients_identifies": int(totaux["nombre_clients_identifies"]),
        "montant_moyen_ligne": _arrondi(totaux["montant_moyen_ligne"]),
        "quantites_vendues": int(totaux["quantites_vendues"] or 0),
        "nombre_produits": int(produits_agg["nombre_produits"]),
        "lignes_produits": int(produits_agg["lignes_produits"]),
        "chiffre_affaires_produits": ca_produits,
        "part_produits_pct": part_produits,
        "regions_avec_ventes": int(ventes.select("region").distinct().count()),
        "villes_avec_ventes": int(ventes.select("city").distinct().count()),
        "premier_mois": str(mensuel["mois"].min()) if not mensuel.empty else None,
        "dernier_mois": str(mensuel["mois"].max()) if not mensuel.empty else None,
    }

    return {
        "stats": stats,
        "mensuel": mensuel,
        "top_produits": top_produits,
        "top_regions": top_regions,
        "top_villes": top_villes,
        "jours": jours,
    }


def _formater_millions(valeur: float, _position: object = None) -> str:
    if abs(valeur) >= 1_000_000:
        return f"{valeur / 1_000_000:.0f} M"
    if abs(valeur) >= 1_000:
        return f"{valeur / 1_000:.0f} k"
    return f"{valeur:.0f}"


def creer_graphiques(
    stats: dict[str, object],
    mensuel: pd.DataFrame,
    produits: pd.DataFrame,
    regions: pd.DataFrame,
    villes: pd.DataFrame,
    jours: pd.DataFrame,
) -> None:
    """Crée les cinq graphiques Matplotlib de l’analyse."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    fmt = FuncFormatter(_formater_millions)

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(mensuel["mois"], mensuel["chiffre_affaires"], marker="o", color="#126B4A")
    ax.fill_between(
        range(len(mensuel)), mensuel["chiffre_affaires"], color="#16A085", alpha=0.12
    )
    ax.set(
        title="Chiffre d’affaires par mois — Mali (FCFA)",
        xlabel="Mois",
        ylabel="Montant (FCFA)",
    )
    ax.yaxis.set_major_formatter(fmt)
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_chiffre_affaires_mensuel.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = produits.sort_values("chiffre_affaires")
    ax.barh(ordered["description"], ordered["chiffre_affaires"], color="#16A085")
    ax.set(
        title="10 produits au chiffre d’affaires le plus élevé (FCFA)",
        xlabel="Montant (FCFA)",
    )
    ax.xaxis.set_major_formatter(fmt)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_top_produits.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = regions.sort_values("chiffre_affaires")
    ax.barh(ordered["region"], ordered["chiffre_affaires"], color="#D9A520")
    ax.set(
        title="Chiffre d’affaires par région du Mali (FCFA)",
        xlabel="Montant (FCFA)",
    )
    ax.xaxis.set_major_formatter(fmt)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_ventes_par_region.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(jours["jour"], jours["chiffre_affaires"], color="#7D6BB0")
    ax.set(
        title="Chiffre d’affaires selon le jour de la semaine (FCFA)",
        xlabel="Jour",
        ylabel="Montant (FCFA)",
    )
    ax.yaxis.set_major_formatter(fmt)
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "04_ventes_par_jour.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = villes.sort_values("chiffre_affaires")
    ax.barh(ordered["ville"], ordered["chiffre_affaires"], color="#C1272D")
    ax.set(
        title="Chiffre d’affaires par ville du Mali (FCFA)",
        xlabel="Montant (FCFA)",
    )
    ax.xaxis.set_major_formatter(fmt)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "05_ventes_par_ville.png", dpi=160)
    plt.close(fig)

    LOG.info("Cinq graphiques enregistrés dans outputs/.")


def _valeur_json(valeur: object) -> object:
    """Convertit une valeur pandas/numpy en valeur JSON stricte."""
    if valeur is None:
        return None
    try:
        if pd.isna(valeur):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(valeur, "item"):
        try:
            return valeur.item()
        except (AttributeError, ValueError):
            pass
    return valeur


def _records(df: pd.DataFrame) -> list[dict[str, object]]:
    sortie: list[dict[str, object]] = []
    for ligne in df.to_dict(orient="records"):
        sortie.append({cle: _valeur_json(valeur) for cle, valeur in ligne.items()})
    return sortie


def construire_donnees_dashboard(
    resultats: dict[str, object],
    stats_nettoyage: dict[str, object] | None = None,
) -> dict[str, object]:
    """Assemble l’objet JSON consommé par l’application web."""
    stats = dict(stats_nettoyage or {})
    stats.update(resultats.get("stats", {}))
    return {
        "genere_le": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"),
        "devise": DEVISE,
        "geo_label": "Régions du Mali",
        "donnees_simulees": True,
        "source_libelle": ENTREPRISE,
        "avertissement": AVERTISSEMENT,
        "note_partiel": "",
        "indicateurs": stats,
        "mensuel": _records(resultats["mensuel"]),
        "produits": _records(resultats["top_produits"]),
        "regions": _records(resultats["top_regions"]),
        "villes": _records(resultats["top_villes"]),
        "jours": _records(resultats["jours"]),
    }


def generer_dashboard(
    donnees: dict[str, object],
    site_dir: Path | None = None,
) -> Path:
    """Écrit ``index.html`` et ``data/dashboard.json`` dans le site."""
    site = Path(site_dir) if site_dir is not None else SITE_DIR
    (site / "data").mkdir(parents=True, exist_ok=True)

    if "indicateurs" in donnees:
        payload = dict(donnees)
    else:
        payload = construire_donnees_dashboard(
            {
                "stats": donnees.get("stats", {}),
                "mensuel": donnees.get("mensuel"),
                "top_produits": donnees.get("top_produits"),
                "top_regions": donnees.get("top_regions"),
                "top_villes": donnees.get("top_villes"),
                "jours": donnees.get("jours"),
            }
        )

    (site / "data" / "dashboard.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    template = (SRC_DIR / "dashboard_template.html").read_text(encoding="utf-8")
    json_js = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("/*__DONNEES__*/", f"const D = {json_js};")
    index = site / "index.html"
    index.write_text(html, encoding="utf-8")
    return index


def _version_hors_ligne(index: Path, destination: Path) -> None:
    """Construit un fichier HTML autonome avec les bibliothèques intégrées."""
    html = index.read_text(encoding="utf-8")
    if "<base " not in html:
        html = html.replace("<head>", f'<head>\n<base href="{PUBLIC_URL}">', 1)

    for nom in ("plotly.min.js", "papaparse.min.js", "xlsx.full.min.js"):
        chemin = VENDOR_DIR / nom
        if not chemin.exists():
            chemin = SITE_DIR / "assets" / nom
        if not chemin.exists():
            continue
        contenu = chemin.read_text(encoding="utf-8", errors="replace")
        balise = f'<script src="assets/{nom}"></script>'
        if balise in html:
            html = html.replace(
                balise, f"<script>\n{contenu}\n</script>", 1
            )

    destination.write_text(html, encoding="utf-8")


def _creer_zip(site: Path, destination: Path) -> None:
    """Compresse le site en excluant l’archive elle-même et le fichier géant."""
    temporaire = destination.with_suffix(".tmp")
    with zipfile.ZipFile(temporaire, "w", zipfile.ZIP_DEFLATED) as archive:
        for chemin in sorted(site.rglob("*")):
            if chemin.is_dir():
                continue
            if chemin == destination or chemin == temporaire:
                continue
            if chemin.name == "application_hors_ligne.html":
                continue
            archive.write(chemin, chemin.relative_to(site))
    temporaire.replace(destination)


def generer_rapport(
    stats: dict[str, object],
    resultats: dict[str, object],
) -> Path:
    """Écrit ``rapport.md`` à partir des résultats du lancement."""
    mensuel: pd.DataFrame = resultats["mensuel"]
    produits: pd.DataFrame = resultats["top_produits"]
    regions: pd.DataFrame = resultats["top_regions"]
    villes: pd.DataFrame = resultats["top_villes"]
    jours: pd.DataFrame = resultats["jours"]

    def fcfa(valeur: object) -> str:
        try:
            return f"{float(valeur):,.0f}".replace(",", " ")
        except (TypeError, ValueError):
            return "—"

    def pct(valeur: object) -> str:
        try:
            return f"{float(valeur):.1f}".replace(".", ",")
        except (TypeError, ValueError):
            return "—"

    pic = mensuel.loc[mensuel["chiffre_affaires"].idxmax()]
    creux = mensuel.loc[mensuel["chiffre_affaires"].idxmin()]
    top_produit = produits.iloc[0]
    top_region = regions.iloc[0]
    top_ville = villes.iloc[0]
    top_jour = jours.loc[jours["chiffre_affaires"].idxmax()]
    part_region = 100 * float(top_region["chiffre_affaires"]) / float(
        regions["chiffre_affaires"].sum()
    )
    part_ville = 100 * float(top_ville["chiffre_affaires"]) / float(
        villes["chiffre_affaires"].sum()
    )

    contenu = f"""# Rapport — Analyse des ventes au Mali

> Résultats générés automatiquement le {datetime.now(timezone.utc).strftime('%d/%m/%Y à %H:%M UTC')}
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
**{stats.get('premier_mois', '—')}** au **{stats.get('dernier_mois', '—')}**. Le chiffre
d’affaires total retenu est de **{fcfa(stats.get('chiffre_affaires_total'))} FCFA**
pour **{_fmt_int(stats.get('lignes_analysees'))} lignes** nettoyées.

## 1. Problématique et objectifs

La question étudiée est : **comment les ventes d’un distributeur malien
évoluent-elles dans le temps et comment se répartissent-elles selon les
produits, les régions, les villes et les jours de la semaine ?**

Les objectifs sont de préparer les transactions, de calculer des indicateurs
avec PySpark, de visualiser les principaux regroupements et d’en tirer des
recommandations prudentes, adaptées au contexte malien.

## 2. Source et description des données

Le jeu de données est simulé par `src/generer_donnees_mali.py`. Il contient
{_fmt_int(stats.get('lignes_initiales'))} lignes brutes, réparties sur
{_fmt_int(stats.get('nombre_factures'))} factures environ, dans les
{_fmt_int(stats.get('regions_avec_ventes'))} régions du Mali retenues. Les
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
| Lignes au départ | {_fmt_int(stats.get('lignes_initiales'))} |
| Cellules manquantes au départ | {_fmt_int(stats.get('cellules_manquantes_initiales'))} |
| Doublons exacts détectés | {_fmt_int(stats.get('doublons_exacts_initiaux'))} |
| Lignes après nettoyage | {_fmt_int(stats.get('lignes_apres_nettoyage'))} |
| Taux de conservation | {pct(stats.get('part_conservee_pct'))} % |

Les ventes analysées excluent les avoirs, les annulations et les lignes à
quantité ou prix nul/négatif. Les clients dont l’identifiant manque sont
conservés : le chiffre d’affaires reste calculable même lorsque l’identité du
client n’est pas connue.

## 5. Résultats et graphiques

### 5.1 Évolution mensuelle

![Chiffre d’affaires par mois](docs/assets/01_chiffre_affaires_mensuel.png)

Le mois au chiffre d’affaires le plus élevé est **{pic['mois']}** avec
**{fcfa(pic['chiffre_affaires'])} FCFA**. Le mois le plus faible est
**{creux['mois']}** avec **{fcfa(creux['chiffre_affaires'])} FCFA**.
Ces variations reflètent les hypothèses de saisonnalité du générateur
(Ramadan, Tabaski, fêtes, saison des pluies) : elles ne décrivent pas la réalité
du marché malien.

### 5.2 Produits

![Top produits](docs/assets/02_top_produits.png)

Le produit en tête selon le chiffre d’affaires est
**{top_produit['description']}** (code {top_produit['stock_code']}) avec
**{fcfa(top_produit['chiffre_affaires'])} FCFA**. Ce classement mesure le
chiffre d’affaires total, pas la marge ni la popularité seule. Les lignes de
service (`LIV001` frais de livraison, `FRA001` frais de dossier) sont exclues du
top produits, mais restent comptées dans le chiffre d’affaires total.

### 5.3 Régions

![Ventes par région](docs/assets/03_ventes_par_region.png)

La région au chiffre d’affaires le plus élevé est **{top_region['region']}**
avec **{fcfa(top_region['chiffre_affaires'])} FCFA**, soit
{pct(part_region)} % du top 10 des régions. Cette observation décrit le jeu de
données simulé uniquement ; elle ne reflète pas les ventes réelles des régions du
Mali.

### 5.4 Villes

![Ventes par ville](docs/assets/05_ventes_par_ville.png)

La ville au chiffre d’affaires le plus élevé est **{top_ville['ville']}**
avec **{fcfa(top_ville['chiffre_affaires'])} FCFA**, soit
{pct(part_ville)} % du top 10 des villes. Les villes proviennent des régions du
Mali retenues par le générateur (Bamako, Sikasso, Ségou, Mopti, Kayes, Gao,
Tombouctou, Kidal, Ménaka, Koulikoro). Là encore, il s’agit du jeu simulé et non
d’une observation du marché malien.

### 5.5 Jour de la semaine

![Ventes par jour](docs/assets/04_ventes_par_jour.png)

Le chiffre d’affaires le plus élevé apparaît le **{top_jour['jour']}** avec
**{fcfa(top_jour['chiffre_affaires'])} FCFA**. Une analyse complémentaire
pourrait comparer le nombre de factures et le panier moyen par jour.

## 6. Indicateurs principaux

| Indicateur | Valeur |
|---|---:|
| Lignes analysées | {_fmt_int(stats.get('lignes_analysees'))} |
| Chiffre d’affaires total (FCFA) | {fcfa(stats.get('chiffre_affaires_total'))} |
| Factures distinctes | {_fmt_int(stats.get('nombre_factures'))} |
| Clients identifiés | {_fmt_int(stats.get('nombre_clients_identifies'))} |
| Produits distincts | {_fmt_int(stats.get('nombre_produits'))} |
| Lignes de produits | {_fmt_int(stats.get('lignes_produits'))} |
| CA des produits (FCFA) | {fcfa(stats.get('chiffre_affaires_produits'))} |
| Part des produits dans le CA | {pct(stats.get('part_produits_pct'))} % |
| Quantités vendues | {_fmt_int(stats.get('quantites_vendues'))} |
| Montant moyen d’une ligne (FCFA) | {fcfa(stats.get('montant_moyen_ligne'))} |
| Régions avec des ventes | {_fmt_int(stats.get('regions_avec_ventes'))} |
| Villes avec des ventes | {_fmt_int(stats.get('villes_avec_ventes'))} |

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
"""
    chemin = ROOT / "rapport.md"
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


def publier_site(
    resultats: dict[str, object],
    stats_nettoyage: dict[str, object] | None = None,
    source: Path | None = None,
) -> Path:
    """Génère le tableau de bord et copie les ressources dans ``docs/``."""
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    assets = SITE_DIR / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    payload = construire_donnees_dashboard(resultats, stats_nettoyage)
    index = generer_dashboard(payload, site_dir=SITE_DIR)

    for nom in [
        "01_chiffre_affaires_mensuel.png",
        "02_top_produits.png",
        "03_ventes_par_region.png",
        "04_ventes_par_jour.png",
        "05_ventes_par_ville.png",
        "ventes_mensuelles.csv",
        "top_produits.csv",
        "ventes_par_region.csv",
        "ventes_par_ville.csv",
        "ventes_par_jour.csv",
    ]:
        origine = OUTPUT_DIR / nom
        if origine.exists():
            shutil.copy2(origine, assets / nom)

    for nom in ("manifest.webmanifest", "sw.js"):
        origine = SRC_DIR / nom
        if origine.exists():
            shutil.copy2(origine, SITE_DIR / nom)

    for nom in ("plotly.min.js", "papaparse.min.js", "xlsx.full.min.js"):
        origine = VENDOR_DIR / nom
        if not origine.exists():
            origine = assets / nom
        if origine.exists() and origine.resolve() != (assets / nom).resolve():
            shutil.copy2(origine, assets / nom)

    try:
        from generer_icones import generer_icones

        generer_icones(assets)
    except Exception as exc:  # pragma: no cover - dépend de Pillow
        LOG.warning("Icônes non régénérées : %s", exc)

    # Exemple de fichier à importer : un extrait du jeu réellement analysé.
    if source is not None and Path(source).exists():
        try:
            extrait = pd.read_csv(source, nrows=2500)
            extrait.to_csv(assets / "donnees_exemple.csv", index=False, encoding="utf-8")
            extrait.to_csv(DEMO_PATH, index=False, encoding="utf-8")
        except Exception as exc:  # pragma: no cover - source exotique
            LOG.warning("Exemple CSV non régénéré : %s", exc)
    elif CLEAN_PATH.exists():
        extrait = pd.read_csv(CLEAN_PATH, nrows=2500)
        extrait.to_csv(assets / "donnees_exemple.csv", index=False, encoding="utf-8")
        extrait.to_csv(DEMO_PATH, index=False, encoding="utf-8")

    _version_hors_ligne(index, assets / "application_hors_ligne.html")
    _creer_zip(SITE_DIR, assets / "application_analyse_ventes.zip")
    LOG.info("Site publié dans %s", SITE_DIR)
    return index


def analyser_avec_spark(
    stats_nettoyage: dict[str, object] | None = None,
    source: Path | None = None,
) -> dict[str, object]:
    """Charge le CSV propre, agrège avec Spark, écrit et publie les résultats."""
    spark = creer_session_spark()
    try:
        ventes = (
            spark.read.option("header", True)
            .option("inferSchema", False)
            .schema(SCHEMA_VENTES)
            .csv(str(CLEAN_PATH))
        )
        ventes = ventes.filter(F.col("invoice_date").isNotNull())
        resultats = agreger_ventes(ventes)
    finally:
        spark.stop()

    stats = dict(stats_nettoyage or {})
    stats.update(resultats["stats"])
    (OUTPUT_DIR / "indicateurs.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    resultats["mensuel"].to_csv(
        OUTPUT_DIR / "ventes_mensuelles.csv", index=False, encoding="utf-8"
    )
    resultats["top_produits"].to_csv(
        OUTPUT_DIR / "top_produits.csv", index=False, encoding="utf-8"
    )
    resultats["top_regions"].to_csv(
        OUTPUT_DIR / "ventes_par_region.csv", index=False, encoding="utf-8"
    )
    resultats["top_villes"].to_csv(
        OUTPUT_DIR / "ventes_par_ville.csv", index=False, encoding="utf-8"
    )
    resultats["jours"].to_csv(
        OUTPUT_DIR / "ventes_par_jour.csv", index=False, encoding="utf-8"
    )

    creer_graphiques(
        stats,
        resultats["mensuel"],
        resultats["top_produits"],
        resultats["top_regions"],
        resultats["top_villes"],
        resultats["jours"],
    )
    LOG.info("Indicateurs calculés :\n%s", json.dumps(stats, ensure_ascii=False, indent=2))

    generer_rapport(stats, resultats)
    LOG.info("Rapport généré : %s", ROOT / "rapport.md")

    publier_site(resultats, stats_nettoyage=stats_nettoyage, source=source)
    return resultats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyse des ventes au Mali (données simulées, FCFA)."
    )
    parser.add_argument(
        "--fichier",
        type=Path,
        help="CSV, TSV ou Excel à analyser à la place du jeu simulé.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="utilise le petit fichier data/exemple_ventes.csv.",
    )
    parser.add_argument(
        "--force-donnees",
        action="store_true",
        help="régénère le jeu simulé même s’il existe déjà.",
    )
    parser.add_argument(
        "--sans-presentation",
        action="store_true",
        help="ne régénère pas la présentation PPTX.",
    )
    args = parser.parse_args(argv)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    source = args.fichier
    if source is None and not args.demo:
        source = generer_jeu_simule(force=args.force_donnees)
    bilan = preparer_donnees(source=source, demo=args.demo)

    resultats = analyser_avec_spark(stats_nettoyage=bilan, source=source)

    if not args.sans_presentation:
        try:
            from generer_presentation import generer_presentation

            presentation = generer_presentation()
            LOG.info("Présentation générée : %s", presentation)
        except Exception as exc:  # pragma: no cover - dépend de python-pptx
            LOG.warning("Présentation non générée : %s", exc)

    LOG.info("Terminé. Consultez outputs/ et le site docs/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
