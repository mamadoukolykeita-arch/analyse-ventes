"""Tests d'intégration des agrégations PySpark et du tableau de bord."""

from __future__ import annotations

import json
from datetime import datetime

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
        ("FA-2024-000001", "P1001", "Riz parfumé 5 kg", 2, datetime(2024, 1, 3, 10), 3500.0, 10001.0, "Bamako", "Bamako", "Mali", 7000.0),
        ("FA-2024-000001", "P1013", "Sucre 1 kg", 1, datetime(2024, 1, 3, 11), 750.0, 10001.0, "Bamako", "Bamako", "Mali", 750.0),
        ("FA-2024-000002", "P1001", "Riz parfumé 5 kg", 3, datetime(2024, 1, 4, 9), 3500.0, 10002.0, "Sikasso", "Sikasso", "Mali", 10500.0),
        ("FA-2024-000003", "P1018", "Tissu bazin riche (mètre)", 1, datetime(2024, 2, 7, 9), 7500.0, 10003.0, "Ségou", "Ségou", "Mali", 7500.0),
        # Ligne de service (livraison) : dans le CA total, exclue du top produits.
        ("FA-2024-000003", "LIV001", "Frais de livraison", 1, datetime(2024, 2, 7, 10), 2000.0, 10003.0, "Ségou", "Ségou", "Mali", 2000.0),
    ]
    ventes = spark.createDataFrame(lignes, schema=SCHEMA_VENTES)
    return agreger_ventes(ventes)


def test_indicateurs_globaux(resultats):
    stats = resultats["stats"]
    assert stats["lignes_analysees"] == 5
    assert stats["chiffre_affaires_total"] == pytest.approx(27750.0)
    assert stats["nombre_factures"] == 3
    assert stats["nombre_clients_identifies"] == 3
    assert stats["nombre_produits"] == 3
    assert stats["lignes_produits"] == 4
    assert stats["chiffre_affaires_produits"] == pytest.approx(25750.0)
    assert stats["part_produits_pct"] == pytest.approx(92.79, abs=0.01)
    assert stats["quantites_vendues"] == 8
    assert stats["montant_moyen_ligne"] == pytest.approx(5550.0)
    assert stats["regions_avec_ventes"] == 3
    assert stats["villes_avec_ventes"] == 3
    assert stats["premier_mois"] == "2024-01"
    assert stats["dernier_mois"] == "2024-02"


def test_agregation_mensuelle(resultats):
    mensuel = resultats["mensuel"].set_index("mois")
    assert list(mensuel.index) == ["2024-01", "2024-02"]
    assert mensuel.loc["2024-01", "chiffre_affaires"] == pytest.approx(18250.0)
    assert mensuel.loc["2024-02", "chiffre_affaires"] == pytest.approx(9500.0)


def test_top_produits_regions_et_villes(resultats):
    produits = resultats["top_produits"]
    assert produits.iloc[0]["stock_code"] == "P1001"
    assert produits.iloc[0]["chiffre_affaires"] == pytest.approx(17500.0)
    assert "LIV001" not in set(produits["stock_code"])

    regions = resultats["top_regions"].set_index("region")["chiffre_affaires"]
    assert regions["Sikasso"] == pytest.approx(10500.0)
    assert regions["Ségou"] == pytest.approx(9500.0)
    assert regions["Bamako"] == pytest.approx(7750.0)

    villes = resultats["top_villes"].set_index("ville")["chiffre_affaires"]
    assert villes["Sikasso"] == pytest.approx(10500.0)
    assert villes["Ségou"] == pytest.approx(9500.0)
    assert villes["Bamako"] == pytest.approx(7750.0)


def test_jours_dans_le_bon_ordre(resultats):
    jours = resultats["jours"]
    assert list(jours["jour"]) == ["Mercredi", "Jeudi"]
    assert jours.iloc[0]["chiffre_affaires"] == pytest.approx(17250.0)
    assert jours.iloc[1]["chiffre_affaires"] == pytest.approx(10500.0)


def test_tableau_de_bord_genere(tmp_path, resultats):
    donnees = {
        "stats": resultats["stats"],
        "mensuel": resultats["mensuel"],
        "top_produits": resultats["top_produits"],
        "top_regions": resultats["top_regions"],
        "top_villes": resultats["top_villes"],
        "jours": resultats["jours"],
    }
    index = generer_dashboard(donnees, site_dir=tmp_path / "site")
    html = index.read_text(encoding="utf-8")
    assert "const D =" in html
    assert "Analyse des ventes au Mali" in html
    assert (tmp_path / "site" / "data" / "dashboard.json").exists()

    publie = json.loads(
        (tmp_path / "site" / "data" / "dashboard.json").read_text(encoding="utf-8")
    )
    assert publie["indicateurs"]["chiffre_affaires_total"] == pytest.approx(27750.0)
    assert len(publie["mensuel"]) == 2
    assert len(publie["villes"]) == 3


def test_jeu_vide_leve_une_erreur(spark):
    vide = spark.createDataFrame([], schema=SCHEMA_VENTES)
    with pytest.raises(ValueError, match="Aucune ligne"):
        agreger_ventes(vide)
