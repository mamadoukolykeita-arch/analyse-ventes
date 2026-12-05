"""Génère un jeu de données simulé de ventes au Mali, en FCFA.

IMPORTANT : ce jeu est **entièrement fictif**. Il a été conçu pour un projet
pédagogique et ne représente aucune entreprise réelle. Sa structure imite celle
d'un export de caisse ou d'un logiciel de gestion commerciale : une ligne = un
article facturé, avec facture, date, code produit, description, quantité, prix
unitaire, client, ville, région et pays.

Le générateur introduit volontairement des défauts réalistes (annulations,
quantités ou prix nuls, descriptions manquantes, doublons) afin que la phase de
nettoyage ait un intérêt pédagogique.

Lancement :

    python src/generer_donnees_mali.py
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_PATH = DATA_DIR / "ventes_mali_simulees.csv"
META_PATH = DATA_DIR / "ventes_mali_simulees_meta.json"

GRAINE = 20241231
DEBUT = date(2023, 1, 1)
FIN = date(2024, 12, 31)
DEVISE = "FCFA"
ENTREPRISE = "Sahel Distribution (entreprise fictive)"
PAYS = "Mali"

# Nombre moyen de factures par jour avant application de la saisonnalité.
BASE_FACTURES_PAR_JOUR = 62

# (région, ville, poids de tirage)
REGIONS_VILLES = [
    ("Bamako", "Bamako", 30),
    ("Koulikoro", "Kati", 8),
    ("Koulikoro", "Koulikoro", 5),
    ("Sikasso", "Sikasso", 12),
    ("Sikasso", "Koutiala", 6),
    ("Ségou", "Ségou", 10),
    ("Ségou", "San", 4),
    ("Mopti", "Mopti", 8),
    ("Mopti", "Sévaré", 4),
    ("Kayes", "Kayes", 5),
    ("Kayes", "Kita", 3),
    ("Gao", "Gao", 3),
    ("Tombouctou", "Tombouctou", 2),
    ("Kidal", "Kidal", 1),
    ("Ménaka", "Ménaka", 1),
]

# (code, description, catégorie, prix unitaire FCFA, quantité min, quantité max, poids)
PRODUITS = [
    ("P1001", "Riz parfumé 5 kg", "Alimentaire", 3500, 1, 8, 10),
    ("P1002", "Riz local 5 kg", "Alimentaire", 3000, 1, 8, 9),
    ("P1003", "Mil 5 kg", "Céréales", 2750, 1, 8, 6),
    ("P1004", "Sorgho 5 kg", "Céréales", 2500, 1, 8, 5),
    ("P1005", "Maïs 5 kg", "Céréales", 2250, 1, 8, 5),
    ("P1006", "Haricot niébé 5 kg", "Céréales", 4000, 1, 6, 4),
    ("P1007", "Huile d’arachide 1 L", "Épicerie", 1500, 1, 12, 7),
    ("P1008", "Huile végétale 5 L", "Épicerie", 6500, 1, 4, 5),
    ("P1009", "Savon de Marseille (lot de 3)", "Hygiène", 1200, 1, 10, 6),
    ("P1010", "Savon liquide 1 L", "Hygiène", 1750, 1, 6, 4),
    ("P1011", "Thé vert 1 kg", "Épicerie", 4500, 1, 5, 6),
    ("P1012", "Thé en sachets (boîte de 100)", "Épicerie", 2000, 1, 8, 5),
    ("P1013", "Sucre 1 kg", "Épicerie", 750, 1, 20, 8),
    ("P1014", "Lait en poudre 400 g", "Épicerie", 2500, 1, 8, 5),
    ("P1015", "Pâtes alimentaires 500 g", "Épicerie", 500, 1, 20, 7),
    ("P1016", "Tomate concentrée 400 g", "Épicerie", 350, 1, 20, 6),
    ("P1017", "Bouillon cube (lot de 10)", "Épicerie", 600, 1, 15, 5),
    ("P1018", "Tissu bazin riche (mètre)", "Textile", 7500, 1, 6, 5),
    ("P1019", "Pagne wax (pièce)", "Textile", 5000, 1, 6, 5),
    ("P1020", "Bogolan (mètre)", "Textile", 4000, 1, 6, 3),
    ("P1021", "Boubou brodé homme", "Textile", 25000, 1, 2, 3),
    ("P1022", "Robe en bazin", "Textile", 18000, 1, 2, 3),
    ("P1023", "Chaussures en cuir", "Textile", 15000, 1, 2, 3),
    ("P1024", "Sandales", "Textile", 5000, 1, 4, 4),
    ("P1025", "Téléphone basique", "Électronique", 25000, 1, 2, 3),
    ("P1026", "Smartphone Android", "Électronique", 85000, 1, 1, 2),
    ("P1027", "Carte SIM", "Télécom", 1000, 1, 5, 4),
    ("P1028", "Crédit téléphonique 5 000 FCFA", "Télécom", 5000, 1, 4, 5),
    ("P1029", "Lampe solaire", "Équipement", 12000, 1, 3, 3),
    ("P1030", "Kit solaire familial", "Équipement", 150000, 1, 1, 1),
    ("P1031", "Ventilateur", "Équipement", 35000, 1, 2, 2),
    ("P1032", "Marmite en aluminium", "Maison", 8000, 1, 3, 3),
    ("P1033", "Théière", "Maison", 3500, 1, 4, 4),
    ("P1034", "Panier tressé", "Artisanat", 2500, 1, 5, 3),
    ("P1035", "Calebasse décorée", "Artisanat", 3000, 1, 4, 2),
]

# Lignes de service : comptées dans le CA total mais exclues du top produits.
SERVICES = [
    ("LIV001", "Frais de livraison", "Service", 2000, 1, 1, 3),
    ("FRA001", "Frais de dossier", "Service", 1000, 1, 1, 1),
]

# Événements commerciaux simulés : (début, fin, multiplicateur).
EVENEMENTS = [
    (date(2023, 3, 23), date(2023, 4, 21), 1.18),   # Ramadan 2023
    (date(2023, 6, 21), date(2023, 7, 5), 1.28),    # Tabaski 2023
    (date(2023, 9, 24), date(2023, 9, 30), 1.10),   # Mawlid 2023
    (date(2023, 12, 30), date(2024, 1, 2), 1.15),   # Fêtes de fin d'année
    (date(2024, 3, 11), date(2024, 4, 9), 1.18),    # Ramadan 2024
    (date(2024, 6, 9), date(2024, 6, 23), 1.28),    # Tabaski 2024
    (date(2024, 9, 12), date(2024, 9, 18), 1.10),   # Mawlid 2024
    (date(2024, 12, 28), date(2024, 12, 31), 1.15), # Fêtes de fin d'année
]

SAISON_MOIS = {
    1: 0.95, 2: 0.90, 3: 1.02, 4: 1.06, 5: 1.00, 6: 1.06,
    7: 0.94, 8: 0.90, 9: 0.96, 10: 1.04, 11: 1.09, 12: 1.18,
}

# Lundi = 0. Vendredi plus calme (prière), samedi jour de marché.
SAISON_JOUR = {0: 1.00, 1: 1.00, 2: 1.04, 3: 1.02, 4: 0.86, 5: 1.28, 6: 1.10}

N_CLIENTS = 6000


def _facteur_mensuel(jour: date) -> float:
    facteur = SAISON_MOIS[jour.month]
    for debut, fin, multiplicateur in EVENEMENTS:
        if debut <= jour <= fin:
            facteur *= multiplicateur
    return facteur


def _facteur_jour(jour: date) -> float:
    return SAISON_JOUR[jour.weekday()]


def _probabilites(poids: list[float]) -> np.ndarray:
    valeurs = np.asarray(poids, dtype=float)
    return valeurs / valeurs.sum()


def generer_jeu_donnees(
    force: bool = False,
    graine: int = GRAINE,
    chemin: Path | None = None,
) -> Path:
    """Génère le CSV simulé et son fichier de métadonnées.

    Le générateur est déterministe : avec la même graine, le fichier produit est
    identique. Cela rend le projet reproductible.
    """
    destination = chemin or RAW_PATH
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        return destination

    rng = np.random.default_rng(graine)

    p_regions = _probabilites([ligne[2] for ligne in REGIONS_VILLES])

    p_produits = _probabilites([ligne[6] for ligne in PRODUITS])
    codes_produits = [ligne[0] for ligne in PRODUITS]
    descriptions_produits = [ligne[1] for ligne in PRODUITS]
    prix_produits = [ligne[3] for ligne in PRODUITS]
    qmin_produits = [ligne[4] for ligne in PRODUITS]
    qmax_produits = [ligne[5] for ligne in PRODUITS]

    p_services = _probabilites([ligne[6] for ligne in SERVICES])
    codes_services = [ligne[0] for ligne in SERVICES]
    descriptions_services = [ligne[1] for ligne in SERVICES]
    prix_services = [ligne[3] for ligne in SERVICES]

    # Les clients réguliers reviennent plus souvent (loi de puissance).
    rangs = np.arange(1, N_CLIENTS + 1, dtype=float)
    p_clients = 1.0 / rangs**1.15
    p_clients /= p_clients.sum()

    lignes: list[tuple[object, ...]] = []
    numero_sequence = 0
    nb_jours = (FIN - DEBUT).days + 1

    for decalage in range(nb_jours):
        jour = DEBUT + timedelta(days=decalage)
        mois_ecoule = (jour.year - DEBUT.year) * 12 + (jour.month - DEBUT.month)
        croissance = 1.0 + 0.005 * mois_ecoule
        moyenne = (
            BASE_FACTURES_PAR_JOUR
            * _facteur_mensuel(jour)
            * _facteur_jour(jour)
            * croissance
        )
        nb_factures = int(rng.poisson(moyenne))

        for _ in range(nb_factures):
            numero_sequence += 1
            index_region = int(rng.choice(len(REGIONS_VILLES), p=p_regions))
            region, ville, _ = REGIONS_VILLES[index_region]

            if rng.random() < 0.18:
                client: object = ""
            else:
                client = int(10000 + rng.choice(N_CLIENTS, p=p_clients))

            heure = int(rng.integers(8, 20))
            minute = int(rng.integers(0, 60))
            seconde = int(rng.integers(0, 60))
            date_texte = f"{jour.isoformat()} {heure:02d}:{minute:02d}:{seconde:02d}"
            facture = f"FA-{jour.year}-{numero_sequence:06d}"

            nb_lignes = int(
                rng.choice([1, 2, 3, 4, 5, 6], p=[0.18, 0.28, 0.26, 0.16, 0.08, 0.04])
            )
            choix = rng.choice(len(PRODUITS), size=nb_lignes, replace=False, p=p_produits)
            for index in choix:
                quantite = int(
                    rng.integers(qmin_produits[index], qmax_produits[index] + 1)
                )
                lignes.append(
                    (
                        facture,
                        date_texte,
                        codes_produits[index],
                        descriptions_produits[index],
                        quantite,
                        prix_produits[index],
                        client,
                        ville,
                        region,
                        PAYS,
                    )
                )

            if rng.random() < 0.12:
                index_service = int(rng.choice(len(SERVICES), p=p_services))
                lignes.append(
                    (
                        facture,
                        date_texte,
                        codes_services[index_service],
                        descriptions_services[index_service],
                        1,
                        prix_services[index_service],
                        client,
                        ville,
                        region,
                        PAYS,
                    )
                )

            # Retour / avoir : facture préfixée AV, quantités négatives.
            if rng.random() < 0.022:
                avoir = f"AV-{jour.year}-{numero_sequence:06d}"
                nb_retours = int(rng.integers(1, 4))
                choix_retour = rng.choice(
                    len(PRODUITS), size=nb_retours, replace=False, p=p_produits
                )
                for index in choix_retour:
                    quantite = -int(
                        rng.integers(1, qmax_produits[index] + 1)
                    )
                    lignes.append(
                        (
                            avoir,
                            date_texte,
                            codes_produits[index],
                            descriptions_produits[index],
                            quantite,
                            prix_produits[index],
                            client,
                            ville,
                            region,
                            PAYS,
                        )
                    )

    colonnes = [
        "facture", "date", "code_produit", "description", "quantite",
        "prix_unitaire", "client", "ville", "region", "pays",
    ]
    df = pd.DataFrame(lignes, columns=colonnes)
    nb_lignes = len(df)

    # Défauts réalistes : descriptions vides, quantités ou prix nuls,
    # régions manquantes, doublons exacts.
    index = rng.choice(nb_lignes, size=int(nb_lignes * 0.006), replace=False)
    df.loc[index, "description"] = ""

    index = rng.choice(nb_lignes, size=int(nb_lignes * 0.003), replace=False)
    df.loc[index, "quantite"] = 0

    index = rng.choice(nb_lignes, size=int(nb_lignes * 0.002), replace=False)
    df.loc[index, "prix_unitaire"] = 0

    index = rng.choice(nb_lignes, size=int(nb_lignes * 0.0015), replace=False)
    df.loc[index, "region"] = ""

    nb_doublons = int(nb_lignes * 0.004)
    doublons = df.sample(n=nb_doublons, random_state=graine).copy()
    df = pd.concat([df, doublons], ignore_index=True)
    df = df.sample(frac=1, random_state=graine).reset_index(drop=True)

    df.to_csv(destination, index=False, encoding="utf-8")

    meta = {
        "entreprise": ENTREPRISE,
        "devise": DEVISE,
        "pays": PAYS,
        "debut": DEBUT.isoformat(),
        "fin": FIN.isoformat(),
        "graine": graine,
        "lignes_generees": int(len(df)),
        "factures_generees": int(df["facture"].nunique()),
        "regions": sorted(
            {region for region, _, _ in REGIONS_VILLES}
        ),
        "produits": len(PRODUITS),
        "note": (
            "Jeu de données entièrement simulé à des fins pédagogiques. "
            "L’entreprise, les clients et les transactions sont fictifs."
        ),
    }
    META_PATH.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return destination


def main() -> None:
    chemin = generer_jeu_donnees(force=True)
    print(f"Jeu de données simulé généré : {chemin}")
    print(f"Métadonnées : {META_PATH}")


if __name__ == "__main__":
    main()
