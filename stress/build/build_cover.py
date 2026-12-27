#!/usr/bin/env python3
"""Baut die KDP-Umschläge (Taschenbuch und Hardcover) für „Noch 3 Prozent".

    python3 stress/build/build_cover.py

Der Innenteil muss vorher gebaut sein — die Rückenbreite ergibt sich aus der
Seitenzahl. Aufbau und Maße wie narzisst/build/build_cover.py: Rasterbild bei
300 dpi als einzelnes Bild in einem PDF exakter Größe, ohne Transparenz.

Motiv: ein gläserner, fast leerer Akku. Unten glimmt der letzte Rest, darin
sitzt ein Mensch, den Kopf auf den Knien. Vollständig gezeichnet — kein Foto,
kein Bildgenerator. Liegt unter stress/cover/titelbild.png ein Foto, tritt
es an die Stelle der Zeichnung.
"""

import importlib.util
import io
import math
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "stress"
sys.path.insert(0, str(WURZEL / "buch" / "build"))

from build_cover import (BARCODE_LUFT_MM, BESCHNITT_MM,  # noqa: E402
                         BUCHDECKE_MM, HARDCOVER_MIN_SEITEN,
                         RUECKEN_PRO_SEITE_MM, RUECKENTEXT_AB_SEITEN, WRAP_MM,
                         barcodefeld, klappentext_laden, seitenzahl)


def _kopf_umschlag():
    """kopf/build/build_cover.py unter eigenem Namen laden — unter
    „build_cover" fände Python das Skript der Reihe in buch/build/."""
    pfad = WURZEL / "kopf" / "build" / "build_cover.py"
    spec = importlib.util.spec_from_file_location("kopf_cover", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


K = _kopf_umschlag()
DPI, PX_JE_MM, PT_JE_MM, SS = K.DPI, K.PX_JE_MM, K.PT_JE_MM, K.SS
mm, schrift, verlauf, leuchten = K.mm, K.schrift, K.verlauf, K.leuchten
zentriert, passend, umbrechen, ebene = (K.zentriert, K.passend, K.umbrechen,
                                        K.ebene)

FARBE = {
    "grund_oben": (8, 24, 33),
    "grund_unten": (13, 42, 52),
    "text": (246, 241, 233),
    "text_leise": (178, 204, 208),
    "akzent": (255, 122, 84),
    "voll": (92, 214, 160),
    "metall_hell": (168, 190, 196),
    "metall_tief": (52, 78, 88),
    "glas_oben": (20, 52, 64),
    "glas_unten": (12, 34, 43),
    "rand_oben": (150, 184, 192),
    "rand_unten": (66, 100, 110),
    "linie": (52, 92, 102),
}

HINWEIS = ("Kein medizinischer oder psychotherapeutischer Ratgeber und kein "
           "Ersatz für ärztliche Beratung oder Therapie. Bei akuter Gefahr: "
           "Notruf 112 · Telefonseelsorge 0800 111 0 111.")

# Deckungsgleich mit der Kurzbiografie in kdp-metadaten.md.
AUTOR_KURZ = ("Mark von Daak lebt in Wolfsburg und schreibt Ratgeber über die "
              "Themen, an denen Menschen im Alltag scheitern. Er ist kein "
              "Arzt oder Psychologe — dieses Buch übersetzt die "
              "Stressforschung in klare Worte.")


# Ab diesem Anteil der Höhe wird das Foto nach unten abgedunkelt, damit der
# Titel auf ruhigem Grund steht. Gerechnet ins Bild, nicht als transparente
# Ebene — die Druckdatei darf keine Transparenz enthalten.
ABDUNKELN_AB = 0.50


def titelbild_suchen():
    for endung in (".png", ".jpg", ".jpeg", ".webp"):
        pfad = BAND / "cover" / f"titelbild{endung}"
        if pfad.exists():
            return pfad
    return None


# Wo der Ausschnitt waagerecht sitzt, wenn das Foto breiter ist als die
# Vorderseite: 0 = linker Rand, 0,5 = Mitte. Etwas links der Mitte, damit
# Kopfteil und Kopf der schlafenden Person im Bild bleiben; das Fenster
# rechts bleibt trotzdem ganz sichtbar.
AUSSCHNITT_X = 0.3


def titelbild_einsetzen(bild, pfad, x0, breite, ueberblendung):
    """Wie kopf/build/build_cover.py, aber mit waagerechtem Anker."""
    foto = Image.open(pfad).convert("RGB")
    hoehe = bild.height
    faktor = max(breite / foto.width, hoehe / foto.height)
    if faktor > 1.05:
        print(f"  Titelbild wird um den Faktor {faktor:.2f} hochgerechnet "
              f"({foto.width} x {foto.height} px Vorlage).")
    foto = foto.resize((round(foto.width * faktor), round(foto.height * faktor)),
                       Image.LANCZOS)
    links = round((foto.width - breite) * AUSSCHNITT_X)
    oben = (foto.height - hoehe) // 2
    foto = foto.crop((links, oben, links + breite, oben + hoehe))
    maske = Image.new("L", (breite, hoehe), 255)
    z = ImageDraw.Draw(maske)
    for i in range(ueberblendung):
        z.line((i, 0, i, hoehe), fill=round(255 * i / ueberblendung))
    bild.paste(foto, (x0, 0), maske)


def abdunkeln(bild, x0, y0, b, h, grund):
    """Unterer Teil der Vorderseite läuft in den Grundton aus."""
    start = round(y0 + h * ABDUNKELN_AB)
    maske = Image.new("L", bild.size, 0)
    z = ImageDraw.Draw(maske)
    for y in range(start, bild.height):
        t = min(1.0, (y - start) / (h * 0.30))
        z.line((x0, y, x0 + b, y), fill=round(255 * 0.82 * t ** 1.3))
    bild.paste(grund, (0, 0), maske)


# --- Motiv -------------------------------------------------------------------
def kurve(punkte, schritte=14):
    """Geschlossene, glatte Kurve durch die Punkte (Catmull-Rom)."""
    n, aus = len(punkte), []
    for i in range(n):
        p0, p1, p2, p3 = (punkte[(i + k - 1) % n] for k in range(4))
        for s in range(schritte):
            u = s / schritte
            aus.append(tuple(
                0.5 * (2 * p1[k] + (p2[k] - p0[k]) * u
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u ** 2
                       + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * u ** 3)
                for k in (0, 1)))
    return aus


# Sitzende Figur im Profil, Blick nach rechts, Kopf auf den Knien. Einheiten:
# 1 = Sitzhöhe, Ursprung am Gesäß auf dem Boden, y nach oben.
RUMPF = [(-0.02, 0.0), (-0.12, 0.10), (-0.15, 0.30), (-0.10, 0.50),
         (0.02, 0.66), (0.16, 0.70), (0.26, 0.62), (0.26, 0.45),
         (0.20, 0.25), (0.20, 0.04), (0.10, 0.0)]
BEINE = [(0.06, 0.16), (0.00, 0.03), (0.14, 0.0), (0.27, 0.10),
         (0.42, 0.34), (0.48, 0.12), (0.47, 0.0), (0.66, 0.0),
         (0.70, 0.045), (0.60, 0.09), (0.60, 0.22), (0.57, 0.42),
         (0.50, 0.53), (0.40, 0.52), (0.24, 0.32)]
ARM = [(0.08, 0.58), (0.16, 0.62), (0.26, 0.52), (0.38, 0.36), (0.56, 0.32),
       (0.65, 0.33), (0.65, 0.27), (0.54, 0.24), (0.36, 0.27), (0.20, 0.40)]
KOPF = [(0.20, 0.72), (0.22, 0.83), (0.31, 0.89), (0.42, 0.87), (0.49, 0.78),
        (0.52, 0.70), (0.505, 0.64), (0.46, 0.585), (0.38, 0.565),
        (0.29, 0.60), (0.22, 0.65)]


HALS = [(0.06, 0.66), (0.15, 0.75), (0.24, 0.80), (0.34, 0.66), (0.28, 0.54),
        (0.16, 0.56)]


def figur_maske(groesse, x, y, hoehe):
    m = Image.new("L", groesse, 0)
    z = ImageDraw.Draw(m)
    for teil in (RUMPF, BEINE, ARM, HALS, KOPF):
        z.polygon([(x + px * hoehe, y - py * hoehe) for px, py in kurve(teil)],
                  fill=255)
    return m


def akku_zeichnen(breite, stand=0.03, figur=True):
    """Gläserner Akku als RGBA-Bild: fast leer, unten ein Rest Glut, darin
    eine sitzende Figur. `stand` ist die Füllhöhe von 0 bis 1."""
    b = breite * SS
    rand = round(b * 0.16)                 # Platz für den Lichtschein
    kb, kh = b - 2 * rand, round((b - 2 * rand) * 1.42)
    g = (b, kh + 2 * rand + round(kb * 0.09))
    x0, y0 = rand, rand + round(kb * 0.09)
    x1, y1 = x0 + kb, y0 + kh
    r, wand = round(kb * 0.13), round(kb * 0.030)
    luft = round(kb * 0.030)
    # Koralle bei leerem Akku, Mint bei vollem (nur im Video)
    f = max(0.0, min(1.0, (stand - 0.12) / 0.45))
    licht = tuple(round(p + (q - p) * f)
                  for p, q in zip(FARBE["akzent"], FARBE["voll"]))

    def rund(kasten, radius):
        m = Image.new("L", g, 0)
        ImageDraw.Draw(m).rounded_rectangle(kasten, radius=radius, fill=255)
        return m

    bild = ebene(g)
    aussen = rund((x0, y0, x1, y1), r)
    innen = rund((x0 + wand, y0 + wand, x1 - wand, y1 - wand), r - wand)
    # Pol
    pol = rund((x0 + kb * 0.34, y0 - kb * 0.075, x1 - kb * 0.34, y0 + r),
               round(kb * 0.03))
    metall = verlauf(g[0], g[1], FARBE["metall_hell"], FARBE["metall_tief"])
    bild.paste(metall, (0, 0), pol)
    # Glaskörper
    bild.paste(verlauf(g[0], g[1], FARBE["glas_oben"], FARBE["glas_unten"]),
               (0, 0), aussen)

    # Füllung
    boden = y1 - wand - luft
    raum = kh - 2 * (wand + luft)
    spiegel = round(boden - max(raum * stand, kb * 0.035))
    kammer = rund((x0 + wand + luft, y0 + wand + luft, x1 - wand - luft,
                   boden), r - wand - luft)
    glut = Image.new("L", g, 0)
    ImageDraw.Draw(glut).rectangle((0, spiegel, b, g[1]), fill=255)
    glut = ImageChops.multiply(glut, kammer)
    # Lichtschein der Glut nach oben, nur im Glas
    schein = Image.new("L", g, 0)
    zs = ImageDraw.Draw(schein)
    hoch = kh * 0.60
    for y in range(max(0, round(spiegel - hoch)), spiegel):
        t = max(0, 1 - (spiegel - y) / hoch)
        zs.line((0, y, b, y), fill=round(165 * t ** 2.1))
    bild.paste(licht, (0, 0), ImageChops.multiply(schein, innen))
    bild.paste(licht, (0, 0), glut)
    kern = ImageChops.multiply(
        ImageChops.offset(glut, 0, round(kb * 0.012)), glut)
    hell = tuple(round(c + (255 - c) * 0.45) for c in licht)
    linie = ImageChops.subtract(glut, kern)
    bild.paste(hell, (0, 0), linie)

    if figur:
        h_f = kh * 0.40
        fx = x0 + kb / 2 - 0.27 * h_f
        maske = figur_maske(g, fx, spiegel + kb * 0.004, h_f)
        # Gegenlicht: warme Kante unten und rechts, Körper bleibt dunkel
        bild.paste((9, 20, 27), (0, 0), maske)
        weich = maske.filter(ImageFilter.GaussianBlur(h_f * 0.020))
        versetzt = ImageChops.offset(weich, -round(h_f * 0.022),
                                     -round(h_f * 0.030))
        kante = ImageChops.multiply(ImageChops.subtract(maske, versetzt),
                                    maske)
        bild.paste(hell, (0, 0), kante.point(lambda v: min(255, v * 1.2)))

    # Glasrand: außen hell, innen dunkel, unten von der Glut gefärbt
    ring = ImageChops.subtract(aussen, innen)
    bild.paste(verlauf(g[0], g[1], FARBE["rand_oben"], FARBE["rand_unten"]),
               (0, 0), ring)
    unten = Image.new("L", g, 0)
    zu = ImageDraw.Draw(unten)
    for y in range(round(y1 - kh * 0.45), g[1]):
        t = (y - (y1 - kh * 0.45)) / (kh * 0.45)
        zu.line((0, y, b, y), fill=round(170 * min(1, max(0, t)) ** 1.6))
    bild.paste(licht, (0, 0), ImageChops.multiply(unten, ring))

    # Spiegelungen im Glas
    glanz = Image.new("L", g, 0)
    gz = ImageDraw.Draw(glanz)
    gz.rounded_rectangle((x0 + kb * 0.085, y0 + kb * 0.12, x0 + kb * 0.125,
                          y0 + kh * 0.62), radius=round(kb * 0.02), fill=95)
    gz.rounded_rectangle((x0 + kb * 0.15, y0 + kb * 0.12, x0 + kb * 0.162,
                          y0 + kh * 0.42), radius=round(kb * 0.006), fill=60)
    gz.rounded_rectangle((x1 - kb * 0.10, y0 + kb * 0.16, x1 - kb * 0.088,
                          y0 + kh * 0.50), radius=round(kb * 0.006), fill=50)
    bild.paste((214, 236, 240), (0, 0),
               glanz.filter(ImageFilter.GaussianBlur(kb * 0.004)))
    return bild.resize((breite, round(g[1] / SS)), Image.LANCZOS)


def motiv(bild, x0, y0, b, h, anteil=0.60):
    """Akku mittig im oberen Teil, dahinter und darunter sein Lichtschein."""
    akku = akku_zeichnen(round(b * anteil))
    sx = round(x0 + (b - akku.width) / 2)
    sy = round(y0 + h * 0.022)
    fuss = round(sy + akku.height * 0.885)
    leuchten(bild, (x0 + b // 2, sy + round(akku.height * 0.4)),
             round(b * 0.55), (28, 84, 96), 0.55)
    leuchten(bild, (x0 + b // 2, fuss), round(b * 0.44), (190, 74, 46), 0.55)
    bild.paste(akku, (sx, sy), akku)
    return fuss


# --- Seiten ------------------------------------------------------------------
def vorderseite(bild, x0, y0, b, h, cfg, foto=False, titel_y=None):
    lage = cfg.get("cover", {})
    if foto:
        titel_max = lage.get("titel_max_px", 200)
        y = y0 + h * (titel_y or lage.get("titel_y", 0.585))
    else:
        motiv_ende = motiv(bild, x0, y0, b, h)
        titel_max = 210
        y = motiv_ende + h * 0.045
    z = ImageDraw.Draw(bild)
    mitte = x0 + b / 2
    rand = b * 0.10

    zeilen = lage.get("titelzeilen") or [cfg["titel"]]
    font = passend(z, zeilen[:-1] or zeilen, "Black", titel_max, b - 2 * rand)
    letzte = schrift("Black", font.size * 1.42)
    for zeile in zeilen[:-1]:
        zentriert(z, zeile, mitte, y, font, FARBE["text"])
        y += font.size * 1.04
    zentriert(z, zeilen[-1], mitte, y - font.size * 0.02, letzte,
              FARBE["akzent"])
    y += letzte.size * 1.18

    z.rounded_rectangle((mitte - b * 0.07, y, mitte + b * 0.07, y + 9),
                        radius=4, fill=FARBE["akzent"])
    unter = schrift("Medium", b * 0.034)
    untertitel = lage.get("untertitelzeilen") or [cfg["untertitel"]]
    for i, zeile in enumerate(untertitel):
        zentriert(z, zeile, mitte, y + 52 + i * unter.size * 1.32, unter,
                  FARBE["text_leise"])
    unter_ende = y + 52 + (len(untertitel) - 1) * unter.size * 1.32 + unter.size

    autor = schrift("SemiBold", b * 0.036)
    ay = max(y0 + h * 0.915, unter_ende + 80)
    # KDP: Text mindestens 0,125 Zoll innerhalb der Trimmkante
    if ay + autor.size > y0 + h - mm(3.2) - 10:
        raise SystemExit("Titelblock reicht zu tief — Akku verkleinern "
                         "oder Titelschrift (titel_max) reduzieren.")
    zentriert(z, cfg["autor"].upper(), mitte, ay, autor, FARBE["text"],
              sperrung=autor.size * 0.22)


def rueckseite(bild, x0, y0, b, h, feld, kopf_meta, absaetze, punkte):
    z = ImageDraw.Draw(bild)
    rand = b * 0.11
    textbreite = b - 2 * rand
    links = x0 + rand
    fx, fy, fb, fh = feld   # Barcodefeld bleibt frei, ohne eigene Weißfläche

    klein = schrift("Regular", 26)
    hinweis = umbrechen(z, HINWEIS, klein, textbreite)
    hy = fy - mm(BARCODE_LUFT_MM) - len(hinweis) * 34
    for i, zeile in enumerate(hinweis):
        z.text((links, hy + i * 34), zeile, font=klein,
               fill=FARBE["text_leise"])

    y = y0 + rand * 1.1
    kopfzeile = schrift("ExtraBold", 74)
    saetze = [s.strip() for s in kopf_meta.get("schlagzeile", "")
              .replace("? ", "?|").replace(". ", ".|").split("|") if s.strip()]
    for satz in saetze:
        for zeile in umbrechen(z, satz, kopfzeile, textbreite):
            z.text((links, y), zeile, font=kopfzeile, fill=FARBE["akzent"])
            y += kopfzeile.size * 1.18
    y += 54

    fliess = schrift("Regular", 45)
    for absatz in absaetze:
        for zeile in umbrechen(z, absatz, fliess, textbreite):
            z.text((links, y), zeile, font=fliess, fill=FARBE["text"])
            y += fliess.size * 1.42
        y += 30

    y += 20
    fett, normal = schrift("Bold", 43), schrift("Regular", 43)
    for eintrag in punkte:
        r = 9
        z.ellipse((links, y + fett.size * 0.45 - r, links + 2 * r,
                   y + fett.size * 0.45 + r), fill=FARBE["akzent"])
        kopf, _, rest = eintrag.partition(": ")
        z.text((links + 48, y), kopf + ":", font=fett, fill=FARBE["text"])
        einzug = z.textlength(kopf + ": ", font=fett)
        zeilen = umbrechen(z, rest, normal, textbreite - 48 - einzug)
        for i, zeile in enumerate(zeilen):
            z.text((links + 48 + einzug, y), zeile, font=normal,
                   fill=FARBE["text_leise"])
            y += normal.size * 1.36
        y += 16

    titelzeile = schrift("SemiBold", 34)
    bio = schrift("Regular", 34)
    bio_zeilen = umbrechen(z, AUTOR_KURZ, bio, textbreite)
    ay = hy - 70 - titelzeile.size * 1.6 - len(bio_zeilen) * bio.size * 1.4
    z.line((links, ay - 44, links + textbreite, ay - 44),
           fill=FARBE["linie"], width=2)
    z.text((links, ay), "ÜBER DEN AUTOR", font=titelzeile,
           fill=FARBE["akzent"])
    for i, zeile in enumerate(bio_zeilen):
        z.text((links, ay + titelzeile.size * 1.6 + i * bio.size * 1.4),
               zeile, font=bio, fill=FARBE["text_leise"])

    if y > ay - 90:
        raise SystemExit("Rückseitentext reicht bis an den Autorenblock — "
                         "Klappentext kürzen.")


def cover_bauen(cfg, seiten, ziel_pdf, ziel_png, *, hardcover=False):
    """Taschenbuch oder Hardcover — die Unterschiede stehen in buch/README.md:
    18 mm Umschlagrand statt 3,175 mm Anschnitt, 9 mm mehr Rücken, Barcodefeld
    um das Scharnier nach innen, Rückentext unabhängig von der Seitenzahl."""
    import fitz

    sf = cfg["seitenformat"]
    trim_b, trim_h = mm(sf["breite_mm"]), mm(sf["hoehe_mm"])
    rand_mm = WRAP_MM if hardcover else BESCHNITT_MM
    anschnitt = mm(rand_mm)
    ruecken_mm = seiten * RUECKEN_PRO_SEITE_MM + (BUCHDECKE_MM if hardcover
                                                  else 0)
    ruecken = mm(ruecken_mm)
    gesamt_mm = (2 * sf["breite_mm"] + ruecken_mm + 2 * rand_mm,
                 sf["hoehe_mm"] + 2 * rand_mm)
    gesamt = (round(gesamt_mm[0] * PX_JE_MM), round(gesamt_mm[1] * PX_JE_MM))

    titelbild = titelbild_suchen()
    oben, unten = FARBE["grund_oben"], FARBE["grund_unten"]
    if titelbild:
        foto = Image.open(titelbild)
        oben, unten = K.randfarbe(foto, "oben"), K.randfarbe(foto, "unten")
        # Rückseite etwas aufhellen: Das Foto läuft unten in fast reines
        # Schwarz aus, und auf Schwarz wirkt der Klappentext hart.
        unten = tuple(max(c, w) for c, w in zip(unten, (14, 18, 24)))
    bild = verlauf(*gesamt, oben, unten)

    pt = 72 / DPI
    fx, fy, fb, fh = barcodefeld(anschnitt * pt, anschnitt * pt, trim_b * pt,
                                 hardcover=hardcover)
    feld = (round(fx / pt), round(gesamt[1] - (fy + fh) / pt),
            round(fb / pt), round(fh / pt))

    kopf_meta, absaetze, punkte = klappentext_laden(
        BAND / "cover" / "klappentext.md")
    rueckseite(bild, anschnitt, anschnitt, trim_b, trim_h, feld,
               kopf_meta, absaetze, punkte)

    mit_ruecken_text = hardcover or seiten >= RUECKENTEXT_AB_SEITEN
    if mit_ruecken_text:
        streifen = ebene((trim_h, ruecken))
        zs = ImageDraw.Draw(streifen)
        f = schrift("SemiBold", min(ruecken * 0.38, mm(5)))
        oberkante, _, _, unterkante = zs.textbbox((0, 0), cfg["titel"], font=f)
        zentriert(zs, f"{cfg['titel']}  ·  {cfg['autor']}", trim_h / 2,
                  (ruecken - (unterkante - oberkante)) / 2 - oberkante, f,
                  FARBE["text"])
        streifen = streifen.rotate(-90, expand=True)
        bild.paste(streifen, (anschnitt + trim_b, anschnitt), streifen)

    vorne = anschnitt + trim_b + ruecken
    if titelbild:
        titelbild_einsetzen(bild, titelbild, vorne, gesamt[0] - vorne,
                              ueberblendung=mm(6))
        abdunkeln(bild, vorne, anschnitt, gesamt[0] - vorne, trim_h, unten)
    vorderseite(bild, vorne, anschnitt, trim_b, trim_h, cfg,
                foto=bool(titelbild))

    bild.save(ziel_png.with_name(ziel_pdf.stem.replace("-druck", "") + ".png"))
    bild.resize((gesamt[0] // 4, gesamt[1] // 4), Image.LANCZOS).save(ziel_png)

    puffer = io.BytesIO()
    bild.save(puffer, format="JPEG", quality=95, dpi=(DPI, DPI))
    breite_pt, hoehe_pt = gesamt_mm[0] * PT_JE_MM, gesamt_mm[1] * PT_JE_MM
    pdf = fitz.open()
    seite = pdf.new_page(width=breite_pt, height=hoehe_pt)
    seite.insert_image(fitz.Rect(0, 0, breite_pt, hoehe_pt),
                       stream=puffer.getvalue())
    pdf.set_metadata({"title": f"{cfg['titel']} — Umschlag",
                      "producer": "", "creator": ""})
    pdf.save(str(ziel_pdf), garbage=4, deflate=True)

    return {"gesamt_mm": gesamt_mm, "ruecken_mm": ruecken_mm,
            "rand_mm": rand_mm, "ruecken_text": mit_ruecken_text,
            "px": gesamt, "titelbild": titelbild}


def main():
    cfg = yaml.safe_load((BAND / "stress.yaml").read_text(encoding="utf-8"))
    out = BAND / "out"
    seiten = seitenzahl(out / f"{cfg['slug']}-druck.pdf")

    for hardcover in (False, True):
        art = "Hardcover" if hardcover else "Taschenbuch"
        name = "cover-hardcover" if hardcover else "cover"
        if hardcover and seiten < HARDCOVER_MIN_SEITEN:
            print(f"\n{art}: übersprungen — KDP verlangt mindestens "
                  f"{HARDCOVER_MIN_SEITEN} Seiten, der Band hat {seiten}.")
            continue
        ziel = out / f"{name}-druck.pdf"
        vorschau_png = out / f"{name}-vorschau.png"
        masse = cover_bauen(cfg, seiten, ziel, vorschau_png,
                            hardcover=hardcover)
        b, h = masse["gesamt_mm"]
        randname = ("Umschlagrand um die Buchdecke" if hardcover
                    else "Anschnitt")
        print(f"\n{art} — Innenteil: {seiten} Seiten")
        print(f"Rückenbreite: {masse['ruecken_mm']:.2f} mm"
              f"  (Rückentext: {'ja' if masse['ruecken_text'] else 'nein'})")
        print(f"Umschlag gesamt: {b:.2f} x {h:.2f} mm "
              f"= {b/25.4:.3f} x {h/25.4:.3f} Zoll, inkl. "
              f"{masse['rand_mm']:.3f} mm {randname}"
              f", {masse['px'][0]} x {masse['px'][1]} px bei {DPI} dpi")
        print("Titelbild: " + (str(masse["titelbild"].relative_to(WURZEL))
                               if masse["titelbild"]
                               else "keins, Akku gezeichnet"))
        print(f"  → {ziel.relative_to(WURZEL)}  (zu KDP hochladen)")
        print(f"  → {vorschau_png.relative_to(WURZEL)}")


if __name__ == "__main__":
    main()
