"""Tests du nettoyage Pandas : règles métier et calcul du montant de ligne."""

from __future__ import annotations

import pandas as pd
import pytest

from analyse_ventes import nettoyer_ventes


def ventes_brutes() -> pd.DataFrame:
    """Petit jeu de données imitant la structure du fichier UCI."""
    lignes = [
        # Vente valide.
        ("1001", "A1", "Chaise", 2, "2011-01-03 10:00", 10.0, 1.0, "United Kingdom"),
        # Deuxième vente valide (lundi).
        ("1001", "B2", "Table", 1, "2011-01-03 11:00", 30.0, 1.0, "United Kingdom"),
        # Vente valide en France, mardi.
        ("1002", "A1", "Chaise", 3, "2011-01-04 09:00", 10.0, 2.0, "France"),
        # Annulation : doit être exclue.
        ("C1003", "A1", "Chaise", -2, "2011-01-05 09:00", 10.0, 1.0, "United Kingdom"),
        # Quantité nulle : exclue.
        ("1004", "A1", "Chaise", 0, "2011-01-06 09:00", 10.0, 1.0, "United Kingdom"),
        # Prix nul : exclu.
        ("1005", "A1", "Chaise", 2, "2011-01-07 09:00", 0.0, 1.0, "United Kingdom"),
        # Date manquante : exclue.
        ("1006", "A1", "Chaise", 2, None, 10.0, 1.0, "United Kingdom"),
        # Pays manquant : exclu.
        ("1007", "A1", "Chaise", 2, "2011-01-08 09:00", 10.0, 1.0, None),
        # Description manquante : conservée et remplacée.
        ("1008", "C3", None, 1, "2011-01-09 09:00", 5.0, 3.0, "France"),
        # Doublon exact de la première ligne : supprimé.
        ("1001", "A1", "Chaise", 2, "2011-01-03 10:00", 10.0, 1.0, "United Kingdom"),
    ]
    return pd.DataFrame(
        lignes,
        columns=[
            "InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
            "UnitPrice", "CustomerID", "Country",
        ],
    )


def test_regles_de_nettoyage_et_montants():
    propre, stats = nettoyer_ventes(ventes_brutes())

    assert stats["lignes_initiales"] == 10
    assert stats["doublons_exacts_initiaux"] == 1
    assert stats["lignes_apres_nettoyage"] == 4

    # Les annulations et lignes non positives sont absentes.
    assert "C1003" not in set(propre["invoice_no"])
    assert (propre["quantity"] > 0).all()
    assert (propre["unit_price"] > 0).all()

    # La description manquante est remplacée.
    ligne_c3 = propre.loc[propre["stock_code"] == "C3"].iloc[0]
    assert ligne_c3["description"] == "Description inconnue"

    # Le montant de ligne est bien quantité × prix.
    ligne_chaise = propre.loc[
        (propre["invoice_no"] == "1001") & (propre["stock_code"] == "A1")
    ].iloc[0]
    assert ligne_chaise["line_total"] == pytest.approx(20.0)

    # Le total des lignes vaut 20 + 30 + 30 + 5 = 85.
    assert propre["line_total"].sum() == pytest.approx(85.0)


def test_colonnes_manquantes_levent_une_erreur():
    df = pd.DataFrame({"InvoiceNo": ["1"], "Quantity": [1]})
    with pytest.raises(ValueError, match="Colonnes inattendues"):
        nettoyer_ventes(df)


def test_dates_sont_converties_en_datetime():
    propre, _ = nettoyer_ventes(ventes_brutes())
    assert pd.api.types.is_datetime64_any_dtype(propre["invoice_date"])
    assert propre["invoice_date"].isna().sum() == 0


def test_les_lignes_sont_triees_par_date():
    propre, _ = nettoyer_ventes(ventes_brutes())
    dates = propre["invoice_date"].tolist()
    assert dates == sorted(dates)
