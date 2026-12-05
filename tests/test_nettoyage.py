"""Tests du nettoyage Pandas : règles métier et calcul du montant de ligne."""

from __future__ import annotations

import pandas as pd
import pytest

from analyse_ventes import nettoyer_ventes


def ventes_brutes() -> pd.DataFrame:
    """Petit jeu de données imitant un export de ventes malien en FCFA."""
    lignes = [
        # Vente valide (mercredi).
        ("FA-2024-000001", "P1001", "Riz parfumé 5 kg", 2, "2024-01-03 10:00", 3500, 10001, "Bamako", "Bamako", "Mali"),
        # Deuxième ligne de la même facture.
        ("FA-2024-000001", "P1013", "Sucre 1 kg", 1, "2024-01-03 11:00", 750, 10001, "Bamako", "Bamako", "Mali"),
        # Vente valide à Sikasso (jeudi).
        ("FA-2024-000002", "P1001", "Riz parfumé 5 kg", 3, "2024-01-04 09:00", 3500, 10002, "Sikasso", "Sikasso", "Mali"),
        # Annulation : doit être exclue.
        ("C-2024-000003", "P1001", "Riz parfumé 5 kg", -2, "2024-01-05 09:00", 3500, 10001, "Bamako", "Bamako", "Mali"),
        # Quantité nulle : exclue.
        ("FA-2024-000004", "P1001", "Riz parfumé 5 kg", 0, "2024-01-06 09:00", 3500, 10001, "Bamako", "Bamako", "Mali"),
        # Prix nul : exclu.
        ("FA-2024-000005", "P1001", "Riz parfumé 5 kg", 2, "2024-01-07 09:00", 0, 10001, "Bamako", "Bamako", "Mali"),
        # Date manquante : exclue.
        ("FA-2024-000006", "P1001", "Riz parfumé 5 kg", 2, None, 3500, 10001, "Bamako", "Bamako", "Mali"),
        # Région manquante : exclue.
        ("FA-2024-000007", "P1001", "Riz parfumé 5 kg", 2, "2024-01-08 09:00", 3500, 10001, "Bamako", None, "Mali"),
        # Description manquante : conservée et remplacée.
        ("FA-2024-000008", "P1034", None, 1, "2024-01-09 09:00", 500, 10003, "Mopti", "Mopti", "Mali"),
        # Avoir : doit être exclu.
        ("AV-2024-000009", "P1001", "Riz parfumé 5 kg", -1, "2024-01-10 09:00", 3500, 10001, "Bamako", "Bamako", "Mali"),
        # Doublon exact de la première ligne : supprimé.
        ("FA-2024-000001", "P1001", "Riz parfumé 5 kg", 2, "2024-01-03 10:00", 3500, 10001, "Bamako", "Bamako", "Mali"),
    ]
    return pd.DataFrame(
        lignes,
        columns=[
            "facture", "code_produit", "description", "quantite", "date",
            "prix_unitaire", "client", "ville", "region", "pays",
        ],
    )


def test_regles_de_nettoyage_et_montants():
    propre, stats = nettoyer_ventes(ventes_brutes())

    assert stats["lignes_initiales"] == 11
    assert stats["doublons_exacts_initiaux"] == 1
    assert stats["lignes_apres_nettoyage"] == 4
    assert stats["annulations_exclues"] == 2
    assert stats["lignes_non_positives_exclues"] == 2

    # Les annulations, avoirs et lignes non positives sont absents.
    assert "C-2024-000003" not in set(propre["invoice_no"])
    assert "AV-2024-000009" not in set(propre["invoice_no"])
    assert (propre["quantity"] > 0).all()
    assert (propre["unit_price"] > 0).all()

    # La description manquante est remplacée.
    ligne_p1034 = propre.loc[propre["stock_code"] == "P1034"].iloc[0]
    assert ligne_p1034["description"] == "Description inconnue"

    # Le montant de ligne est bien quantité × prix.
    ligne_riz = propre.loc[
        (propre["invoice_no"] == "FA-2024-000001") & (propre["stock_code"] == "P1001")
    ].iloc[0]
    assert ligne_riz["line_total"] == pytest.approx(7000)

    # Le total des lignes vaut 7 000 + 750 + 10 500 + 500 = 18 750 FCFA.
    assert propre["line_total"].sum() == pytest.approx(18750)


def test_colonnes_manquantes_levent_une_erreur():
    df = pd.DataFrame({"facture": ["1"], "quantite": [1]})
    with pytest.raises(ValueError, match="Colonnes obligatoires introuvables"):
        nettoyer_ventes(df)


def test_dates_sont_converties_en_datetime():
    propre, _ = nettoyer_ventes(ventes_brutes())
    assert pd.api.types.is_datetime64_any_dtype(propre["invoice_date"])
    assert propre["invoice_date"].isna().sum() == 0


def test_les_lignes_sont_triees_par_date():
    propre, _ = nettoyer_ventes(ventes_brutes())
    dates = propre["invoice_date"].tolist()
    assert dates == sorted(dates)
