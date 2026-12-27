#!/usr/bin/env python3
"""Baut das Werbevideo zu „Nur noch dieses eine Mal" (9:16, 1080 × 1920, 25 s).

    python3 sucht/build/build_video.py

Vorher müssen Innenteil und Umschlag gebaut sein — das Buch-Mockup wird aus
sucht/out/cover.png ausgeschnitten. Werkzeuge aus kopf/build/build_video.py,
Kreidestriche aus sucht/build/build_cover.py. Kein KI-Video, keine Tonspur.
Jede Aussage steht so oder sinngemäß im Buch.

Ablauf:
  1. 0–8 s     Vier Kreidestriche, zu jedem ein Satz: „Nur noch dieses eine
               Glas / dieser eine Einsatz / diese eine Tablette / Video."
  2. 8–11,5 s  Die Wand füllt sich: „Und morgen hörst du auf."
  3. 11,5–15 s „Das ist keine Schwäche. So arbeitet Sucht."
  4. 15–19,5 s Was das Buch zeigt, vier Punkte.
  5. 19,5–25 s Das Buch, „Jetzt erhältlich", Hinweis auf die Hotline.

Die Bilder werden auf mehrere Prozesse verteilt und in der richtigen
Reihenfolge an ffmpeg gereicht.
"""

import importlib.util
import math
import multiprocessing as mp
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "sucht"
AUS = BAND / "out"


def _laden(pfad, name):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


KV = _laden(WURZEL / "kopf" / "build" / "build_video.py", "sucht_video_basis")
UC = _laden(BAND / "build" / "build_cover.py", "sucht_umschlag")
B, H, FPS = KV.B, KV.H, KV.FPS
DAUER = 25.0

TEXT, LEISE = UC.V.FARBE["text"], UC.V.FARBE["text_leise"]
AKZENT = UC.V.FARBE["akzent"]
KV.AUS, KV.AKZENT, KV.TEXT = AUS, AKZENT, TEXT
fenster, aus_kubisch, klemmen = KV.fenster, KV.aus_kubisch, KV.klemmen
einsetzen, einblenden = KV.einsetzen, KV.einblenden


def textbild(zeilen, groesse, schnitt="Black", farbe=TEXT, **kw):
    return KV.textbild(zeilen, groesse, schnitt, farbe, **kw)


def kreide(p0, p1, dicke, keim, farbe=UC.KREIDE):
    """Ein Strich als zugeschnittenes Sprite: (Bild, x, y, Achse)."""
    rand = round(dicke * 2 + 30)
    x0, y0 = min(p0[0], p1[0]) - rand, min(p0[1], p1[1]) - rand
    x1, y1 = max(p0[0], p1[0]) + rand, max(p0[1], p1[1]) + rand
    maske = Image.new("L", (round(x1 - x0), round(y1 - y0)), 0)
    UC.strich(ImageDraw.Draw(maske), (p0[0] - x0, p0[1] - y0),
              (p1[0] - x0, p1[1] - y0), dicke, random.Random(keim))
    a = np.asarray(maske, dtype=np.float32) * UC.koernung(maske.size, keim, 0.95)
    bild = Image.new("RGBA", maske.size, farbe + (0,))
    bild.putalpha(Image.fromarray(a.astype(np.uint8)))
    quer = abs(p1[0] - p0[0]) > abs(p1[1] - p0[1])
    return bild, x0, y0, quer


def strich_setzen(bild, sprite, anteil, deckung=1.0):
    """Den Strich zu einem Teil gezogen zeigen — von oben bzw. links."""
    s, x, y, quer = sprite
    if anteil <= 0 or deckung <= 0:
        return
    if anteil < 1:
        s = s.crop((0, 0, max(1, round(s.width * anteil)), s.height) if quer
                   else (0, 0, s.width, max(1, round(s.height * anteil))))
    einsetzen(bild, s, x, y, deckung)


class Video:
    def __init__(self):
        self.grund = KV.verlauf(UC.V.FARBE["grund_oben"],
                                UC.V.FARBE["grund_unten"]).convert("RGBA")
        z = random.Random(8)
        # Szene 1: vier große Striche
        self.gross = [kreide((285 + i * 170 + z.uniform(-12, 18), 330),
                             (285 + i * 170, 860 + z.uniform(-20, 20)), 34,
                             40 + i) for i in range(4)]
        self.quer = kreide((190, 760), (900, 440), 34, 50)
        self.oben = textbild(["Nur noch"], 104)
        self.s1 = [textbild([a, b], 118, farbe=AKZENT) for a, b in (
            ("dieses eine", "Glas."), ("dieser eine", "Einsatz."),
            ("diese eine", "Tablette."), ("dieses eine", "Video."))]
        # Szene 2: die volle Wand, in der Reihenfolge des Zählens
        self.wand = []
        for r in range(9):
            for g in range(5):
                gx, uy = 70 + g * 204, 210 + r * 205
                for i in range(4):
                    x = gx + i * 36 + z.uniform(-4, 4)
                    self.wand.append(kreide((x + z.uniform(-7, 9), uy - 140),
                                            (x, uy + z.uniform(-8, 8)), 11,
                                            r * 100 + g * 10 + i))
                self.wand.append(kreide((gx - 24, uy - 26), (gx + 130, uy - 116),
                                        11, r * 100 + g * 10 + 5))
        self.wandvoll = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        for s in self.wand:
            strich_setzen(self.wandvoll, s, 1)
        self.schleier = Image.new("L", (B, H), 0)
        ImageDraw.Draw(self.schleier).ellipse((-260, 620, B + 260, 1300),
                                              fill=235)
        dunkel = Image.new("RGBA", (B, H), UC.V.FARBE["grund_unten"] + (255,))
        dunkel.putalpha(self.schleier.filter(ImageFilter.GaussianBlur(110)))
        self.schleier = dunkel
        self.s2 = textbild(["Und morgen", "hörst du auf."], 136)
        # Szene 3
        self.s3a = textbild(["Das ist keine", "Schwäche."], 128)
        self.s3b = textbild(["So arbeitet", "Sucht."], 156, farbe=AKZENT)
        # Szene 4
        self.s4kopf = textbild(["WAS DIESES BUCH DIR ZEIGT"], 42, "SemiBold",
                               AKZENT, sperrung=6)
        self.s4 = [KV.punktzeile(t, 52) for t in (
            "Wo Gewohnheit zur Sucht wird",
            "Warum Willenskraft nicht reicht",
            "Wie du sicher aufhörst",
            "Was Angehörigen hilft")]
        # Szene 5
        buch = KV.buch_mockup(640)
        self.buch = buch.resize((round(buch.width * 0.82),
                                 round(buch.height * 0.82)), Image.LANCZOS)
        self.licht = KV.lichtschein(640)
        self.s5a = textbild(["JETZT ERHÄLTLICH"], 48, "SemiBold", AKZENT,
                            sperrung=9)
        self.s5b = textbild(["Taschenbuch · Hardcover · E-Book"], 52,
                            "ExtraBold")
        self.s5c = textbild(["bei Amazon"], 52, "Medium", LEISE)
        self.s5d = textbild(["MARK VON DAAK"], 42, "SemiBold", TEXT,
                            sperrung=10)
        self.s5e = textbild(["Hilfe: Sucht & Drogen Hotline 01806 31 30 31 "
                             "(0,20 € pro Anruf)"], 30, "Medium",
                            (150, 168, 176))

    def bild(self, t):
        bild = self.grund.copy()
        # Szene 1
        d1 = fenster(t, 0.0, 8.0, ein=0.01, aus=0.4)
        if d1 > 0:
            for i, s in enumerate(self.gross):
                strich_setzen(bild, s, klemmen((t - 0.25 - i * 1.85) / 0.22), d1)
            strich_setzen(bild, self.quer, klemmen((t - 7.35) / 0.2), d1)
            einblenden(bild, self.oben, 1050, t, 0.1, 7.9, hub=0)
            for i, s in enumerate(self.s1):
                a = 0.35 + i * 1.85
                einblenden(bild, s, 1180, t, a, a + (1.8 if i < 3 else 2.0),
                           hub=36)
        # Szene 2 und Hintergrund der Szenen 3 und 4
        if 7.9 < t < 19.8:
            f = klemmen((t - 8.0) / 2.2) ** 1.7
            n = f * len(self.wand)
            d = 0.75 if t < 11.4 else 0.75 - 0.58 * klemmen((t - 11.4) / 0.6)
            d *= 1 - klemmen((t - 19.3) / 0.5)
            if n >= len(self.wand):
                einsetzen(bild, self.wandvoll, 0, 0, d)
            else:
                for i, s in enumerate(self.wand[:int(n) + 1]):
                    strich_setzen(bild, s, klemmen(n - i), d)
            einsetzen(bild, self.schleier, 0, 0,
                      klemmen((t - 9.0) / 0.6) * (1 - klemmen((t - 11.2) / 0.5)))
        einblenden(bild, self.s2, 800, t, 9.2, 11.5)
        # Szene 3
        einblenden(bild, self.s3a, 620, t, 11.8, 15.0)
        einblenden(bild, self.s3b, 980, t, 12.9, 15.0, hub=80)
        # Szene 4
        einblenden(bild, self.s4kopf, 660, t, 15.2, 19.5, hub=30)
        for i, sprite in enumerate(self.s4):
            a = 15.6 + i * 0.6
            d = fenster(t, a, 19.5)
            if d > 0:
                schub = (1 - aus_kubisch((t - a) / 0.6)) * -70
                einsetzen(bild, sprite, schub - 40, 800 + i * 130, d)
        # Szene 5
        d5 = fenster(t, 19.6, DAUER + 1, ein=0.6)
        if d5 > 0:
            einsetzen(bild, self.licht, (B - self.licht.width) / 2, 40,
                      0.5 * d5)
            auf = aus_kubisch((t - 19.6) / 1.0)
            y = 150 + (1 - auf) * 240 + math.sin((t - 19.6) * 1.5) * 7
            einsetzen(bild, self.buch, (B - self.buch.width) / 2, y, d5)
        einblenden(bild, self.s5a, 1240, t, 20.4, DAUER + 1, hub=30)
        einblenden(bild, self.s5b, 1335, t, 20.8, DAUER + 1)
        einblenden(bild, self.s5c, 1420, t, 21.2, DAUER + 1)
        einblenden(bild, self.s5d, 1570, t, 21.7, DAUER + 1, hub=30)
        einblenden(bild, self.s5e, 1740, t, 22.2, DAUER + 1, hub=20)

        ergebnis = bild.convert("RGB")
        if t > DAUER - 0.5:
            ergebnis = Image.blend(ergebnis, Image.new("RGB", (B, H)),
                                   klemmen((t - (DAUER - 0.5)) / 0.5))
        return ergebnis


_video = None


def _starten():
    global _video
    _video = Video()


def _bild(n):
    return _video.bild(n / FPS).tobytes()


def main():
    if not (AUS / "cover.png").exists():
        raise SystemExit("sucht/out/cover.png fehlt — erst build_sucht.py und "
                         "build_cover.py laufen lassen.")
    ziel = AUS / "werbevideo-9x16.mp4"
    prozess = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", f"{B}x{H}", "-r", str(FPS), "-i", "-", "-c:v",
         "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(ziel)], stdin=subprocess.PIPE)
    anzahl = round(DAUER * FPS)
    with mp.Pool(max(1, mp.cpu_count() - 1), _starten) as pool:
        for daten in pool.imap(_bild, range(anzahl), chunksize=4):
            prozess.stdin.write(daten)
    prozess.stdin.close()
    if prozess.wait() != 0:
        raise SystemExit("ffmpeg ist fehlgeschlagen.")
    print(f"{anzahl} Bilder, {DAUER:.0f} s, {B} x {H}, {FPS} fps → "
          f"{ziel.relative_to(WURZEL)} "
          f"({ziel.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
