#!/usr/bin/env python3
"""Baut das Werbevideo zu „Ich funktioniere nur noch" (9:16, 1080 × 1920, 26 s).

    python3 burnout/build/build_video.py

Vorher müssen Innenteil und Umschlag gebaut sein — das Buch-Mockup wird aus
burnout/out/cover.png ausgeschnitten. Leitmotiv ist die gezeichnete Kerze vom
Umschlag (burnout/build/build_cover.py), deren Flamme im Video flackert.

Gesetzt wird wie bei „Der Narzisst in meinem Bett" Bild für Bild mit Pillow
und direkt an ffmpeg gereicht; Bewegung, Textsprites und Mockup kommen aus
kopf/build/build_video.py. Kein KI-Video: Die Schrift soll scharf und
fehlerfrei sein, und jede Aussage im Video steht so oder sinngemäß im Buch.
Keine Diagnosen, keine Heilversprechen.

Ablauf:
  1. 0–4 s    Dunkel, die Kerze, langsame Fahrt auf die Flamme:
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


def kerzenszene():
    """Großes Standbild: Kerze unten in der Mitte auf dunklem Grund, dazu die
    Lage der Flamme. Groß genug für eine langsame Fahrt auf die Flamme."""
    gross_b, gross_h = round(B * 1.6), round(H * 1.6)
    bild = KV.verlauf(GRUND_OBEN, GRUND_UNTEN).resize((gross_b, gross_h))
    kerze, flamme = UC.kerze_zeichnen(round(gross_b * 0.42))
    x = (gross_b - kerze.width) // 2
    y = round(gross_h * 0.56)
    bild = bild.convert("RGBA")
    bild.alpha_composite(kerze, (x, y))
    return bild, (x + flamme[0], y + flamme[1])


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
        self.szene, self.flamme = kerzenszene()
        g = self.szene.size
        self.licht_gross = lichtmaske(g, self.flamme, round(g[0] * 0.36))
        self.licht_klein = lichtmaske(g, self.flamme, round(g[0] * 0.11))
        self.ruhig = self.szene.resize((B, H), Image.LANCZOS).filter(
            ImageFilter.GaussianBlur(24))
        self.ruhig = Image.blend(self.ruhig.convert("RGB"),
                                 Image.new("RGB", (B, H), GRUND_UNTEN),
                                 0.45).convert("RGBA")
        self.verlauf = KV.verlauf(GRUND_OBEN, GRUND_UNTEN).convert("RGBA")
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

    def kerzenbild(self, t, start, dauer, zoom_bis=1.30):
        """Ausschnitt der Kerzenszene mit flackerndem Licht, Fahrt auf die
        Flamme."""
        f = klemmen((t - start) / dauer)
        f = aus_kubisch(f) * 0.8 + f * 0.2
        szene = self.szene.copy()
        stark = flackern(t)
        szene.paste(UC.FARBE["licht"], (0, 0),
                    self.licht_gross.point(lambda v: round(v * 0.55 * stark)))
        szene.paste(UC.FARBE["flamme"], (0, 0),
                    self.licht_klein.point(lambda v: round(v * 0.40 * stark)))
        gb, gh = szene.size
        zoom = 1.0 + (zoom_bis - 1.0) * f
        fh = gh / 1.6 / zoom
        fb = fh * B / H
        mx = gb / 2 + (self.flamme[0] - gb / 2) * f
        my = gh * 0.47 + (self.flamme[1] - gh * 0.47) * f * 0.5
        x0 = min(max(mx - fb / 2, 0), gb - fb)
        y0 = min(max(my - fh / 2, 0), gh - fh)
        return szene.resize((B, H), Image.BILINEAR,
                            box=(x0, y0, x0 + fb, y0 + fh))

    def bild(self, t):
        bild = self.verlauf.copy()
        d_kerze = fenster(t, 0.0, 8.4, ein=0.01, aus=0.9)
        if d_kerze > 0:
            einsetzen(bild, self.kerzenbild(t, 0.0, 8.4), 0, 0, d_kerze)
            einsetzen(bild, self.vignette, 0, 0, d_kerze)
        d_grund = fenster(t, 7.6, 20.4, ein=0.9, aus=0.8)
        einsetzen(bild, self.ruhig, 0, 0, d_grund)

        # Szene 1 — Text oben, die Kerze steht unten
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
