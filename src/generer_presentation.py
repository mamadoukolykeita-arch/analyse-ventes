"""Génère la présentation orale (PPTX) à partir des résultats du pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"
SITE_ASSETS = ROOT / "docs" / "assets"
PUBLIC_URL = "https://mamadoukolykeita-arch.github.io/analyse-ventes/"
REPO_URL = "https://github.com/mamadoukolykeita-arch/analyse-ventes"

NAVY = RGBColor(0x0B, 0x2A, 0x3D)
NAVY2 = RGBColor(0x12, 0x3F, 0x59)
TEAL = RGBColor(0x12, 0xA4, 0xA4)
TEAL_DARK = RGBColor(0x0B, 0x6B, 0x6B)
TEAL_SOFT = RGBColor(0xE3, 0xF6, 0xF5)
GOLD = RGBColor(0xD9, 0xA5, 0x20)
VIOLET = RGBColor(0x7D, 0x6B, 0xB0)
BG = RGBColor(0xF4, 0xF8, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x13, 0x21, 0x2B)
MUTED = RGBColor(0x5D, 0x71, 0x80)
LINE = RGBColor(0xDB, 0xE5, 0xEA)

W, H = 13.333, 7.5


def _fmt_int(value: object) -> str:
    try:
        return f"{int(value):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—"


def _fmt_gbp(value: object) -> str:
    try:
        return f"{float(value):,.2f}".replace(",", " ").replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def _fmt_pct(value: object) -> str:
    try:
        return f"{float(value):.1f}".replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def _set_run(run, size: float, color: RGBColor, bold: bool = False,
             font: str = "Arial") -> None:
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = font


def add_background(slide, color: RGBColor = BG) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                                   Inches(W), Inches(H))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False


def add_text(slide, text: str, left: float, top: float, width: float,
             height: float, size: float = 18, color: RGBColor = INK,
             bold: bool = False, align: PP_ALIGN = PP_ALIGN.LEFT,
             anchor: MSO_ANCHOR = MSO_ANCHOR.TOP) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    _set_run(run, size, color, bold)


def add_title(slide, kicker: str, title: str, subtitle: str | None = None) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(0.5),
                                 Inches(0.09), Inches(0.55))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    add_text(slide, kicker.upper(), 0.92, 0.46, 11.5, 0.3, 11, TEAL_DARK, True)
    add_text(slide, title, 0.9, 0.72, 11.7, 0.6, 30, NAVY, True)
    if subtitle:
        add_text(slide, subtitle, 0.92, 1.32, 11.6, 0.4, 14, MUTED)


def add_footer(slide, number: int) -> None:
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(7.02),
                                  Inches(11.95), Inches(0.012))
    line.fill.solid()
    line.fill.fore_color.rgb = LINE
    line.line.fill.background()
    add_text(slide, "Analyse des ventes en ligne · Mamadou Koly Keita",
             0.7, 7.1, 8.5, 0.25, 9, MUTED)
    add_text(slide, str(number), 11.9, 7.1, 0.7, 0.25, 9, MUTED,
             align=PP_ALIGN.RIGHT)


def add_bullets(slide, items: list[str], left: float, top: float,
                width: float, height: float, size: float = 17,
                color: RGBColor = INK, accent: RGBColor = TEAL,
                space: float = 10) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space)
        run = p.add_run()
        run.text = "▸  "
        _set_run(run, size, accent, True)
        # Le texte peut contenir « **gras** ».
        for j, morceau in enumerate(item.split("**")):
            r = p.add_run()
            r.text = morceau
            _set_run(r, size, color, bold=(j % 2 == 1))


def add_card(slide, left: float, top: float, width: float, height: float,
             fill: RGBColor = WHITE, line: RGBColor = LINE,
             accent: RGBColor | None = None) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                  Inches(left), Inches(top),
                                  Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    card.line.color.rgb = line
    card.line.width = Pt(1)
    card.shadow.inherit = False
    if accent is not None:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left),
                                     Inches(top), Inches(width), Inches(0.07))
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent
        bar.line.fill.background()


def add_kpi(slide, label: str, value: str, hint: str, left: float, top: float,
            width: float = 2.85, height: float = 1.45,
            accent: RGBColor = TEAL) -> None:
    add_card(slide, left, top, width, height, accent=accent)
    add_text(slide, label.upper(), left + 0.2, top + 0.18, width - 0.4, 0.3,
             9.5, MUTED, True)
    add_text(slide, value, left + 0.2, top + 0.48, width - 0.4, 0.55, 23,
             NAVY, True)
    add_text(slide, hint, left + 0.2, top + 1.04, width - 0.4, 0.28, 9.5, MUTED)


def add_picture_fit(slide, path: Path, left: float, top: float,
                    max_w: float, max_h: float) -> None:
    with Image.open(path) as img:
        w_px, h_px = img.size
    ratio = w_px / h_px
    if max_w / max_h > ratio:
        height = max_h
        width = height * ratio
    else:
        width = max_w
        height = width / ratio
    x = left + (max_w - width) / 2
    y = top + (max_h - height) / 2
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x - 0.04),
                                   Inches(y - 0.04), Inches(width + 0.08),
                                   Inches(height + 0.08))
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = LINE
    frame.shadow.inherit = False
    slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                             Inches(width), Inches(height))


def slide_titre(prs: Presentation, stats: dict) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, NAVY)
    # Formes décoratives.
    for left, top, size, color in [
        (10.2, -1.2, 4.6, NAVY2), (-1.4, 5.2, 3.6, NAVY2),
    ]:
        shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(top),
                                       Inches(size), Inches(size))
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.fill.background()
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9),
                                 Inches(0.85), Inches(4.9), Inches(0.42))
    tag.fill.solid()
    tag.fill.fore_color.rgb = NAVY2
    tag.line.color.rgb = TEAL_DARK
    add_text(slide, "MINI-PROJET BIG DATA · PANDAS + PYSPARK", 1.08, 0.93,
             4.6, 0.3, 10.5, RGBColor(0xDF, 0xF6, 0xF4), True)
    add_text(slide, "Analyse des ventes", 0.9, 1.65, 11.5, 0.9, 48, WHITE, True)
    add_text(slide, "en ligne", 0.9, 2.45, 11.5, 0.9, 48, RGBColor(0x5E, 0xE0, 0xC8), True)
    add_text(slide,
             "Comment les ventes évoluent-elles dans le temps et se répartissent-elles\n"
             "entre produits, pays et jours de la semaine ?",
             0.95, 3.62, 9.8, 0.9, 18, RGBColor(0xD5, 0xE6, 0xEE))
    add_text(slide, "Mamadou Koly Keita", 0.95, 5.55, 5.0, 0.4, 17, WHITE, True)
    add_text(slide,
             "Jeu de données UCI Online Retail · "
             f"{_fmt_int(stats.get('lignes_initiales'))} transactions · 2010-2011",
             0.95, 5.95, 9.5, 0.35, 12, RGBColor(0xB9, 0xD2, 0xDE))
    add_text(slide, PUBLIC_URL, 0.95, 6.55, 9.5, 0.35, 12, RGBColor(0x5E, 0xE0, 0xC8), True)


def slide_question(prs: Presentation, number: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Problématique", "Quatre questions d’analyse",
              "Décrire les ventes de cette boutique, sans prétendre expliquer toutes les causes.")
    questions = [
        ("01", "Comment le chiffre d’affaires évolue-t-il d’un mois à l’autre ?"),
        ("02", "Quels produits génèrent le chiffre d’affaires le plus élevé ?"),
        ("03", "Quels pays contribuent le plus au chiffre d’affaires ?"),
        ("04", "Quels jours de la semaine concentrent les ventes ?"),
    ]
    for i, (num, texte) in enumerate(questions):
        col, row = i % 2, i // 2
        left = 0.9 + col * 6.05
        top = 1.95 + row * 2.05
        add_card(slide, left, top, 5.75, 1.75, accent=TEAL if i % 2 == 0 else GOLD)
        add_text(slide, num, left + 0.25, top + 0.3, 0.8, 0.5, 24, TEAL_DARK, True)
        add_text(slide, texte, left + 1.05, top + 0.35, 4.4, 1.1, 17, INK, True)
    add_footer(slide, number)


def slide_donnees(prs: Presentation, number: int, stats: dict, nb_mois: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Les données",
              f"Une boutique britannique, {nb_mois} mois de transactions",
              "Source publique UCI Online Retail (Chen, 2015, licence CC BY 4.0).")
    add_kpi(slide, "Transactions d’origine", _fmt_int(stats.get("lignes_initiales")),
            "une ligne = un article facturé", 0.9, 1.95, 3.7, 1.5, TEAL)
    add_kpi(slide, "Période", "2010-12 → 2011-12",
            "décembre 2011 partiel", 4.85, 1.95, 3.7, 1.5, GOLD)
    add_kpi(slide, "Pays", _fmt_int(stats.get("pays_avec_ventes")),
            "pays avec des ventes", 8.8, 1.95, 3.7, 1.5, VIOLET)
    add_bullets(slide, [
        "**Colonnes** : facture, produit, description, quantité, date, prix unitaire, client, pays.",
        "**Montants** en livres sterling (GBP) ; le chiffre d’affaires = quantité × prix.",
        "**Une ligne** n’est pas une commande : une facture peut contenir plusieurs articles.",
        "**Limite** : une seule entreprise, période ancienne, pas d’information de coûts.",
    ], 1.0, 4.0, 11.3, 2.4, 16.5, INK, TEAL, 12)
    add_footer(slide, number)


def slide_methode(prs: Presentation, number: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Méthodologie", "Un pipeline en cinq étapes",
              "Pandas prépare les données, PySpark agrège, Matplotlib et Plotly restituent.")
    etapes = [
        ("1", "Collecte", "Téléchargement\nde l’archive UCI"),
        ("2", "Nettoyage", "Pandas : types,\nmanquants, doublons"),
        ("3", "Agrégation", "PySpark local :\ngroupBy + agg"),
        ("4", "Visualisation", "4 graphiques\nMatplotlib"),
        ("5", "Publication", "Tableau de bord\nGitHub Pages"),
    ]
    left = 0.62
    for i, (num, titre, detail) in enumerate(etapes):
        x = left + i * 2.55
        couleur = TEAL if i % 2 == 0 else NAVY
        add_card(slide, x, 2.05, 2.25, 2.65, accent=couleur)
        cercle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.82),
                                        Inches(2.28), Inches(0.6), Inches(0.6))
        cercle.fill.solid()
        cercle.fill.fore_color.rgb = couleur
        cercle.line.fill.background()
        add_text(slide, num, x + 0.82, 2.38, 0.6, 0.4, 18, WHITE, True,
                 PP_ALIGN.CENTER)
        add_text(slide, titre, x + 0.15, 3.0, 1.95, 0.4, 16, NAVY, True,
                 PP_ALIGN.CENTER)
        add_text(slide, detail, x + 0.15, 3.55, 1.95, 0.8, 11.5, MUTED,
                 align=PP_ALIGN.CENTER)
        if i < 4:
            add_text(slide, "→", x + 2.22, 3.1, 0.35, 0.4, 20, TEAL, True)
    add_bullets(slide, [
        "**Pandas** : lecture Excel, contrôle des types, nettoyage, calcul du montant de ligne.",
        "**PySpark 4** en mode local : filtres, regroupements et agrégations distribuées.",
        "**Reproductibilité** : 10 tests automatisés et un jeu de données téléchargé automatiquement.",
    ], 1.0, 5.05, 11.3, 1.4, 14.5, INK, TEAL, 8)
    add_footer(slide, number)


def slide_nettoyage(prs: Presentation, number: int, stats: dict) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Qualité des données", "Du fichier brut à une table de ventes propres",
              "Chaque règle est explicite et mesurée avant de lancer Spark.")
    add_card(slide, 0.9, 1.95, 5.25, 1.55, fill=TEAL_SOFT, line=RGBColor(0xBF, 0xE9, 0xE6))
    add_text(slide, "LIGNES CONSERVÉES", 1.1, 2.1, 4.8, 0.3, 10, TEAL_DARK, True)
    add_text(slide,
             f"{_fmt_int(stats.get('lignes_initiales'))}  →  "
             f"{_fmt_int(stats.get('lignes_apres_nettoyage'))}",
             1.1, 2.45, 4.8, 0.55, 24, NAVY, True)
    add_text(slide, f"{stats.get('part_conservee_pct', '—')} % des lignes conservées",
             1.1, 3.05, 4.8, 0.3, 11, MUTED)
    add_bullets(slide, [
        "**Valeurs manquantes** : lignes sans facture, produit, date, quantité, prix ou pays retirées.",
        "**Doublons exacts** supprimés.",
        "**Annulations** (factures commençant par C) exclues.",
        "**Quantités ≤ 0 et prix ≤ 0** exclus des ventes positives.",
        "**Clients inconnus conservés** : le chiffre d’affaires reste calculable.",
    ], 6.45, 1.95, 6.0, 4.6, 15.5, INK, TEAL, 10)
    add_text(slide, "Ce qui a été écarté", 0.9, 3.95, 5.5, 0.4, 16, NAVY, True)
    exclusions = [
        ("Doublons exacts", stats.get("doublons_exacts_initiaux")),
        ("Annulations", stats.get("annulations_exclues")),
        ("Quantités/prix non positifs", stats.get("lignes_non_positives_exclues")),
        ("Cellules manquantes (brut)", stats.get("cellules_manquantes_initiales")),
    ]
    for i, (label, value) in enumerate(exclusions):
        y = 4.45 + i * 0.52
        add_text(slide, label, 0.95, y, 3.6, 0.35, 13, INK)
        add_text(slide, _fmt_int(value), 4.55, y, 1.3, 0.35, 13, TEAL_DARK, True,
                 PP_ALIGN.RIGHT)
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95),
                                      Inches(y + 0.4), Inches(4.95), Inches(0.008))
        line.fill.solid()
        line.fill.fore_color.rgb = LINE
        line.line.fill.background()
    add_footer(slide, number)


def slide_indicateurs(prs: Presentation, number: int, stats: dict) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Résultats", "Les indicateurs clés",
              "Ventes positives retenues après nettoyage, en livres sterling.")
    add_kpi(slide, "Chiffre d’affaires", _fmt_gbp(stats.get("chiffre_affaires_total")),
            "GBP · quantité × prix", 0.9, 1.95, 2.9, 1.6, TEAL)
    add_kpi(slide, "Factures", _fmt_int(stats.get("nombre_factures")),
            "factures distinctes", 4.0, 1.95, 2.9, 1.6, GOLD)
    add_kpi(slide, "Clients", _fmt_int(stats.get("nombre_clients_identifies")),
            "clients identifiés", 7.1, 1.95, 2.9, 1.6, VIOLET)
    add_kpi(slide, "Produits", _fmt_int(stats.get("nombre_produits")),
            "références produit", 10.2, 1.95, 2.4, 1.6, TEAL)
    add_kpi(slide, "Lignes analysées", _fmt_int(stats.get("lignes_analysees")),
            "après nettoyage", 0.9, 3.85, 2.9, 1.5, TEAL)
    add_kpi(slide, "Quantités", _fmt_int(stats.get("quantites_vendues")),
            "articles facturés", 4.0, 3.85, 2.9, 1.5, GOLD)
    add_kpi(slide, "Panier moyen ligne", _fmt_gbp(stats.get("montant_moyen_ligne")),
            "GBP par ligne", 7.1, 3.85, 2.9, 1.5, VIOLET)
    add_kpi(slide, "Pays", _fmt_int(stats.get("pays_avec_ventes")),
            "pays avec ventes", 10.2, 3.85, 2.4, 1.5, TEAL)
    add_text(slide,
             "Le chiffre d’affaires n’est pas le bénéfice : les coûts ne sont pas fournis. "
             f"Les produits représentent {_fmt_pct(stats.get('part_produits_pct'))} % du CA "
             "total ; le port, les frais et les bons cadeaux complètent le reste.",
             0.95, 5.85, 11.4, 0.8, 13.5, MUTED)
    add_footer(slide, number)


def slide_mensuel(prs: Presentation, number: int, stats: dict,
                  mensuel: pd.DataFrame) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    pic = mensuel.loc[mensuel["chiffre_affaires"].idxmax()]
    creux = mensuel.loc[mensuel["chiffre_affaires"].idxmin()]
    add_title(slide, "Résultat 1", "Le chiffre d’affaires par mois",
              f"Une saisonnalité marquée, avec un pic en {pic['mois']}.")
    add_picture_fit(slide, OUTPUT_DIR / "01_chiffre_affaires_mensuel.png",
                    0.75, 1.8, 7.9, 4.7)
    add_card(slide, 8.95, 1.9, 3.65, 4.55)
    add_text(slide, "À retenir", 9.2, 2.1, 3.15, 0.4, 15, NAVY, True)
    add_bullets(slide, [
        f"Pic en **{pic['mois']}** : {_fmt_int(pic['chiffre_affaires'])} GBP.",
        f"Point bas en **{creux['mois']}** : {_fmt_int(creux['chiffre_affaires'])} GBP.",
        "Décembre 2011 est **partiel** (arrêt au 9 décembre).",
        "Le graphique décrit la période ; il n’explique pas seul les causes.",
    ], 9.2, 2.55, 3.15, 3.6, 12.5, INK, TEAL, 10)
    add_footer(slide, number)


def slide_produits(prs: Presentation, number: int, produits: pd.DataFrame) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    top1, top2 = produits.iloc[0], produits.iloc[1]
    add_title(slide, "Résultat 2", "Les produits qui pèsent le plus",
              "Classement par chiffre d’affaires, hors port, frais et bons cadeaux.")
    add_picture_fit(slide, OUTPUT_DIR / "02_top_produits.png",
                    0.75, 1.8, 7.9, 4.7)
    add_card(slide, 8.95, 1.9, 3.65, 4.55)
    add_text(slide, "À retenir", 9.2, 2.1, 3.15, 0.4, 15, NAVY, True)
    add_bullets(slide, [
        f"**{top1['description']}** : {_fmt_int(top1['chiffre_affaires'])} GBP.",
        f"**{top2['description']}** : {_fmt_int(top2['chiffre_affaires'])} GBP.",
        "Le classement mesure le **chiffre d’affaires**, pas la marge.",
        "Les références produit sont identifiées par un code à 5 chiffres.",
    ], 9.2, 2.55, 3.15, 3.6, 12.5, INK, TEAL, 10)
    add_footer(slide, number)


def slide_pays_jours(prs: Presentation, number: int, pays: pd.DataFrame,
                     jours: pd.DataFrame) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    top_pays = pays.iloc[0]
    part_top = 100 * top_pays["chiffre_affaires"] / pays["chiffre_affaires"].sum()
    jour_max = jours.loc[jours["chiffre_affaires"].idxmax()]
    tous_jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    absents = [j for j in tous_jours if j not in set(jours["jour"])]
    note_jours = f"Aucune vente le {', '.join(absents).lower()} dans ce jeu." if absents else ""
    add_title(slide, "Résultats 3 et 4", "Marchés et rythme hebdomadaire",
              f"{top_pays['country']} domine ; le {jour_max['jour'].lower()} concentre "
              "le plus de chiffre d’affaires.")
    add_picture_fit(slide, OUTPUT_DIR / "03_ventes_par_pays.png",
                    0.6, 1.75, 6.15, 3.55)
    add_picture_fit(slide, OUTPUT_DIR / "04_ventes_par_jour.png",
                    6.85, 1.75, 5.9, 3.55)
    add_text(slide, "Pays", 0.75, 5.45, 5.9, 0.3, 14, NAVY, True)
    add_text(slide,
             f"{top_pays['country']} : {_fmt_int(top_pays['chiffre_affaires'])} GBP, "
             f"soit {_fmt_pct(part_top)} % du top 10 pays.",
             0.75, 5.78, 5.9, 0.6, 12.5, INK)
    add_text(slide, "Jours", 7.0, 5.45, 5.7, 0.3, 14, NAVY, True)
    add_text(slide,
             f"{jour_max['jour']} : {_fmt_int(jour_max['chiffre_affaires'])} GBP. "
             f"{note_jours}",
             7.0, 5.78, 5.7, 0.6, 12.5, INK)
    add_footer(slide, number)


def slide_recommandations(prs: Presentation, number: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Passer à l’action", "Quatre recommandations prudentes",
              "À adapter aux résultats réels et à confirmer avec des données plus récentes.")
    recos = [
        ("Suivre les périodes", "Comparer chaque mois le CA et les factures avant de modifier stocks ou promotions."),
        ("Sécuriser les produits phares", "Vérifier la disponibilité des références qui pèsent le plus, puis leur marge."),
        ("Ajuster le planning", "Comparer ventes, commandes et capacité de préparation selon les jours observés."),
        ("Étudier les marchés", "Intégrer frais de livraison, retours et nombre de clients avant d’investir."),
    ]
    for i, (titre, texte) in enumerate(recos):
        col, row = i % 2, i // 2
        left = 0.9 + col * 6.05
        top = 1.95 + row * 2.1
        add_card(slide, left, top, 5.75, 1.8, accent=TEAL if i % 2 == 0 else GOLD)
        add_text(slide, f"0{i + 1}", left + 0.25, top + 0.28, 0.7, 0.4, 20,
                 TEAL_DARK, True)
        add_text(slide, titre, left + 0.95, top + 0.28, 4.55, 0.4, 16, NAVY, True)
        add_text(slide, texte, left + 0.95, top + 0.78, 4.55, 0.85, 12.5, INK)
    add_footer(slide, number)


def slide_limites(prs: Presentation, number: int, stats: dict,
                  part_top_pays: float) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide)
    add_title(slide, "Conclusion", "Ce que l’analyse montre — et ce qu’elle ne montre pas",
              "Une lecture utile pour décrire cette boutique, pas pour généraliser.")
    add_card(slide, 0.9, 1.95, 5.7, 4.4, accent=TEAL)
    add_text(slide, "Ce que l’on peut dire", 1.15, 2.2, 5.2, 0.4, 16, NAVY, True)
    add_bullets(slide, [
        "Le CA se concentre sur certains **mois**, **produits** et **marchés**.",
        f"Le premier pays pèse **{_fmt_pct(part_top_pays)} %** du top 10 pays.",
        "Le **jeudi** est le jour le plus fort ; le samedi est absent.",
        f"PySpark traite **{_fmt_int(stats.get('lignes_analysees'))} lignes** en mode local.",
    ], 1.15, 2.7, 5.2, 3.3, 13, INK, TEAL, 9)
    add_card(slide, 6.85, 1.95, 5.7, 4.4, accent=GOLD)
    add_text(slide, "Les limites", 7.1, 2.2, 5.2, 0.4, 16, NAVY, True)
    add_bullets(slide, [
        "Le CA n’est **pas le bénéfice** : les coûts manquent.",
        "Une seule boutique, une période **ancienne et courte**.",
        "Les **annulations et retours** ne sont pas étudiés ici.",
        "Une corrélation observée ne prouve pas une **cause**.",
    ], 7.1, 2.7, 5.2, 3.3, 13, INK, GOLD, 9)
    add_footer(slide, number)


def slide_merci(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, NAVY)
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(9.6), Inches(4.8),
                                   Inches(4.5), Inches(4.5))
    shape.fill.solid()
    shape.fill.fore_color.rgb = NAVY2
    shape.line.fill.background()
    add_text(slide, "Merci de votre attention", 0.9, 1.5, 11.5, 0.8, 36, WHITE, True)
    add_text(slide, "Questions bienvenues.", 0.95, 2.45, 8.0, 0.5, 18,
             RGBColor(0xD5, 0xE6, 0xEE))
    add_text(slide, "Tableau de bord public", 0.95, 4.0, 8.0, 0.35, 12, TEAL,
             True)
    add_text(slide, PUBLIC_URL, 0.95, 4.38, 10.5, 0.4, 15, WHITE, True)
    add_text(slide, "Code source et rapport", 0.95, 5.1, 8.0, 0.35, 12, TEAL,
             True)
    add_text(slide, REPO_URL, 0.95, 5.48, 11.0, 0.4, 13, WHITE)
    add_text(slide, "Données : UCI Online Retail (Chen, 2015, CC BY 4.0)",
             0.95, 6.45, 10.0, 0.3, 10, RGBColor(0xB9, 0xD2, 0xDE))


def generer_presentation() -> Path:
    """Construit la présentation et renvoie son chemin."""
    indicateurs = json.loads(
        (OUTPUT_DIR / "indicateurs.json").read_text(encoding="utf-8")
    )
    mensuel = pd.read_csv(OUTPUT_DIR / "ventes_mensuelles.csv")
    produits = pd.read_csv(OUTPUT_DIR / "top_produits.csv")
    pays = pd.read_csv(OUTPUT_DIR / "ventes_par_pays.csv")
    jours = pd.read_csv(OUTPUT_DIR / "ventes_par_jour.csv")
    part_top_pays = 100 * pays.iloc[0]["chiffre_affaires"] / pays["chiffre_affaires"].sum()

    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    slide_titre(prs, indicateurs)
    slide_question(prs, 2)
    slide_donnees(prs, 3, indicateurs, len(mensuel))
    slide_methode(prs, 4)
    slide_nettoyage(prs, 5, indicateurs)
    slide_indicateurs(prs, 6, indicateurs)
    slide_mensuel(prs, 7, indicateurs, mensuel)
    slide_produits(prs, 8, produits)
    slide_pays_jours(prs, 9, pays, jours)
    slide_recommandations(prs, 10)
    slide_limites(prs, 11, indicateurs, part_top_pays)
    slide_merci(prs)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sortie = OUTPUT_DIR / "presentation_analyse_ventes.pptx"
    prs.save(sortie)
    SITE_ASSETS.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copy2(sortie, SITE_ASSETS / sortie.name)
    return sortie


if __name__ == "__main__":
    chemin = generer_presentation()
    print(f"Présentation générée : {chemin}")
