#!/usr/bin/env python3
"""Fabrique le PDF du bilan hebdo Claude (lisible sur téléphone) à partir d'un JSON.

Usage : python scripts/bilan_pdf.py data/bilan/rapports/2026-12-06.json
Sortie : le même nom en .pdf (à côté du JSON).

Format du JSON (voir data/bilan/rapports/2026-12-06.json) :
  titre, sous_titre,
  kpis : [{label, valeur, detail}]                       (cartes de la 1re page, 4 au plus)
  verdict : "texte court"                                (encadré de la 1re page)
  sections : [{titre, blocs: [...]}]                     (les sections s'enchaînent, saut de page si moins de 300 pt restent)
  blocs : {type: "p", texte} | {type: "liste", items: [...]} |
          {type: "tableau", entetes: [...], lignes: [[...]], largeurs: [0.4, 0.2, ...]} |
          {type: "alerte", texte} | {type: "barre", label, pct, detail}
Balises permises dans les textes : <b>, <i>. Les caractères & < > hors balises doivent être échappés.
Page étroite (≈ écran de téléphone) : le texte reste gros quand le PDF est ouvert sur mobile.
"""
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, KeepTogether, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

LARGEUR, HAUTEUR, MARGE = 380, 680, 24
POLICES = "/usr/share/fonts/truetype/dejavu/"
ENCRE, GRIS, FOND, TRAIT = colors.HexColor("#1f2937"), colors.HexColor("#6b7280"), colors.HexColor("#f3f4f6"), colors.HexColor("#d1d5db")
ACCENT, ROUGE, VERT, ORANGE = (colors.HexColor("#1d4ed8"), colors.HexColor("#b91c1c"),
                               colors.HexColor("#15803d"), colors.HexColor("#b45309"))


def _polices():
    pdfmetrics.registerFont(TTFont("DV", POLICES + "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DV-B", POLICES + "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("DV-I", POLICES + "DejaVuSans-Oblique.ttf"))
    pdfmetrics.registerFont(TTFont("DV-BI", POLICES + "DejaVuSans-BoldOblique.ttf"))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")


def _styles():
    def st(nom, **kw):
        base = dict(fontName="DV", fontSize=10.5, leading=15, textColor=ENCRE)
        base.update(kw)
        return ParagraphStyle(nom, **base)
    return {
        "titre": st("titre", fontName="DV-B", fontSize=22, leading=27, textColor=ACCENT),
        "sous": st("sous", fontSize=10.5, textColor=GRIS, spaceAfter=10),
        "h1": st("h1", fontName="DV-B", fontSize=15.5, leading=20, textColor=ACCENT, spaceAfter=8),
        "p": st("p", spaceAfter=7),
        "li": st("li", leftIndent=12, bulletIndent=0, spaceAfter=4),
        "cell": st("cell", fontSize=8.8, leading=11.5),
        "cellb": st("cellb", fontName="DV-B", fontSize=8.8, leading=11.5, textColor=colors.white),
        "kv": st("kv", fontName="DV-B", fontSize=19, leading=22, textColor=ACCENT),
        "kl": st("kl", fontName="DV-B", fontSize=8.8, leading=11, textColor=GRIS),
        "kd": st("kd", fontSize=8.6, leading=11, textColor=ENCRE),
        "alerte": st("alerte", fontSize=10, leading=14.5),
        "pied": st("pied", fontSize=7.5, leading=9, textColor=GRIS),
    }


def _carte(k, S, larg):
    t = Table([[Paragraph(k["label"].upper(), S["kl"])], [Paragraph(k["valeur"], S["kv"])],
               [Paragraph(k.get("detail", ""), S["kd"])]], colWidths=[larg])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FOND), ("BOX", (0, 0), (-1, -1), 0.6, TRAIT),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def _encadre(texte, S, couleur):
    t = Table([[Paragraph(texte, S["alerte"])]], colWidths=[LARGEUR - 2 * MARGE])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FOND), ("LINEBEFORE", (0, 0), (0, -1), 3, couleur),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def _barre(b, S):
    larg = LARGEUR - 2 * MARGE
    pct = max(0.0, min(100.0, float(b["pct"])))
    plein = max(2.0, larg * pct / 100.0)
    barre = Table([["", ""]], colWidths=[plein, max(0.1, larg - plein)], rowHeights=[9])
    barre.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), ACCENT), ("BACKGROUND", (1, 0), (1, 0), TRAIT)]))
    return KeepTogether([Paragraph("<b>%s</b> — %s" % (b["label"], b.get("detail", "")), S["p"]), barre, Spacer(1, 9)])


def _tableau(b, S):
    larg = LARGEUR - 2 * MARGE
    n = len(b["entetes"])
    parts = b.get("largeurs") or [1.0 / n] * n
    lignes = [[Paragraph(h, S["cellb"]) for h in b["entetes"]]]
    lignes += [[Paragraph(str(c), S["cell"]) for c in ligne] for ligne in b["lignes"]]
    t = Table(lignes, colWidths=[larg * p for p in parts], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FOND]),
                           ("GRID", (0, 0), (-1, -1), 0.4, TRAIT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return [t, Spacer(1, 9)]


def _bloc(b, S):
    t = b["type"]
    if t == "p":
        return [Paragraph(b["texte"], S["p"])]
    if t == "liste":
        return [Paragraph(i, S["li"], bulletText="•") for i in b["items"]] + [Spacer(1, 5)]
    if t == "tableau":
        return _tableau(b, S)
    if t == "alerte":
        return [_encadre(b["texte"], S, ORANGE), Spacer(1, 9)]
    if t == "barre":
        return [_barre(b, S)]
    raise ValueError("type de bloc inconnu : %s" % t)


def construire(chemin_json):
    src = Path(chemin_json)
    data = json.loads(src.read_text(encoding="utf-8"))
    sortie = src.with_suffix(".pdf")
    _polices()
    S = _styles()

    def pied(canvas, doc):
        canvas.saveState()
        canvas.setFont("DV", 7.5)
        canvas.setFillColor(GRIS)
        canvas.drawString(MARGE, 12, "Faits Cachés — " + data.get("sous_titre", ""))
        canvas.drawRightString(LARGEUR - MARGE, 12, "p. %d" % doc.page)
        canvas.restoreState()

    doc = BaseDocTemplate(str(sortie), pagesize=(LARGEUR, HAUTEUR), leftMargin=MARGE, rightMargin=MARGE,
                          topMargin=MARGE, bottomMargin=30, title=data["titre"], author="Claude")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(MARGE, 30, LARGEUR - 2 * MARGE, HAUTEUR - MARGE - 30,
                                                           leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
                                       onPage=pied)])
    histoire = [Paragraph(data["titre"], S["titre"]), Paragraph(data.get("sous_titre", ""), S["sous"])]
    kp = data.get("kpis", [])
    if kp:
        w = (LARGEUR - 2 * MARGE - 8) / 2.0
        cartes = [_carte(k, S, w) for k in kp]
        if len(cartes) % 2:
            cartes.append("")
        grille = Table([cartes[i:i + 2] for i in range(0, len(cartes), 2)], colWidths=[w + 4, w + 4])
        grille.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                                    ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                                    ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        histoire += [grille, Spacer(1, 6)]
    if data.get("verdict"):
        histoire += [_encadre(data["verdict"], S, ACCENT)]
    for sec in data["sections"]:
        histoire += [CondPageBreak(300), Spacer(1, 10), Paragraph(sec["titre"], S["h1"])]
        for b in sec["blocs"]:
            histoire += _bloc(b, S)
    doc.build(histoire)
    return sortie


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(construire(sys.argv[1]))
