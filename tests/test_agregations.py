"""Tests d'intégration des agrégations PySpark et du tableau de bord."""

from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import pytest

from analyse_ventes import SCHEMA_VENTES, agreger_ventes, creer_session_spark, generer_dashboard


@pytest.fixture(scope="module")
def spark():
    session = creer_session_spark()
    yield session
    session.stop()


@pytest.fixture(scope="module")
def resultats(spark):
    lignes = [
        ("1001", "85001", "Chaise", 2, datetime(2011, 1, 3, 10), 10.0, 1.0, "United Kingdom", 20.0),
        ("1001", "85002", "Table", 1, datetime(2011, 1, 3, 11), 30.0, 1.0, "United Kingdom", 30.0),
        ("1002", "85001", "Chaise", 3, datetime(2011, 1, 4, 9), 10.0, 2.0, "France", 30.0),
        ("1003", "85003", "Lampe", 1, datetime(2011, 2, 7, 9), 15.0, 3.0, "France", 15.0),
        # Ligne non produit (port) : dans le CA total, exclue du top produits.
        ("1003", "DOT", "Port", 1, datetime(2011, 2, 7, 10), 5.0, 3.0, "France", 5.0),
    ]
    ventes = spark.createDataFrame(lignes, schema=SCHEMA_VENTES)
    return agreger_ventes(ventes)


def test_indicateurs_globaux(resultats):
    stats = resultats["stats"]
    assert stats["lignes_analysees"] == 5
    assert stats["chiffre_affaires_total"] == pytest.approx(100.0)
    assert stats["nombre_factures"] == 3
    assert stats["nombre_clients_identifies"] == 3
    assert stats["nombre_produits"] == 3
    assert stats["lignes_produits"] == 4
    assert stats["chiffre_affaires_produits"] == pytest.approx(95.0)
    assert stats["part_produits_pct"] == pytest.approx(95.0)
    assert stats["quantites_vendues"] == 8
    assert stats["montant_moyen_ligne"] == pytest.approx(20.0)
    assert stats["pays_avec_ventes"] == 2
    assert stats["premier_mois"] == "2011-01"
    assert stats["dernier_mois"] == "2011-02"


def test_agregation_mensuelle(resultats):
    mensuel = resultats["mensuel"].set_index("mois")
    assert list(mensuel.index) == ["2011-01", "2011-02"]
    assert mensuel.loc["2011-01", "chiffre_affaires"] == pytest.approx(80.0)
    assert mensuel.loc["2011-02", "chiffre_affaires"] == pytest.approx(20.0)


def test_top_produits_et_pays(resultats):
    produits = resultats["top_produits"]
    assert produits.iloc[0]["stock_code"] == "85001"
    assert produits.iloc[0]["chiffre_affaires"] == pytest.approx(50.0)
    assert "DOT" not in set(produits["stock_code"])

    pays = resultats["top_pays"].set_index("country")["chiffre_affaires"]
    assert pays["United Kingdom"] == pytest.approx(50.0)
    assert pays["France"] == pytest.approx(50.0)


def test_jours_dans_le_bon_ordre(resultats):
    jours = resultats["jours"]
    assert list(jours["jour"]) == ["Lundi", "Mardi"]
    assert jours.iloc[0]["chiffre_affaires"] == pytest.approx(70.0)
    assert jours.iloc[1]["chiffre_affaires"] == pytest.approx(30.0)


def test_tableau_de_bord_genere(tmp_path, resultats):
    donnees = {
        "stats": resultats["stats"],
        "mensuel": resultats["mensuel"],
        "top_produits": resultats["top_produits"],
        "top_pays": resultats["top_pays"],
        "jours": resultats["jours"],
    }
    index = generer_dashboard(donnees, site_dir=tmp_path / "site")
    html = index.read_text(encoding="utf-8")
    assert "const D =" in html
    assert "Analyse des ventes en ligne" in html
    assert (tmp_path / "site" / "data" / "dashboard.json").exists()

    publie = json.loads(
        (tmp_path / "site" / "data" / "dashboard.json").read_text(encoding="utf-8")
    )
    assert publie["indicateurs"]["chiffre_affaires_total"] == pytest.approx(100.0)
    assert len(publie["mensuel"]) == 2


def test_jeu_vide_leve_une_erreur(spark):
    vide = spark.createDataFrame([], schema=SCHEMA_VENTES)
    with pytest.raises(ValueError, match="Aucune ligne"):
        agreger_ventes(vide)
