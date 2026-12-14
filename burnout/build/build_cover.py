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

Motiv: eine fast abgebrannte Zündschnur — lange verkohlt, nur noch ein
kurzes Stück übrig, an der Spitze der Funke. Gezeichnet mit Pillow; dieselbe
Zeichnung brennt im Werbevideo (build_video.py) ab. Liegt
unter burnout/cover/titelbild.png ein Foto (etwa aus Higgsfield), trägt
stattdessen das Foto die Vorderseite.
"""

import importlib.util
import io
import math
import random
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
SCHNUR_FRISCH = (196, 158, 104)
SCHNUR_RILLE = (128, 94, 58)
SCHNUR_LICHT = (226, 196, 146)
SCHNUR_KOHLE = (34, 28, 28)
SCHNUR_ASCHE = (96, 90, 88)
FUNKE_GLUT = (255, 186, 92)
FUNKE_KERN = (255, 244, 214)

# Verläufe der Schnur, als Anteil von Breite und Höhe der Fläche, auf die sie
# gezeichnet wird (der erste Punkt ist das angezündete Ende).
# Video 1080 × 1920: unten im Bild, die Texte stehen darüber.
SCHNUR_VIDEO = [(1010 / 1080, 1040 / 1920), (900 / 1080, 1110 / 1920),
                (770 / 1080, 1220 / 1920), (790 / 1080, 1370 / 1920),
                (640 / 1080, 1480 / 1920), (430 / 1080, 1450 / 1920),
                (260 / 1080, 1520 / 1920), (230 / 1080, 1680 / 1920),
                (360 / 1080, 1790 / 1920), (520 / 1080, 1830 / 1920)]
# Umschlag: im oberen Teil der Vorderseite, von rechts oben hereinkommend.
SCHNUR_UMSCHLAG = [(1.08, 0.10), (0.86, 0.16), (0.66, 0.30), (0.70, 0.52),
                   (0.52, 0.66), (0.30, 0.58), (0.20, 0.74), (0.34, 0.90),
                   (0.56, 0.94)]


def _catmull_rom(punkte, schritte=60):
    p = [punkte[0]] + punkte + [punkte[-1]]
    weg = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in range(schritte):
            u = s / schritte
            weg.append(tuple(
                0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * u
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u ** 3)
                for k in (0, 1)))
    weg.append(punkte[-1])
    return weg


class Zuendschnur:
    """Eine gezeichnete Zündschnur, die von oben nach unten abbrennt: vorn
    die frische, gedrehte Schnur, dahinter verkohlt und zu Asche zerfallen,
    an der Spitze der Funke mit Glut, Funkenflug und etwas Rauch."""

    def __init__(self, breite, hoehe, punkte, start=0.04, ende=0.86,
                 dauer=8.4, hof=0.75):
        B, H = breite, hoehe
        self.groesse = (B, H)
        k = self.k = breite / 1080          # Maßstab gegenüber dem Video
        self.start, self.ende, self.dauer = start, ende, dauer
        self.weg = _catmull_rom([(x * B, y * H) for x, y in punkte],
                                schritte=round(60 * max(1, k)))
        laengen = [0.0]
        for (x0, y0), (x1, y1) in zip(self.weg, self.weg[1:]):
            laengen.append(laengen[-1] + math.hypot(x1 - x0, y1 - y0))
        self.gesamt = laengen[-1]
        self.anteil = [l / self.gesamt for l in laengen]

        r = 15 * k
        frisch = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        kohle = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        param = Image.new("L", (B, H), 0)
        schatten = Image.new("L", (B, H), 0)
        zf, zk = ImageDraw.Draw(frisch), ImageDraw.Draw(kohle)
        zp, zs = ImageDraw.Draw(param), ImageDraw.Draw(schatten)
        for (x, y), a in zip(self.weg, self.anteil):
            zs.ellipse((x - r + 10 * k, y - r + 16 * k, x + r + 10 * k,
                        y + r + 16 * k),
                       fill=200)
            zf.ellipse((x - r, y - r, x + r, y + r), fill=SCHNUR_FRISCH)
            zk.ellipse((x - r * 0.86, y - r * 0.86, x + r * 0.86,
                        y + r * 0.86), fill=SCHNUR_KOHLE)
            zp.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2),
                       fill=max(1, round(a * 254)))
        # gedrehte Rillen und Glanzkante entlang der Schnur
        zufall = random.Random(7)
        abstand, gelaufen = 13.0 * k, 0.0
        for (x0, y0), (x1, y1) in zip(self.weg, self.weg[1:]):
            seg = math.hypot(x1 - x0, y1 - y0)
            if seg == 0:
                continue
            tx, ty = (x1 - x0) / seg, (y1 - y0) / seg
            nx, ny = -ty, tx
            zf.line((x0 - nx * r * 0.45, y0 - ny * r * 0.45,
                     x1 - nx * r * 0.45, y1 - ny * r * 0.45),
                    fill=SCHNUR_LICHT, width=max(1, round(3 * k)))
            gelaufen += seg
            while gelaufen >= abstand:
                gelaufen -= abstand
                f = 1 - gelaufen / seg
                mx, my = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                # schräge Rille: um ca. 35° gegen die Querrichtung gedreht
                dx = nx * 0.82 + tx * 0.57
                dy = ny * 0.82 + ty * 0.57
                zf.line((mx - dx * r * 0.95, my - dy * r * 0.95,
                         mx + dx * r * 0.95, my + dy * r * 0.95),
                        fill=SCHNUR_RILLE, width=max(1, round(4 * k)))
                # Asche: helle Krümel auf der verkohlten Schnur
                for _ in range(2):
                    ax = mx + zufall.uniform(-r * 0.6, r * 0.6)
                    ay = my + zufall.uniform(-r * 0.6, r * 0.6)
                    g = zufall.uniform(1.0, 2.4) * k
                    zk.ellipse((ax - g, ay - g, ax + g, ay + g),
                               fill=SCHNUR_ASCHE)
        self.frisch, self.kohle, self.param = frisch, kohle, param
        self.schatten = schatten.filter(ImageFilter.GaussianBlur(12 * k))

        self.glut = self._leuchten(round(620 * k), FUNKE_GLUT, 0.85)
        self.hof = self._leuchten(round(1900 * k), (130, 70, 32), hof)
        self.kern = self._leuchten(round(130 * k), FUNKE_KERN, 1.0)
        self.rauch = self._leuchten(round(220 * k), (150, 146, 150), 0.30)

        # Funkenflug: feste Liste, damit jedes Bild gleich ausfällt
        zufall = random.Random(2024)
        self.funken = []
        t0 = 0.0
        while t0 < 9.0:
            t0 += zufall.uniform(0.008, 0.03)
            w = zufall.uniform(0, 2 * math.pi)
            v = zufall.uniform(180, 520) * k
            self.funken.append((t0, math.cos(w) * v, math.sin(w) * v - 220 * k,
                                zufall.uniform(0.25, 0.6),
                                zufall.uniform(2.0, 4.5) * k))
        self.rauchwolken = [(i * 0.22, zufall.uniform(-30, 30) * k,
                             zufall.uniform(0.9, 1.4)) for i in range(45)]

    @staticmethod
    def _leuchten(durchmesser, farbe, staerke):
        m = Image.new("L", (durchmesser, durchmesser), 0)
        d = durchmesser
        ImageDraw.Draw(m).ellipse((d * 0.34, d * 0.34, d * 0.66, d * 0.66),
                                  fill=255)
        m = m.filter(ImageFilter.GaussianBlur(d * 0.095))
        bild = Image.new("RGBA", (d, d), farbe + (0,))
        bild.putalpha(m.point(lambda v: round(v * staerke)))
        return bild

    def anteil_bei(self, t):
        f = min(max(t / self.dauer, 0.0), 1.0)
        f = f * 0.75 + (1 - (1 - f) ** 3) * 0.25
        return self.start + (self.ende - self.start) * f

    def punkt(self, a):
        for i in range(1, len(self.anteil)):
            if self.anteil[i] >= a:
                a0, a1 = self.anteil[i - 1], self.anteil[i]
                f = 0 if a1 == a0 else (a - a0) / (a1 - a0)
                (x0, y0), (x1, y1) = self.weg[i - 1], self.weg[i]
                return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        return self.weg[-1]

    def bild(self, t, grund):
        """Zeichnet die Szene zum Zeitpunkt t auf eine Kopie von grund."""
        B, H, k = *self.groesse, self.k
        bild = grund.copy()
        a = self.anteil_bei(t)
        fx, fy = self.punkt(a)
        flackern_ = 0.85 + 0.09 * math.sin(t * 23.0) + 0.06 * math.sin(t * 41.3)
        hof = self.hof.copy()
        hof.putalpha(hof.getchannel("A").point(lambda v: round(v * flackern_)))
        bild.alpha_composite(hof, (round(fx - hof.width / 2),
                                   round(fy - hof.height / 2)))
        bild.paste((0, 0, 0), (0, 0), self.schatten)

        schwelle = round(a * 254)
        verbrannt = self.param.point(lambda v: 255 if 0 < v <= schwelle else 0)
        schnur = self.frisch.copy()
        schnur.paste(self.kohle, (0, 0),
                     Image.composite(self.kohle.getchannel("A"),
                                     Image.new("L", (B, H), 0), verbrannt))
        # verbranntes Stück ohne frische Ränder
        rand = Image.composite(Image.new("L", (B, H), 0),
                               self.frisch.getchannel("A"), verbrannt)
        alpha = Image.composite(self.kohle.getchannel("A"), rand, verbrannt)
        schnur.putalpha(alpha)
        bild.alpha_composite(schnur)

        # Rauch steigt vom Weg des Funkens auf
        for start, versatz, groesse in self.rauchwolken:
            alter = t - start
            if alter < 0 or alter > 2.4:
                continue
            ra = self.anteil_bei(start)
            rx, ry = self.punkt(ra)
            s = round(self.rauch.width * groesse * (0.5 + alter * 0.6))
            wolke = self.rauch.resize((s, s))
            staerke = math.sin(math.pi * alter / 2.4) * 0.9
            wolke.putalpha(wolke.getchannel("A").point(
                lambda v: round(v * staerke)))
            bild.alpha_composite(wolke, (round(rx + versatz + alter * 40 * k - s / 2),
                                         round(ry - alter * 260 * k - s / 2)))

        glut = self.glut
        bild.alpha_composite(glut, (round(fx - glut.width / 2),
                                    round(fy - glut.height / 2)))
        z = ImageDraw.Draw(bild)
        for t0, vx, vy, leben, dicke in self.funken:
            alter = t - t0
            if alter < 0 or alter > leben or t0 > self.dauer:
                continue
            sx, sy = self.punkt(self.anteil_bei(t0))
            x = sx + vx * alter
            y = sy + vy * alter + 900 * k * alter * alter
            hx = x - vx * 0.05
            hy = y - (vy + 1800 * k * alter) * 0.05
            rest = 1 - alter / leben
            farbe = (255, round(170 + 80 * rest), round(80 + 150 * rest),
                     round(255 * rest))
            z.line((hx, hy, x, y), fill=farbe, width=round(dicke))
        kern = self.kern
        bild.alpha_composite(kern, (round(fx - kern.width / 2),
                                    round(fy - kern.height / 2)))
        return bild


def motiv(bild, x0, y0, b, h):
    """Die fast abgebrannte Zündschnur im oberen Teil der Vorderseite —
    lange verkohlt, nur noch ein kurzes Stück übrig, an der Spitze der
    Funke. Gezeichnet auf den doppelt vergrößerten Hintergrund der ganzen
    Vorderseite und wieder verkleinert: glatte Kanten, und das Licht des
    Funkens läuft ohne Kante in den Grund aus."""
    SS = 2
    box = (round(x0), round(y0), round(x0 + b), round(y0 + h))
    grund = bild.crop(box).convert("RGBA")
    gb, gh = grund.width * SS, grund.height * SS
    oben, hoehe = 0.045, 0.42
    punkte = [(x, oben + y * hoehe) for x, y in SCHNUR_UMSCHLAG]
    schnur = Zuendschnur(gb, gh, punkte, start=0.715, ende=0.73, dauer=1.0,
                         hof=0.55)
    gross = schnur.bild(0.98, grund.resize((gb, gh), Image.BICUBIC))
    bild.paste(gross.resize(grund.size, Image.LANCZOS).convert("RGB"),
               box[:2])
    return y0 + h * (oben + hoehe)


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
    y += letzte.size * 1.30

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
                               else "keins, Zündschnur gezeichnet"))
        print(f"  → {ziel.relative_to(WURZEL)}  (zu KDP hochladen)")
        print(f"  → {vorschau_png.relative_to(WURZEL)}")


if __name__ == "__main__":
    main()
