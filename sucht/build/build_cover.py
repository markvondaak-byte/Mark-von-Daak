#!/usr/bin/env python3
"""Baut die KDP-Umschläge (Taschenbuch und Hardcover) für „Nur noch dieses
eine Mal".

    python3 sucht/build/build_cover.py

Der Innenteil muss vorher gebaut sein — die Rückenbreite ergibt sich aus der
Seitenzahl. Maße, Satz und PDF-Ausgabe kommen aus
narzisst/build/build_cover.py; eigen sind Farben, Texte und das Motiv.

Motiv: eine Strichliste in Kreide. Jeder Strich ist ein „letztes Mal"; der
letzte steht aufrecht und leuchtet. Vorwort und Schlusswort greifen das Bild
auf. Gezeichnet mit Pillow, kein KI-Bild. Liegt unter sucht/cover/ ein
titelbild.png, wird stattdessen das Foto verwendet.
"""

import importlib.util
import random
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "sucht"


def _vorlage():
    pfad = WURZEL / "narzisst" / "build" / "build_cover.py"
    spec = importlib.util.spec_from_file_location("sucht_cover_vorlage", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


V = _vorlage()
V.BAND = BAND
V.FARBE.update({
    "grund_oben": (16, 30, 38),
    "grund_unten": (9, 17, 23),
    "text": (246, 242, 234),
    "text_leise": (186, 202, 208),
    "akzent": (255, 158, 64),
    "linie": (56, 82, 94),
})
V.HINWEIS = ("Kein medizinischer oder psychotherapeutischer Ratgeber und kein "
             "Ersatz für Beratung oder Behandlung. Alkohol und "
             "Beruhigungsmittel nie plötzlich allein absetzen. Notruf 112 · "
             "Sucht & Drogen Hotline 01806 31 30 31 (0,20 € pro Anruf).")
# Deckungsgleich mit dem Autorentext in kdp-metadaten.md.
V.AUTOR_KURZ = ("Mark von Daak lebt in Wolfsburg und schreibt Ratgeber über "
                "die Themen, an denen Menschen im Alltag scheitern. Er ist "
                "kein Arzt und kein Psychologe — dieses Buch übersetzt "
                "Forschung und Suchthilfe in klare Worte.")

KREIDE = (226, 230, 226)
REIHEN = 5
BUENDEL = 5          # Fünferbündel je Reihe


# --- Motiv -------------------------------------------------------------------
def strich(z, p0, p1, dicke, zufall):
    """Ein Kreidestrich: leicht krumm, in der Mitte dicker als am Ende."""
    n = 26
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    laenge = (dx * dx + dy * dy) ** 0.5
    nx, ny = -dy / laenge, dx / laenge
    bauch = zufall.uniform(-0.028, 0.028) * laenge
    for i in range(n * 4 + 1):
        t = i / (n * 4)
        ab = bauch * 4 * t * (1 - t)
        x, y = p0[0] + dx * t + nx * ab, p0[1] + dy * t + ny * ab
        r = dicke / 2 * (0.78 + 0.22 * min(1, 5 * min(t + 0.05, 1.05 - t)))
        r *= zufall.uniform(0.93, 1.05)
        z.ellipse((x - r, y - r, x + r, y + r), fill=255)


def koernung(groesse, keim, deckung):
    """Kreidekorn: weiche und feine Flecken, durch die der Grund scheint."""
    rng = np.random.default_rng(keim)
    b, h = groesse
    grob = Image.fromarray(rng.integers(0, 256, (h // 5 + 1, b // 5 + 1),
                                        dtype=np.uint8)).resize(
        groesse, Image.BICUBIC)
    fein = rng.integers(0, 256, (h, b)).astype(np.float32)
    mix = np.asarray(grob, dtype=np.float32) * 0.6 + fein * 0.4
    return np.clip((mix - 62) / 60, 0, 1) * deckung


def auftragen(bild, maske, farbe, keim, deckung, versatz):
    a = np.asarray(maske, dtype=np.float32) * koernung(maske.size, keim,
                                                       deckung)
    bild.paste(farbe, versatz, Image.fromarray(a.astype(np.uint8)))


def motiv(bild, x0, y0, b, h):
    """Strichliste über der oberen Hälfte. Die Reihen laufen oben aus dem
    Bild — sie haben keinen Anfang, den man noch sieht."""
    zufall = random.Random(19)
    rechts = bild.width - x0
    feld_h = round(y0 + h * 0.475)

    # Tafelwischer: sehr leise, breite Schlieren
    schlieren = Image.new("L", (rechts, feld_h), 0)
    sz = ImageDraw.Draw(schlieren)
    for _ in range(16):
        y = zufall.uniform(0, feld_h)
        sz.line((zufall.uniform(-200, rechts * 0.5), y,
                 zufall.uniform(rechts * 0.5, rechts + 200),
                 y + zufall.uniform(-160, 160)), fill=zufall.randint(10, 24),
                width=zufall.randint(60, 170))
    schlieren = schlieren.filter(ImageFilter.GaussianBlur(46))
    # nach unten und zum Rücken hin auslaufen
    ab = np.asarray(schlieren, dtype=np.float32)
    ab = ab * np.clip((feld_h - np.arange(feld_h)) / (feld_h * 0.3), 0,
                      1)[:, None]
    ab = ab * np.clip(np.arange(rechts) / (b * 0.25), 0, 1)[None, :]
    bild.paste(KREIDE, (x0, 0), Image.fromarray(ab.astype(np.uint8)))

    # Innerhalb der Schnittkanten zentriert: 8,5 % Luft links und rechts
    schritt_b = b * 0.83 / (BUENDEL - 1 + 4.22 * 0.168)
    links = b * 0.085 + 0.62 * 0.168 * schritt_b
    schritt_y = h * 0.0945
    hoehe = h * 0.066
    abstand = schritt_b * 0.168
    dicke = b * 0.0098
    letzte_basis = y0 + h * 0.435

    for reihe in range(REIHEN):
        unten = letzte_basis - (REIHEN - 1 - reihe) * schritt_y
        maske = Image.new("L", (rechts, feld_h), 0)
        z = ImageDraw.Draw(maske)
        letzte = reihe == REIHEN - 1
        for g in range(BUENDEL if not letzte else 4):
            gx = links + g * schritt_b + zufall.uniform(-8, 8)
            offen = letzte and g == 3
            for i in range(4 if not offen else 2):
                x = gx + i * abstand + zufall.uniform(-6, 6)
                neigung = zufall.uniform(-12, 16)
                strich(z, (x + neigung, unten - hoehe + zufall.uniform(-14, 14)),
                       (x, unten + zufall.uniform(-12, 12)), dicke, zufall)
            if not offen:
                strich(z, (gx - abstand * 0.62, unten - hoehe * 0.16
                           + zufall.uniform(-12, 12)),
                       (gx + abstand * 3.6, unten - hoehe * 0.86
                        + zufall.uniform(-12, 12)), dicke, zufall)
        # ältere Reihen sind blasser
        deckung = (0.20, 0.33, 0.48, 0.64, 0.86)[reihe]
        auftragen(bild, maske, KREIDE, 100 + reihe, deckung, (x0, 0))

    # Der letzte Strich
    x = links + 3 * schritt_b + 2.35 * abstand
    unten = letzte_basis + 4
    V.leuchten(bild, (round(x0 + x), round(unten - hoehe * 0.55)),
               round(b * 0.20), V.FARBE["akzent"], 0.34)
    maske = Image.new("L", (rechts, feld_h), 0)
    strich(ImageDraw.Draw(maske), (x + 5, unten - hoehe * 1.16), (x, unten),
           dicke * 1.45, zufall)
    schein = maske.filter(ImageFilter.GaussianBlur(20))
    bild.paste(V.FARBE["akzent"], (x0, 0), schein.point(lambda v: v * 0.55))
    auftragen(bild, maske, (255, 176, 92), 321, 1.0, (x0, 0))
    bild.paste((255, 186, 104), (x0, 0), maske.filter(
        ImageFilter.GaussianBlur(1)).point(lambda v: v * 0.72))
    return round(letzte_basis)


V.motiv = motiv


def main():
    cfg = yaml.safe_load((BAND / "sucht.yaml").read_text(encoding="utf-8"))
    out = BAND / "out"
    seiten = V.seitenzahl(out / f"{cfg['slug']}-druck.pdf")
    for hardcover in (False, True):
        art = "Hardcover" if hardcover else "Taschenbuch"
        name = "cover-hardcover" if hardcover else "cover"
        if hardcover and seiten < V.HARDCOVER_MIN_SEITEN:
            sys.exit(f"Hardcover braucht {V.HARDCOVER_MIN_SEITEN} Seiten.")
        ziel = out / f"{name}-druck.pdf"
        masse = V.cover_bauen(cfg, seiten, ziel, out / f"{name}-vorschau.png",
                              hardcover=hardcover)
        b, h = masse["gesamt_mm"]
        print(f"{art} — {seiten} Seiten, Rücken {masse['ruecken_mm']:.2f} mm "
              f"(Rückentext: {'ja' if masse['ruecken_text'] else 'nein'})")
        print(f"  gesamt {b:.2f} x {h:.2f} mm = {b/25.4:.3f} x {h/25.4:.3f} "
              f"Zoll, {masse['px'][0]} x {masse['px'][1]} px")
        print("  Motiv: " + ("Foto" if masse["titelbild"]
                             else "Strichliste, gezeichnet"))
        print(f"  → {ziel.relative_to(WURZEL)}  (zu KDP hochladen)")


if __name__ == "__main__":
    main()
