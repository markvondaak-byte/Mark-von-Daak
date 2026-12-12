#!/usr/bin/env python3
"""Baut das Logo „Unlimited You by Tanja Fenske“ in allen Varianten.

    pip install fonttools brotli
    python3 marke/logo_bauen.py

Bildmarke: die liegende Acht (∞ – „unlimited“, Tanjas Coaching-Methode) in
Gold, im Kreuzungspunkt die Tresologie-Triskele (Körper, Geist, Seele).
Schriftzug: Fraunces (Name) und Inter (Zusätze), als Pfade – die SVGs
brauchen also keine installierte Schrift und gehen direkt in Druck oder
Grafikprogramm. Alles mathematisch erzeugt, keine fremde Vorlage.
"""
import math
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

import zeichen_bauen as tri

ORDNER = Path(__file__).resolve().parent
FONTS = ORDNER.parent / "fonts"

GRUEN, GOLD, BERNSTEIN, CREME, SALBEI = "#1E2B25", "#D9A23A", "#8C5F10", "#F3EEE6", "#5E7F74"

_fonts = {}


def font(name):
    if name not in _fonts:
        _fonts[name] = TTFont(FONTS / name)
    return _fonts[name]


def text_pfad(text, fontname, groesse, x, y, sperrung=0.0):
    """Text als SVG-Pfad (Grundlinie bei y). Gibt (d, breite) zurück."""
    f = font(fontname)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    s = groesse / f["head"].unitsPerEm
    teile, cx = [], x
    for i, ch in enumerate(text):
        g = cmap.get(ord(ch))
        if g is None:
            raise SystemExit(f"Zeichen fehlt in {fontname}: {ch!r}")
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
        teile.append(pen.getCommands())
        cx += f["hmtx"][g][0] * s
        if i < len(text) - 1:
            cx += sperrung * groesse
    return " ".join(t for t in teile if t), cx - x


def acht(cx, cy, a, n=240):
    pts = []
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        d = 1 + math.sin(t) ** 2
        pts.append((cx + a * math.cos(t) / d, cy + a * math.sin(t) * math.cos(t) / d))
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


def triskele(cx, cy, radius, farbe):
    arme = [tri.arm(k) for k in range(3)]
    r0 = max(math.hypot(x, y) for a in arme for x, y in a) + 11
    s = radius / r0
    pfade = "".join(f'<path d="{tri.band(a, 22, 9)}"/>' for a in arme)
    return (f'<g transform="translate({cx:.2f} {cy:.2f}) scale({s:.4f})" fill="{farbe}">'
            f'{pfade}<circle r="11"/></g>')


def bildmarke(cx, cy, breite, linie, scheibe, zeichen, ring=None, staerke=0.07, mitte=0.27):
    """Liegende Acht mit Triskele-Scheibe in der Mitte. Breite = Spannweite der Acht."""
    a = breite / 2
    r = a * mitte
    teile = [f'<path d="{acht(cx, cy, a)}" fill="none" stroke="{linie}" stroke-width="{a * staerke:.2f}" stroke-linejoin="round"/>',
             f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{scheibe}"/>']
    if ring:
        teile.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r - a * 0.025:.2f}" fill="none" stroke="{ring}" stroke-width="{a * 0.012:.2f}" opacity=".8"/>')
    teile.append(triskele(cx, cy, r * 0.74, zeichen))
    return "".join(teile)


def svg(breite, hoehe, inhalt, grund=None, titel="Unlimited You by Tanja Fenske"):
    g = f'<rect width="{breite}" height="{hoehe}" fill="{grund}"/>' if grund else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {breite:.0f} {hoehe:.0f}" '
            f'width="{breite:.0f}" height="{hoehe:.0f}"><title>{titel}</title>{g}{inhalt}</svg>\n')


def farben(dunkel):
    if dunkel:
        return dict(linie=GOLD, scheibe=GRUEN, zeichen=GOLD, ring=GOLD, name=CREME, you=GOLD, klein=GOLD, zusatz="#B9BFB5")
    return dict(linie=GOLD, scheibe=GRUEN, zeichen=GOLD, ring=GOLD, name=GRUEN, you=BERNSTEIN, klein=BERNSTEIN, zusatz=SALBEI)


def schriftzug(x, y, groesse, f, ausrichtung="links"):
    """„Unlimited You“ + „BY TANJA FENSKE“. Gibt (svg, breite, hoehe) zurück."""
    d1, b1 = text_pfad("Unlimited ", "fraunces-500.woff2", groesse, 0, 0)
    d2, b2 = text_pfad("You", "fraunces-400-italic.woff2", groesse, 0, 0)
    klein = groesse * 0.235
    d3, b3 = text_pfad("BY TANJA FENSKE", "inter-600.woff2", klein, 0, 0, sperrung=0.32)
    gesamt = b1 + b2
    breite = max(gesamt, b3)
    x0 = x if ausrichtung == "links" else x - gesamt / 2
    x3 = x if ausrichtung == "links" else x - b3 / 2
    y3 = y + groesse * 0.62
    teile = (f'<path transform="translate({x0:.2f} {y:.2f})" d="{d1}" fill="{f["name"]}"/>'
             f'<path transform="translate({x0 + b1:.2f} {y:.2f})" d="{d2}" fill="{f["you"]}"/>'
             f'<path transform="translate({x3:.2f} {y3:.2f})" d="{d3}" fill="{f["klein"]}"/>')
    return teile, breite, y3 - y


def logo_quer(dunkel=False):
    f = farben(dunkel)
    h, rand = 200, 40
    mb = 230
    marke = bildmarke(rand + mb / 2, h / 2, mb, f["linie"], f["scheibe"], f["zeichen"], f["ring"])
    x = rand + mb + 44
    text, bt, _ = schriftzug(x, h / 2 + 8, 64, f)
    return svg(x + bt + rand, h, marke + text, grund=GRUEN if dunkel else None)


def logo_hoch(dunkel=False):
    f = farben(dunkel)
    b = 620
    marke = bildmarke(b / 2, 120, 330, f["linie"], f["scheibe"], f["zeichen"], f["ring"])
    text, _, _ = schriftzug(b / 2, 300, 72, f, ausrichtung="mitte")
    d4, b4 = text_pfad("TRESOLOGIE · KÖRPER · GEIST · SEELE", "inter-500.woff2", 13, 0, 0, sperrung=0.24)
    linie_y = 378
    zusatz = (f'<line x1="{b / 2 - 150}" y1="{linie_y}" x2="{b / 2 + 150}" y2="{linie_y}" stroke="{f["you"]}" stroke-width="1" opacity=".5"/>'
              f'<path transform="translate({b / 2 - b4 / 2:.2f} {linie_y + 30})" d="{d4}" fill="{f["zusatz"]}"/>')
    return svg(b, 440, marke + text + zusatz, grund=GRUEN if dunkel else None)


def bildmarke_frei(dunkel=False):
    f = farben(dunkel)
    return svg(400, 170, bildmarke(200, 85, 360, f["linie"], f["scheibe"], f["zeichen"], f["ring"]),
               grund=GRUEN if dunkel else None, titel="Unlimited You – Bildmarke")


def plakette():
    """Rund: Profilbild, Favicon, Stempel."""
    r = 256
    inhalt = (f'<circle cx="{r}" cy="{r}" r="{r}" fill="{GRUEN}"/>'
              f'<circle cx="{r}" cy="{r}" r="{r - 14}" fill="none" stroke="{GOLD}" stroke-width="4" opacity=".7"/>'
              + bildmarke(r, r, 400, GOLD, GRUEN, GOLD, GOLD))
    return svg(2 * r, 2 * r, inhalt, titel="Unlimited You – Plakette")


def favicon():
    """Für sehr kleine Größen: kräftigere Acht, größere Mitte, kein Ring."""
    r = 256
    inhalt = f'<circle cx="{r}" cy="{r}" r="{r}" fill="{GRUEN}"/>' + bildmarke(r, r, 450, GOLD, GRUEN, GOLD, staerke=0.14, mitte=0.33)
    return svg(2 * r, 2 * r, inhalt, titel="Unlimited You – Favicon")


if __name__ == "__main__":
    dateien = {
        "unlimited-you-logo-quer.svg": logo_quer(),
        "unlimited-you-logo-quer-dunkel.svg": logo_quer(dunkel=True),
        "unlimited-you-logo-hoch.svg": logo_hoch(),
        "unlimited-you-logo-hoch-dunkel.svg": logo_hoch(dunkel=True),
        "unlimited-you-bildmarke.svg": bildmarke_frei(),
        "unlimited-you-bildmarke-dunkel.svg": bildmarke_frei(dunkel=True),
        "unlimited-you-plakette.svg": plakette(),
        "unlimited-you-favicon.svg": favicon(),
    }
    for name, inhalt in dateien.items():
        (ORDNER / name).write_text(inhalt, encoding="utf-8")
        print("geschrieben:", name)
