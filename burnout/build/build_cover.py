#!/usr/bin/env python3
"""Baut die KDP-Umschläge (Taschenbuch und Hardcover) für „Ich funktioniere
nur noch".

    python3 burnout/build/build_cover.py

Der Innenteil muss vorher gebaut sein — die Rückenbreite ergibt sich aus der
Seitenzahl. Anschnitt, Rückenformel, Hardcover-Maße und Barcodefeld kommen aus
buch/build/build_cover.py, die Bild- und Textwerkzeuge aus
kopf/build/build_cover.py. Gesetzt wird direkt als Rasterbild bei 300 dpi und
als einzelnes Bild in ein PDF exakter Größe gelegt: keine Schriften, keine
Transparenz, keine Ebenen.

Motiv: eine heruntergebrannte Kerze auf einem Messingteller mit kleiner
Flamme — ausgebrannt, aber nicht erloschen. Gezeichnet mit Pillow. Liegt
unter burnout/cover/titelbild.png ein Foto (etwa aus Higgsfield), trägt
stattdessen das Foto die Vorderseite.
"""

import importlib.util
import io
import math
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "burnout"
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
mm, verlauf, leuchten = K.mm, K.verlauf, K.leuchten

# Schriften: Titel in DM Serif Display, Untertitel in Lora (beide SIL Open
# Font License, Dateien und Lizenzen unter burnout/build/schriften/), alles
# andere in Inter wie bei den übrigen Titeln. Die Schnitte „Titel" und
# „Untertitel" werden auch in kopf/build/build_cover.py eingehängt, damit
# passend() den Titel in der richtigen Schrift ausmisst.
SCHRIFTEN = Path(__file__).resolve().parent / "schriften"
EIGENE = {"Titel": ("DMSerifDisplay-Regular.ttf", 1.0),
          "Untertitel": ("Lora-Regular.ttf", 1.1)}
_inter = K.schrift


def schrift(schnitt, groesse):
    if schnitt in EIGENE:
        datei, faktor = EIGENE[schnitt]
        return ImageFont.truetype(str(SCHRIFTEN / datei),
                                  round(groesse * faktor))
    return _inter(schnitt, groesse)


K.schrift = schrift
zentriert, passend, umbrechen, ebene = (K.zentriert, K.passend, K.umbrechen,
                                        K.ebene)

FARBE = {
    "grund_oben": (18, 22, 36),
    "grund_unten": (40, 26, 30),
    "text": (247, 240, 230),
    "text_leise": (204, 198, 206),
    "akzent": (244, 152, 74),
    "linie": (92, 74, 84),
    "licht": (120, 64, 30),
    "flamme": (250, 164, 60),
    "flamme_kern": (255, 244, 214),
    "messing_hell": (214, 172, 104),
    "messing": (150, 108, 52),
    "messing_tief": (74, 50, 26),
    "wachs_hell": (246, 236, 216),
    "wachs_tief": (150, 128, 110),
    "wachs_oben": (226, 206, 176),
    "wachs_mulde": (250, 222, 170),
}

HINWEIS = ("Kein medizinischer oder psychotherapeutischer Ratgeber und kein "
           "Ersatz für ärztliche Untersuchung oder Therapie. In der Krise: "
           "Telefonseelsorge 0800 111 0 111 · Notruf 112.")

# Deckungsgleich mit der Kurzbiografie in kdp-metadaten.md.
AUTOR_KURZ = ("Mark von Daak lebt in Wolfsburg und schreibt Ratgeber über die "
              "Themen, an denen Menschen im Alltag scheitern. Er ist kein "
              "Arzt und kein Psychologe — dieses Buch übersetzt Forschung "
              "und Praxis in klare Worte.")


# Farben, wenn das Foto den Umschlag trägt: kühles Blaugrau statt Aubergine,
# damit Rücken und Rückseite zum Foto passen. Rosé bleibt als Akzent — der
# einzige warme Ton auf dem Umschlag.
FOTO_FARBE = {
    "text_leise": (196, 206, 218),
    "linie": (72, 88, 106),
}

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
def quer_verlauf(groesse, links, rechts, hell, tief, licht_bei):
    """Waagerechter Verlauf wie bei einem Zylinder: am hellsten bei
    licht_bei (0 = links, 1 = rechts), zu den Rändern dunkler."""
    breite = max(1, round(rechts - links))
    zeile = Image.new("RGB", (breite, 1))
    for x in range(breite):
        t = x / breite
        f = max(0.0, 1 - abs(t - licht_bei) * 1.35)
        zeile.putpixel((x, 0), tuple(round(d + (w - d) * f)
                                     for w, d in zip(hell, tief)))
    bild = Image.new("RGB", groesse, tief)
    bild.paste(zeile.resize((breite, groesse[1])), (round(links), 0))
    return bild


def kerze_zeichnen(breite):
    """Heruntergebrannte Kerze auf einem Messingteller, mit kleiner Flamme —
    ausgebrannt, aber noch nicht erloschen. Als RGBA-Bild."""
    b = breite * SS
    h = round(b * 0.84)
    bild = ebene((round(b), h))
    groesse = bild.size
    mx = b / 2

    # Teller: flache Ellipse mit Rand, Messing im Verlauf
    ty, tb, th = h * 0.84, b * 0.92, b * 0.15
    teller = (mx - tb / 2, ty - th / 2, mx + tb / 2, ty + th / 2)
    m = Image.new("L", groesse, 0)
    ImageDraw.Draw(m).ellipse((teller[0], teller[1] + th * 0.22, teller[2],
                               teller[3] + th * 0.22), fill=255)
    bild.paste(FARBE["messing_tief"], (0, 0), m)
    m = Image.new("L", groesse, 0)
    ImageDraw.Draw(m).ellipse(teller, fill=255)
    bild.paste(quer_verlauf(groesse, teller[0], teller[2],
                            FARBE["messing_hell"], FARBE["messing"], 0.35),
               (0, 0), m)
    z = ImageDraw.Draw(bild)
    k = th * 0.16
    z.ellipse((teller[0] + k * 2, teller[1] + k, teller[2] - k * 2,
               teller[3] - k), outline=FARBE["messing_tief"] + (255,),
              width=round(b * 0.004))

    # Kerzenstumpf: kurzer Zylinder, links heller als rechts
    kb, kh = b * 0.40, b * 0.22
    unten = ty - th * 0.05
    oben = unten - kh
    links, rechts = mx - kb / 2, mx + kb / 2
    deckel = kb * 0.22
    # Wachspfütze auf dem Teller
    z.ellipse((links - kb * 0.16, unten - deckel * 0.55, rechts + kb * 0.10,
               unten + deckel * 0.75), fill=FARBE["wachs_oben"] + (255,))
    z.ellipse((links - kb * 0.10, unten - deckel * 0.45, rechts + kb * 0.04,
               unten + deckel * 0.55), fill=FARBE["wachs_hell"] + (255,))
    wachs = quer_verlauf(groesse, links, rechts, FARBE["wachs_hell"],
                         FARBE["wachs_tief"], 0.30)
    m = Image.new("L", groesse, 0)
    zm = ImageDraw.Draw(m)
    zm.rectangle((links, oben, rechts, unten), fill=255)
    zm.ellipse((links, unten - deckel / 2, rechts, unten + deckel / 2),
               fill=255)
    zm.ellipse((links, oben - deckel / 2, rechts, oben + deckel / 2), fill=255)
    bild.paste(wachs, (0, 0), m)
    # Wachstropfen, die über den Rand gelaufen sind: heller als die Wand,
    # rechts eine feine Schattenkante, unten eine runde Perle
    tropfen_ebene = ebene(groesse)
    zt = ImageDraw.Draw(tropfen_ebene)
    for x, laenge, dicke in ((-0.02, 0.62, 0.10), (0.20, 0.38, 0.07),
                             (0.52, 0.80, 0.085), (0.83, 0.48, 0.09)):
        x0 = links + kb * x
        d = kb * dicke
        y1 = oben + kh * laenge
        zt.rounded_rectangle((x0 + d * 0.18, oben, x0 + d * 1.18, y1),
                             radius=d / 2, fill=FARBE["wachs_tief"] + (150,))
        zt.rounded_rectangle((x0, oben, x0 + d, y1), radius=d / 2,
                             fill=FARBE["wachs_oben"] + (255,))
        zt.ellipse((x0 - d * 0.12, y1 - d * 1.15, x0 + d * 1.12, y1 + d * 0.05),
                   fill=FARBE["wachs_oben"] + (255,))
        zt.rounded_rectangle((x0 + d * 0.22, oben, x0 + d * 0.45, y1 - d * 0.6),
                             radius=d / 4, fill=FARBE["wachs_hell"] + (200,))
    bild.alpha_composite(tropfen_ebene.filter(ImageFilter.GaussianBlur(b * 0.0015)))
    # Oberseite: geschmolzene Mulde, etwas dunkler und glänzend
    z.ellipse((links, oben - deckel / 2, rechts, oben + deckel / 2),
              fill=FARBE["wachs_oben"] + (255,))
    z.ellipse((links + kb * 0.12, oben - deckel * 0.32, rechts - kb * 0.12,
               oben + deckel * 0.32), fill=FARBE["wachs_mulde"] + (255,))
    # Docht, leicht gebogen
    docht = [(mx, oben), (mx + b * 0.004, oben - b * 0.03),
             (mx + b * 0.012, oben - b * 0.055)]
    z.line(docht, fill=(24, 18, 16, 255), width=round(b * 0.009),
           joint="curve")

    # Flamme: Tropfenform, außen Glut, innen fast weiß, unten ein Hauch Blau
    fx, fy = mx + b * 0.012, oben - b * 0.05
    fh, fw = b * 0.25, b * 0.085

    def tropfen(skal, versatz=0.0):
        p = []
        for i in range(60):
            w = 2 * math.pi * i / 60
            s = math.sin(w)
            yy = -math.cos(w)               # -1 oben, +1 unten
            breite_t = (1 - (1 - (yy + 1) / 2) ** 1.6) ** 0.5
            p.append((fx + s * fw * skal * breite_t + versatz * (1 - yy) * fw,
                      fy - fh * skal * (1 - yy) / 2 * 1.0 + fh * 0.04))
        return p

    glut = ebene(groesse)
    ImageDraw.Draw(glut).polygon(tropfen(1.0, 0.10), fill=FARBE["flamme"] + (255,))
    glut = glut.filter(ImageFilter.GaussianBlur(b * 0.006))
    bild.alpha_composite(glut)
    kern = ebene(groesse)
    ImageDraw.Draw(kern).polygon(tropfen(0.58, 0.06),
                                 fill=FARBE["flamme_kern"] + (255,))
    kern = kern.filter(ImageFilter.GaussianBlur(b * 0.008))
    bild.alpha_composite(kern)
    blau = ebene(groesse)
    r = fw * 0.32
    ImageDraw.Draw(blau).ellipse((fx - r, fy - r * 1.2, fx + r, fy + r * 0.2),
                                 fill=(110, 140, 220, 90))
    bild.alpha_composite(blau.filter(ImageFilter.GaussianBlur(b * 0.006)))

    return bild.resize((breite, round(h / SS)), Image.LANCZOS), \
        ((fx) / SS, (fy - fh * 0.45) / SS)


def motiv(bild, x0, y0, b, h):
    breite = round(b * 0.60)
    kerze, flamme = kerze_zeichnen(breite)
    sx = round(x0 + (b - kerze.width) / 2)
    sy = round(y0 + h * 0.10)
    fx, fy = sx + flamme[0], sy + flamme[1]
    # warmes Licht um die Flamme, ins Bild gerechnet
    leuchten(bild, (round(fx), round(fy)), round(b * 0.46), FARBE["licht"],
             0.55)
    leuchten(bild, (round(fx), round(fy)), round(b * 0.14), FARBE["flamme"],
             0.35)
    alpha = kerze.split()[3].filter(ImageFilter.GaussianBlur(20))
    bild.paste((4, 4, 8), (sx + 10, sy + 30), alpha.point(lambda v: v * 0.5))
    bild.paste(kerze, (sx, sy), kerze)
    return sy + kerze.height


# --- Seiten ------------------------------------------------------------------
def vorderseite(bild, x0, y0, b, h, cfg, foto=False, titel_y=None):
    lage = cfg.get("cover", {})
    if foto:
        titel_max = lage.get("titel_max_px", 200)
        y = y0 + h * (titel_y or lage.get("titel_y", 0.585))
    else:
        motiv_ende = motiv(bild, x0, y0, b, h)
        titel_max = 230
        y = max(motiv_ende + h * 0.035, y0 + h * 0.47)
    z = ImageDraw.Draw(bild)
    mitte = x0 + b / 2
    rand = b * 0.10

    zeilen = lage.get("titelzeilen") or [cfg["titel"]]
    font = passend(z, zeilen[:-1] or zeilen, "Titel", titel_max, b - 2 * rand)
    letzte = schrift("Titel", font.size * 1.22)
    for zeile in zeilen[:-1]:
        zentriert(z, zeile, mitte, y, font, FARBE["text"])
        y += font.size * 1.04
    zentriert(z, zeilen[-1], mitte, y - font.size * 0.02, letzte,
              FARBE["akzent"])
    y += letzte.size * 1.18

    z.rounded_rectangle((mitte - b * 0.07, y, mitte + b * 0.07, y + 9),
                        radius=4, fill=FARBE["akzent"])
    unter = schrift("Untertitel", b * 0.034)
    untertitel = lage.get("untertitelzeilen") or [cfg["untertitel"]]
    for i, zeile in enumerate(untertitel):
        zentriert(z, zeile, mitte, y + 52 + i * unter.size * 1.32, unter,
                  FARBE["text_leise"])
    unter_ende = y + 52 + (len(untertitel) - 1) * unter.size * 1.32 + unter.size

    autor = schrift("SemiBold", b * 0.036)
    ay = max(y0 + h * 0.915, unter_ende + 80)
    # KDP: Text mindestens 0,125 Zoll innerhalb der Trimmkante
    if ay + autor.size > y0 + h - mm(3.2) - 10:
        raise SystemExit("Titelblock reicht zu tief — Motiv verkleinern "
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
    kopfzeile = schrift("Titel", 80)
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
        FARBE.update(FOTO_FARBE)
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
        f = schrift("Titel", min(ruecken * 0.42, mm(5.5)))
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
    cfg = yaml.safe_load((BAND / "burnout.yaml").read_text(encoding="utf-8"))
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
                               else "keins, Kerze gezeichnet"))
        print(f"  → {ziel.relative_to(WURZEL)}  (zu KDP hochladen)")
        print(f"  → {vorschau_png.relative_to(WURZEL)}")


if __name__ == "__main__":
    main()
