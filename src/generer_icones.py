"""Génère les icônes de l'application (PWA) sans dépendance externe.

Les icônes reprennent les couleurs du Mali : fond vert profond, barres vertes,
or et rouge, pour rester lisibles même en petite taille.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SITE_ASSETS = ROOT / "docs" / "assets"

NAVY = (11, 61, 46, 255)
NAVY_2 = (18, 107, 74, 255)
TEAL = (94, 224, 200, 255)
TEAL_2 = (22, 160, 133, 255)
GOLD = (217, 165, 32, 255)
RED = (193, 39, 45, 255)
WHITE = (255, 255, 255, 255)


def dessiner(taille: int, maskable: bool = False) -> Image.Image:
    """Dessine une icône carrée de ``taille`` pixels."""
    echelle = 4  # suréchantillonnage pour des bords lisses
    n = taille * echelle
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    marge = int(n * (0.14 if maskable else 0.075))
    rayon = int(n * 0.22)
    d.rounded_rectangle(
        (marge, marge, n - marge, n - marge), radius=rayon, fill=NAVY
    )

    # Halo décoratif discret.
    d.ellipse(
        (int(n * 0.55), int(-n * 0.2), int(n * 1.3), int(n * 0.55)),
        fill=NAVY_2,
    )

    # Zone de dessin utile.
    if maskable:
        x0, y0, x1, y1 = int(n * 0.25), int(n * 0.25), int(n * 0.75), int(n * 0.75)
    else:
        x0, y0, x1, y1 = int(n * 0.18), int(n * 0.18), int(n * 0.82), int(n * 0.82)
    largeur = x1 - x0
    base = y1
    hauteur_max = y1 - y0
    barres = [0.42, 0.66, 0.52, 0.92]
    couleurs = [TEAL_2, GOLD, TEAL_2, RED]
    gap = largeur * 0.09
    bw = (largeur - gap * 3) / 4
    for i, (h, couleur) in enumerate(zip(barres, couleurs)):
        bx = x0 + i * (bw + gap)
        bh = hauteur_max * h
        d.rounded_rectangle(
            (bx, base - bh, bx + bw, base),
            radius=int(bw * 0.28),
            fill=couleur,
        )

    # Ligne de base.
    d.rounded_rectangle(
        (x0, base + int(n * 0.012), x1, base + int(n * 0.032)),
        radius=int(n * 0.01),
        fill=WHITE,
    )

    return img.resize((taille, taille), Image.LANCZOS)


def generer_icones(destination: Path | None = None) -> dict[str, Path]:
    """Écrit les icônes dans ``destination`` et renvoie leurs chemins."""
    dossier = destination or SITE_ASSETS
    dossier.mkdir(parents=True, exist_ok=True)
    images = {
        "icon-192.png": dessiner(192),
        "icon-512.png": dessiner(512),
        "icon-maskable-512.png": dessiner(512, maskable=True),
        "apple-touch-icon.png": dessiner(180),
        "favicon.png": dessiner(64),
    }
    chemins: dict[str, Path] = {}
    for nom, image in images.items():
        chemin = dossier / nom
        image.save(chemin, "PNG", optimize=True)
        chemins[nom] = chemin
    return chemins


def main() -> None:
    for chemin in generer_icones().values():
        print(f"Icône générée : {chemin}")


if __name__ == "__main__":
    main()
