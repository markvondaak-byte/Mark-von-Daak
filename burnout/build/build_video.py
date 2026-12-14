#!/usr/bin/env python3
"""Baut das Werbevideo zu „Ich funktioniere nur noch" (9:16, 1080 × 1920, 26 s).

    python3 burnout/build/build_video.py

Vorher müssen Innenteil und Umschlag gebaut sein — das Buch-Mockup wird aus
burnout/out/cover.png ausgeschnitten. Leitmotiv der ersten
Sekunden ist eine gezeichnete Zündschnur, die bis kurz vor ihr Ende abbrennt.

Gesetzt wird wie bei „Der Narzisst in meinem Bett" Bild für Bild mit Pillow
und direkt an ffmpeg gereicht; Bewegung, Textsprites und Mockup kommen aus
kopf/build/build_video.py. Kein KI-Video: Die Schrift soll scharf und
fehlerfrei sein, und jede Aussage im Video steht so oder sinngemäß im Buch.
Keine Diagnosen, keine Heilversprechen.

Ablauf:
  1. 0–4 s    Dunkel, die brennende Zündschnur, Fahrt auf den Funken:
              „Sieben Stunden geschlafen. Und trotzdem leer."  (Vorwort)
  2. 4–8 s    „Und wenn jemand fragt, wie es dir geht: ‚Viel zu tun.'" (Vorwort)
  3. 8–13 s   Kennst du das? Vier Sätze aus den Warnzeichen (Kapitel 3).
  4. 13–16 s  „Du bist nicht schwach. Du warst zu lange stark." (Klappentext,
              Schlusswort)
  5. 16–20 s  Was das Buch zeigt, vier Punkte.
  6. 20–26 s  Das Buch, Titel, „Jetzt erhältlich", Telefonseelsorge.

Das Video hat keine Tonspur. Musik aus der Bibliothek der jeweiligen
Plattform (Instagram, TikTok, YouTube) ist dort lizenziert; eine eigene Datei
müsste für Werbung eigens lizenziert sein.
"""

import importlib.util
import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "burnout"
AUS = BAND / "out"


def _kopf_video():
    pfad = WURZEL / "kopf" / "build" / "build_video.py"
    spec = importlib.util.spec_from_file_location("kopf_video", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


KV = _kopf_video()
B, H, FPS = KV.B, KV.H, KV.FPS
DAUER = 26.0

TEXT = (247, 240, 230)
LEISE = (204, 198, 206)
AKZENT = (244, 152, 74)
GRUND_OBEN = (14, 16, 26)
GRUND_UNTEN = (26, 16, 18)

# Das Mockup und die Stichpunkte aus kopf/build/build_video.py lesen diese
# Modulwerte erst beim Aufruf — so greifen Umschlag und Farbe dieses Titels.
KV.AUS = AUS
KV.AKZENT = AKZENT
KV.TEXT = TEXT

schrift, fenster, aus_kubisch = KV.schrift, KV.fenster, KV.aus_kubisch
klemmen, einsetzen, einblenden = KV.klemmen, KV.einsetzen, KV.einblenden


def textbild(zeilen, groesse, schnitt="Titel", farbe=TEXT, **kw):
    return KV.textbild(zeilen, groesse, schnitt, farbe, **kw)


# --- Bausteine ---------------------------------------------------------------
def _umschlag():
    pfad = BAND / "build" / "build_cover.py"
    spec = importlib.util.spec_from_file_location("burnout_cover", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


UC = _umschlag()
# Große Zeilen in der Titelschrift des Umschlags (DM Serif Display), der Rest
# in Inter — textbild() und punktzeile() lesen KV.schrift beim Aufruf.
KV.schrift = UC.schrift
schrift = UC.schrift


# --- Zündschnur ----------------------------------------------------------------
SCHNUR_FRISCH = (196, 158, 104)
SCHNUR_RILLE = (128, 94, 58)
SCHNUR_LICHT = (226, 196, 146)
SCHNUR_KOHLE = (34, 28, 28)
SCHNUR_ASCHE = (96, 90, 88)
FUNKE_GLUT = (255, 186, 92)
FUNKE_KERN = (255, 244, 214)

# Verlauf der Schnur im Bild (oben angezündet, unten das Ende); die Texte
# stehen darüber zwischen y 300 und 900.
SCHNUR_PUNKTE = [(1010, 1040), (900, 1110), (770, 1220), (790, 1370),
                 (640, 1480), (430, 1450), (260, 1520), (230, 1680),
                 (360, 1790), (520, 1830)]
SCHNUR_DICKE = 30
FUNKE_START, FUNKE_ENDE = 0.04, 0.86   # Anteil der Schnur, 0 s bis 8,4 s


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

    def __init__(self):
        self.weg = _catmull_rom(SCHNUR_PUNKTE)
        laengen = [0.0]
        for (x0, y0), (x1, y1) in zip(self.weg, self.weg[1:]):
            laengen.append(laengen[-1] + math.hypot(x1 - x0, y1 - y0))
        self.gesamt = laengen[-1]
        self.anteil = [l / self.gesamt for l in laengen]

        r = SCHNUR_DICKE / 2
        frisch = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        kohle = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        param = Image.new("L", (B, H), 0)
        schatten = Image.new("L", (B, H), 0)
        zf, zk = ImageDraw.Draw(frisch), ImageDraw.Draw(kohle)
        zp, zs = ImageDraw.Draw(param), ImageDraw.Draw(schatten)
        for (x, y), a in zip(self.weg, self.anteil):
            zs.ellipse((x - r + 10, y - r + 16, x + r + 10, y + r + 16),
                       fill=200)
            zf.ellipse((x - r, y - r, x + r, y + r), fill=SCHNUR_FRISCH)
            zk.ellipse((x - r * 0.86, y - r * 0.86, x + r * 0.86,
                        y + r * 0.86), fill=SCHNUR_KOHLE)
            zp.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2),
                       fill=max(1, round(a * 254)))
        # gedrehte Rillen und Glanzkante entlang der Schnur
        zufall = random.Random(7)
        abstand, gelaufen = 13.0, 0.0
        for (x0, y0), (x1, y1) in zip(self.weg, self.weg[1:]):
            seg = math.hypot(x1 - x0, y1 - y0)
            if seg == 0:
                continue
            tx, ty = (x1 - x0) / seg, (y1 - y0) / seg
            nx, ny = -ty, tx
            zf.line((x0 - nx * r * 0.45, y0 - ny * r * 0.45,
                     x1 - nx * r * 0.45, y1 - ny * r * 0.45),
                    fill=SCHNUR_LICHT, width=3)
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
                        fill=SCHNUR_RILLE, width=4)
                # Asche: helle Krümel auf der verkohlten Schnur
                for _ in range(2):
                    ax = mx + zufall.uniform(-r * 0.6, r * 0.6)
                    ay = my + zufall.uniform(-r * 0.6, r * 0.6)
                    g = zufall.uniform(1.0, 2.4)
                    zk.ellipse((ax - g, ay - g, ax + g, ay + g),
                               fill=SCHNUR_ASCHE)
        self.frisch, self.kohle, self.param = frisch, kohle, param
        self.schatten = schatten.filter(ImageFilter.GaussianBlur(12))

        self.glut = self._leuchten(620, FUNKE_GLUT, 0.85)
        self.hof = self._leuchten(1900, (130, 70, 32), 0.75)
        self.kern = self._leuchten(130, FUNKE_KERN, 1.0)
        self.rauch = self._leuchten(220, (150, 146, 150), 0.30)

        # Funkenflug: feste Liste, damit jedes Bild gleich ausfällt
        zufall = random.Random(2024)
        self.funken = []
        t0 = 0.0
        while t0 < 9.0:
            t0 += zufall.uniform(0.008, 0.03)
            w = zufall.uniform(0, 2 * math.pi)
            v = zufall.uniform(180, 520)
            self.funken.append((t0, math.cos(w) * v, math.sin(w) * v - 220,
                                zufall.uniform(0.25, 0.6),
                                zufall.uniform(2.0, 4.5)))
        self.rauchwolken = [(i * 0.22, zufall.uniform(-30, 30),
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
        f = klemmen(t / 8.4)
        f = f * 0.75 + aus_kubisch(f) * 0.25
        return FUNKE_START + (FUNKE_ENDE - FUNKE_START) * f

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
            bild.alpha_composite(wolke, (round(rx + versatz + alter * 40 - s / 2),
                                         round(ry - alter * 260 - s / 2)))

        glut = self.glut
        bild.alpha_composite(glut, (round(fx - glut.width / 2),
                                    round(fy - glut.height / 2)))
        z = ImageDraw.Draw(bild)
        for t0, vx, vy, leben, dicke in self.funken:
            alter = t - t0
            if alter < 0 or alter > leben or t0 > 8.4:
                continue
            sx, sy = self.punkt(self.anteil_bei(t0))
            x = sx + vx * alter
            y = sy + vy * alter + 900 * alter * alter
            hx = x - vx * 0.05
            hy = y - (vy + 1800 * alter) * 0.05
            rest = 1 - alter / leben
            farbe = (255, round(170 + 80 * rest), round(80 + 150 * rest),
                     round(255 * rest))
            z.line((hx, hy, x, y), fill=farbe, width=round(dicke))
        kern = self.kern
        bild.alpha_composite(kern, (round(fx - kern.width / 2),
                                    round(fy - kern.height / 2)))
        return bild


def lichtmaske(groesse, mitte, radius):
    m = Image.new("L", groesse, 0)
    x, y = mitte
    ImageDraw.Draw(m).ellipse((x - radius, y - radius, x + radius, y + radius),
                              fill=255)
    return m.filter(ImageFilter.GaussianBlur(radius * 0.45))


def flackern(t):
    """Ruhiges, unregelmäßiges Flackern zwischen etwa 0,75 und 1,0."""
    return 0.87 + 0.07 * math.sin(t * 7.3) + 0.04 * math.sin(t * 17.9 + 1.3) \
        + 0.02 * math.sin(t * 31.7)


def vignette():
    maske = Image.new("L", (B, H), 0)
    ImageDraw.Draw(maske).ellipse((-B * 0.35, -H * 0.18, B * 1.35, H * 1.18),
                                  fill=255)
    maske = maske.filter(ImageFilter.GaussianBlur(160))
    schwarz = Image.new("RGBA", (B, H), (0, 0, 0, 255))
    schwarz.putalpha(maske.point(lambda v: round((255 - v) * 0.85)))
    return schwarz


def filmkorn(anzahl=6, staerke=14):
    zufall = random.Random(112)
    bilder = []
    for _ in range(anzahl):
        klein = Image.new("L", (B // 2, H // 2))
        klein.putdata([128 + zufall.randint(-staerke, staerke)
                       for _ in range((B // 2) * (H // 2))])
        bilder.append(klein.resize((B, H), Image.NEAREST).convert("RGB"))
    return bilder


def gedanke(text, groesse=56):
    """Satz in einer dunklen, abgerundeten Karte — wie ein Gedanke."""
    f = schrift("Medium", groesse)
    messen = ImageDraw.Draw(Image.new("L", (1, 1)))
    breite = messen.textlength(text, font=f)
    pad_x, pad_y = 46, 30
    b, h = round(breite + 2 * pad_x), round(groesse * 1.25 + 2 * pad_y)
    bild = Image.new("RGBA", (b + 40, h + 50), (0, 0, 0, 0))
    schatten = Image.new("L", bild.size, 0)
    ImageDraw.Draw(schatten).rounded_rectangle((14, 22, b + 14, h + 22),
                                               radius=h / 2.4, fill=150)
    bild.paste((0, 0, 0, 255), (0, 0),
               schatten.filter(ImageFilter.GaussianBlur(16)))
    z = ImageDraw.Draw(bild)
    z.rounded_rectangle((0, 0, b, h), radius=h / 2.4, fill=(48, 40, 44, 255))
    z.rounded_rectangle((0, 0, 12, h), radius=6, fill=AKZENT + (255,))
    z.text((pad_x, pad_y - groesse * 0.06), text, font=f, fill=(240, 236, 232))
    return bild


# --- Video -------------------------------------------------------------------
class Video:
    def __init__(self):
        self.verlauf = KV.verlauf(GRUND_OBEN, GRUND_UNTEN).convert("RGBA")
        self.schnur = Zuendschnur()
        self.ruhig = self.schnur.bild(8.4, self.verlauf).filter(
            ImageFilter.GaussianBlur(24))
        self.ruhig = Image.blend(self.ruhig.convert("RGB"),
                                 Image.new("RGB", (B, H), GRUND_UNTEN),
                                 0.45).convert("RGBA")
        self.vignette = vignette()
        self.korn = filmkorn()
        self.buch = KV.buch_mockup(620)
        self.buch_klein = self.buch.resize(
            (round(self.buch.width * 0.80), round(self.buch.height * 0.80)),
            Image.LANCZOS)

        # Szene 1 — Hook
        self.s1a = textbild(["Sieben Stunden", "geschlafen."], 118)
        self.s1b = textbild(["Und trotzdem leer."], 104, farbe=AKZENT)
        # Szene 2 — die Antwort, die alle kennen
        self.s2a = textbild(["Und wenn jemand fragt,", "wie es dir geht:"], 70,
                            "SemiBold", LEISE)
        self.s2b = textbild(["„Viel zu tun.“"], 140, farbe=TEXT)
        # Szene 3 — Warnzeichen
        self.s3kopf = textbild(["KENNST DU DAS?"], 44, "SemiBold", AKZENT,
                               sperrung=9)
        self.s3 = [gedanke(z) for z in (
            "Das Wochenende reicht nicht mehr.",
            "Ich kann nicht abschalten.",
            "Nichts macht mehr Freude.",
            "Ich erkenne mich nicht wieder.")]
        # Szene 4 — Wendung
        self.s4a = textbild(["Du bist nicht", "schwach."], 132)
        self.s4b = textbild(["Du warst zu", "lange stark."], 132, farbe=AKZENT)
        # Szene 5 — Inhalte
        self.s5kopf = textbild(["WAS DIESES BUCH DIR ZEIGT"], 42, "SemiBold",
                               AKZENT, sperrung=6)
        self.s5 = [KV.punktzeile(z, 54) for z in (
            "Burnout früh erkennen",
            "Verstehen, was dich erschöpft",
            "Die Notbremse ziehen",
            "Den Weg zurück finden")]
        # Szene 6 — Abschluss
        self.s6a = textbild(["JETZT ERHÄLTLICH"], 48, "SemiBold", AKZENT,
                            sperrung=9)
        self.s6b = textbild(["Taschenbuch · Hardcover · E-Book"], 52,
                            "ExtraBold")
        self.s6c = textbild(["bei Amazon"], 52, "Medium", LEISE)
        self.s6d = textbild(["MARK VON DAAK"], 42, "SemiBold", TEXT,
                            sperrung=10)
        self.s6hilfe = textbild(
            ["In der Krise: Telefonseelsorge 0800 111 0 111"], 30,
            "Medium", (160, 156, 164))

    def schnurbild(self, t, zoom_bis=1.12):
        """Die abbrennende Zündschnur mit einer langsamen Fahrt auf den
        Funken."""
        szene = self.schnur.bild(t, self.verlauf)
        f = klemmen(t / 8.4)
        f = aus_kubisch(f) * 0.8 + f * 0.2
        zoom = 1.0 + (zoom_bis - 1.0) * f
        fb, fh = B / zoom, H / zoom
        fx, fy = self.schnur.punkt(self.schnur.anteil_bei(t))
        mx = B / 2 + (fx - B / 2) * 0.5 * f
        my = H / 2 + (fy - H / 2) * 0.35 * f
        x0 = min(max(mx - fb / 2, 0), B - fb)
        y0 = min(max(my - fh / 2, 0), H - fh)
        return szene.resize((B, H), Image.BILINEAR,
                            box=(x0, y0, x0 + fb, y0 + fh))

    def bild(self, t):
        bild = self.verlauf.copy()
        d_schnur = fenster(t, 0.0, 8.4, ein=0.01, aus=0.9)
        if d_schnur > 0:
            einsetzen(bild, self.schnurbild(t), 0, 0, d_schnur)
            einsetzen(bild, self.vignette, 0, 0, d_schnur)
        d_grund = fenster(t, 7.6, 20.4, ein=0.9, aus=0.8)
        einsetzen(bild, self.ruhig, 0, 0, d_grund)

        # Szene 1 — Text oben, die Zündschnur brennt unten
        einblenden(bild, self.s1a, 300, t, 0.5, 4.0, hub=40)
        einblenden(bild, self.s1b, 610, t, 1.6, 4.0)

        # Szene 2
        einblenden(bild, self.s2a, 300, t, 4.3, 8.0, hub=30)
        einblenden(bild, self.s2b, 520, t, 5.1, 8.0, hub=70)

        # Szene 3: Gedanken erscheinen nacheinander
        einblenden(bild, self.s3kopf, 560, t, 8.4, 13.0, hub=30)
        ankunft = [8.8, 9.7, 10.6, 11.5]
        for i, (sprite, a) in enumerate(zip(self.s3, ankunft)):
            d = fenster(t, a, 13.0, ein=0.25, aus=0.4)
            if d <= 0:
                continue
            pop = aus_kubisch((t - a) / 0.3)
            skal = 0.86 + 0.14 * pop
            s = sprite.resize((max(1, round(sprite.width * skal)),
                               max(1, round(sprite.height * skal))),
                              Image.BILINEAR)
            y = 700 + i * 220 + (1 - pop) * 40
            einsetzen(bild, s, (B - s.width) / 2, y, d)

        # Szene 4
        einblenden(bild, self.s4a, 700, t, 13.2, 16.2)
        einblenden(bild, self.s4b, 1060, t, 14.2, 16.2, hub=80)

        # Szene 5
        einblenden(bild, self.s5kopf, 700, t, 16.4, 20.2, hub=30)
        for i, sprite in enumerate(self.s5):
            d = fenster(t, 16.8 + i * 0.6, 20.2)
            if d > 0:
                schub = (1 - aus_kubisch((t - 16.8 - i * 0.6) / 0.6)) * -70
                einsetzen(bild, sprite, schub - 10, 830 + i * 130, d)

        # Szene 6: Buch schwebt ein, Kauf-Hinweis
        d6 = fenster(t, 20.3, DAUER + 1, ein=0.7)
        if d6 > 0:
            auf = aus_kubisch((t - 20.3) / 1.0)
            schweben = math.sin((t - 20.3) * 1.5) * 7
            y = 150 + (1 - auf) * 240 + schweben
            einsetzen(bild, self.buch_klein,
                      (B - self.buch_klein.width) / 2, y, d6)
        einblenden(bild, self.s6a, 1225, t, 21.2, DAUER + 1, hub=30)
        einblenden(bild, self.s6b, 1320, t, 21.6, DAUER + 1)
        einblenden(bild, self.s6c, 1405, t, 22.0, DAUER + 1)
        einblenden(bild, self.s6d, 1560, t, 22.6, DAUER + 1, hub=30)
        einblenden(bild, self.s6hilfe, 1760, t, 23.2, DAUER + 1, hub=20)

        ergebnis = bild.convert("RGB")
        korn = self.korn[int(t * 12) % len(self.korn)]
        ergebnis = Image.blend(ergebnis, korn, 0.03)
        if t > DAUER - 0.6:
            ergebnis = Image.blend(ergebnis, Image.new("RGB", (B, H)),
                                   klemmen((t - (DAUER - 0.6)) / 0.6))
        if t < 0.4:
            ergebnis = Image.blend(Image.new("RGB", (B, H)), ergebnis,
                                   klemmen(t / 0.4))
        return ergebnis


def main():
    pflicht = AUS / "cover.png"
    if not pflicht.exists():
        raise SystemExit(f"{pflicht.relative_to(WURZEL)} fehlt — erst "
                         "build_burnout.py und build_cover.py laufen lassen.")
    ziel = AUS / "werbevideo-9x16.mp4"
    video = Video()
    befehl = ["ffmpeg", "-y", "-loglevel", "error",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}",
              "-r", str(FPS), "-i", "-",
              "-c:v", "libx264", "-preset", "slow", "-crf", "18",
              "-pix_fmt", "yuv420p", "-movflags", "+faststart",
              str(ziel)]
    prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
    anzahl = round(DAUER * FPS)
    for n in range(anzahl):
        prozess.stdin.write(video.bild(n / FPS).tobytes())
    prozess.stdin.close()
    if prozess.wait() != 0:
        raise SystemExit("ffmpeg ist fehlgeschlagen.")

    for sekunde in (3.2, 7.2, 12.6, 15.6, 19.6, 25.0):
        video.bild(sekunde).resize((B // 3, H // 3)).save(
            AUS / f"werbevideo-standbild-{sekunde:04.1f}s.png")
    print(f"{anzahl} Bilder, {DAUER:.0f} s, {B} x {H}, {FPS} fps")
    print(f"  → {ziel.relative_to(WURZEL)}  "
          f"({ziel.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
