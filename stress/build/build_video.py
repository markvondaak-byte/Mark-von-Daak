#!/usr/bin/env python3
"""Baut das Werbevideo zu „Noch 3 Prozent" (9:16, 1080 × 1920, 26 s).

    python3 stress/build/build_video.py

Vorher müssen Innenteil und Umschlag gebaut sein — das Buch-Mockup wird aus
stress/out/cover.png ausgeschnitten, der Akku kommt aus build_cover.py.

Gesetzt wird Bild für Bild mit Pillow und an ffmpeg gereicht (vier Prozesse
rechnen parallel); Bewegung, Textsprites und Mockup kommen aus
kopf/build/build_video.py. Jede Aussage steht so oder sinngemäß im Buch.
Keine Diagnosen, keine Heilversprechen.

Ablauf:
  1. 0–4 s    Uhrzeit 23:47, Akku-Symbol bei 3 %: „Dein Handy lädst du jeden
              Abend."
  2. 4–7 s    „Und dich?" — der gläserne Akku mit der sitzenden Figur.
  3. 7–12,5 s Die Liste im Kopf als Mitteilungen, eine nach der anderen.
  4. 12,5–16 s „Du bist nicht zu schwach. Es ist zu viel."
  5. 16–20 s  Was das Buch zeigt, dazu füllt sich der Akku.
  6. 20–26 s  Das Buch, „Jetzt erhältlich".

Das Video hat keine Tonspur. Musik aus der Bibliothek der jeweiligen Plattform
ist dort lizenziert; eine eigene Datei müsste eigens lizenziert sein.
"""

import importlib.util
import math
import multiprocessing as mp
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
BAND = WURZEL / "stress"
AUS = BAND / "out"


def _modul(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


KV = _modul("kopf_video", WURZEL / "kopf" / "build" / "build_video.py")
UC = _modul("stress_cover", BAND / "build" / "build_cover.py")
B, H, FPS = KV.B, KV.H, KV.FPS
DAUER = 26.0

TEXT, LEISE = UC.FARBE["text"], UC.FARBE["text_leise"]
AKZENT, VOLL = UC.FARBE["akzent"], UC.FARBE["voll"]
KV.AUS, KV.AKZENT, KV.TEXT = AUS, AKZENT, TEXT

schrift, fenster, aus_kubisch = KV.schrift, KV.fenster, KV.aus_kubisch
klemmen, einsetzen, einblenden = KV.klemmen, KV.einsetzen, KV.einblenden


def textbild(zeilen, groesse, schnitt="Black", farbe=TEXT, **kw):
    return KV.textbild(zeilen, groesse, schnitt, farbe, **kw)


def grund(farbe, mitte_y, staerke):
    bild = UC.verlauf(B, H, UC.FARBE["grund_oben"], UC.FARBE["grund_unten"])
    UC.leuchten(bild, (B // 2, mitte_y), 760, farbe, staerke)
    return bild.convert("RGBA")


def handy_akku(breite=330):
    """Das liegende Akku-Symbol, wie es am Bildschirmrand steht."""
    s = 3
    b, h = breite * s, round(breite * 0.46) * s
    bild = Image.new("RGBA", (b, h), (0, 0, 0, 0))
    z = ImageDraw.Draw(bild)
    koerper = b * 0.93
    z.rounded_rectangle((4, 4, koerper, h - 4), radius=h * 0.26,
                        outline=TEXT + (255,), width=round(h * 0.07))
    z.rounded_rectangle((koerper + h * 0.06, h * 0.33, b - 2, h * 0.67),
                        radius=h * 0.08, fill=TEXT + (255,))
    z.rounded_rectangle((h * 0.15, h * 0.15, h * 0.29, h * 0.85),
                        radius=h * 0.06, fill=AKZENT + (255,))
    return bild.resize((breite, h // s), Image.LANCZOS)


def mitteilung(titel, text, breite=900):
    """Mitteilung wie auf einem Sperrbildschirm, ohne Bezug zu einer App."""
    h, luft = 170, 40
    bild = Image.new("RGBA", (breite + 2 * luft, h + 2 * luft), (0, 0, 0, 0))
    m = Image.new("L", bild.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (luft, luft + 12, luft + breite, luft + h + 12), radius=42, fill=130)
    bild.paste((0, 0, 0, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(16)))
    z = ImageDraw.Draw(bild)
    z.rounded_rectangle((luft, luft, luft + breite, luft + h), radius=42,
                        fill=(34, 66, 77, 255))
    z.ellipse((luft + 38, luft + 52, luft + 104, luft + 118),
              fill=AKZENT + (255,))
    z.text((luft + 71, luft + 85), "!", font=schrift("Black", 46),
           fill=(13, 34, 43), anchor="mm")
    z.text((luft + 142, luft + 30), titel, font=schrift("Medium", 34),
           fill=LEISE)
    z.text((luft + 142, luft + 78), text, font=schrift("SemiBold", 48),
           fill=TEXT)
    return bild


class Video:
    def __init__(self):
        self.g_warm = grund((190, 74, 46), 980, 0.42)
        self.g_kalt = grund((28, 84, 96), 800, 0.75)
        self.g_voll = grund((40, 140, 110), 560, 0.42)

        # 1 — Hook
        self.uhr = textbild(["23:47"], 250, "Black")
        self.symbol = handy_akku()
        self.prozent = textbild(["3 %"], 120, farbe=AKZENT)
        self.s1 = textbild(["Dein Handy lädst", "du jeden Abend."], 104)
        # 2 — die Frage
        self.s2 = textbild(["Und dich?"], 190, farbe=AKZENT)
        # 3 — die Liste im Kopf
        self.s3kopf = textbild(["WAS IN DEINEM KOPF LÄUFT"], 44, "SemiBold",
                               AKZENT, sperrung=7)
        self.s3 = [mitteilung(a, b) for a, b in (
            ("Morgen, 9 Uhr", "Präsentation fertig machen"),
            ("Seit Wochen offen", "Zahnarzt anrufen"),
            ("Bis Montag", "Neue Turnschuhe kaufen"),
            ("21:04 Uhr", "Nur noch kurz die Mails"),
            ("Wie immer", "Nur noch diese Woche"))]
        # 4 — Wendung
        self.s4a = textbild(["Du bist nicht", "zu schwach."], 132)
        self.s4b = textbild(["Es ist", "zu viel."], 160, farbe=AKZENT)
        # 5 — Inhalte, der Akku füllt sich
        self.stufen = 32
        self.akku = [UC.akku_zeichnen(500, 0.03 + 0.77 * i / (self.stufen - 1),
                                      figur=False)
                     for i in range(self.stufen)]
        self.akku_figur = UC.akku_zeichnen(860, 0.03)
        self.s5kopf = textbild(["WAS DIESES BUCH DIR ZEIGT"], 42, "SemiBold",
                               VOLL, sperrung=6)
        self.s5 = [KV.punktzeile(z, 54) for z in (
            "Leise Warnzeichen erkennen",
            "Stromfresser im Alltag finden",
            "Abschalten nach Feierabend",
            "Freundlich Nein sagen")]
        # 6 — Abschluss
        buch = KV.buch_mockup(620)
        self.buch = buch.resize((round(buch.width * 0.92),
                                 round(buch.height * 0.92)), Image.LANCZOS)
        self.s6a = textbild(["JETZT ERHÄLTLICH"], 50, "SemiBold", AKZENT,
                            sperrung=9)
        self.s6b = textbild(["Taschenbuch · Hardcover · E-Book"], 52,
                            "ExtraBold")
        self.s6c = textbild(["bei Amazon"], 52, "Medium", LEISE)
        self.s6d = textbild(["MARK VON DAAK"], 42, "SemiBold", TEXT,
                            sperrung=10)

    def bild(self, t):
        bild = self.g_kalt.copy()
        einsetzen(bild, self.g_warm, 0, 0, fenster(t, 3.7, 16.2, 0.9, 0.7))
        einsetzen(bild, self.g_voll, 0, 0, fenster(t, 16.2, 20.4, 1.6, 0.6))

        # 1
        einblenden(bild, self.uhr, 470, t, 0.0, 3.8, hub=0)
        d = fenster(t, 0.5, 3.8)
        if d > 0:
            puls = 0.72 + 0.28 * math.cos((t - 0.5) * 5)
            einsetzen(bild, self.symbol, 230, 838, d * puls)
            einsetzen(bild, self.prozent, 170, 835, d)
        einblenden(bild, self.s1, 1130, t, 1.3, 3.8)

        # 2
        d = fenster(t, 3.9, 7.0, ein=0.8)
        if d > 0:
            einsetzen(bild, self.akku_figur, (B - 860) / 2,
                      170 - 12 * (t - 3.9), d)
        einblenden(bild, self.s2, 1390, t, 4.7, 7.0, hub=70)

        # 3 — Mitteilungen schieben sich übereinander
        einblenden(bild, self.s3kopf, 380, t, 7.2, 12.5, hub=30)
        for i, sprite in enumerate(self.s3):
            a = 7.5 + i * 0.75
            d = fenster(t, a, 12.5, ein=0.25, aus=0.4)
            if d > 0:
                schub = (1 - aus_kubisch((t - a) / 0.35)) * 90
                einsetzen(bild, sprite, (B - sprite.width) / 2,
                          490 + i * 205 + schub, d)

        # 4
        einblenden(bild, self.s4a, 620, t, 12.8, 16.0)
        einblenden(bild, self.s4b, 1000, t, 13.9, 16.0, hub=80)

        # 5
        d = fenster(t, 16.2, 20.3, ein=0.6)
        if d > 0:
            f = klemmen((t - 16.6) / 2.9)
            f = f * f * (3 - 2 * f)
            akku = self.akku[round(f * (self.stufen - 1))]
            einsetzen(bild, akku, (B - akku.width) / 2, 220, d)
        einblenden(bild, self.s5kopf, 1000, t, 16.4, 20.3, hub=30)
        for i, sprite in enumerate(self.s5):
            a = 16.8 + i * 0.6
            d = fenster(t, a, 20.3)
            if d > 0:
                schub = (1 - aus_kubisch((t - a) / 0.6)) * -70
                einsetzen(bild, sprite, schub, 1110 + i * 122, d)

        # 6
        d = fenster(t, 20.4, DAUER + 1, ein=0.7)
        if d > 0:
            auf = aus_kubisch((t - 20.4) / 1.0)
            y = 170 + (1 - auf) * 240 + math.sin((t - 20.4) * 1.5) * 7
            einsetzen(bild, self.buch, (B - self.buch.width) / 2, y, d)
        einblenden(bild, self.s6a, 1290, t, 21.3, DAUER + 1, hub=30)
        einblenden(bild, self.s6b, 1385, t, 21.7, DAUER + 1)
        einblenden(bild, self.s6c, 1470, t, 22.1, DAUER + 1)
        einblenden(bild, self.s6d, 1620, t, 22.7, DAUER + 1, hub=30)

        ergebnis = bild.convert("RGB")
        if t > DAUER - 0.6:
            ergebnis = Image.blend(ergebnis, Image.new("RGB", (B, H)),
                                   klemmen((t - (DAUER - 0.6)) / 0.6))
        return ergebnis


VIDEO = None


def rechne(n):
    return VIDEO.bild(n / FPS).tobytes()


def main():
    global VIDEO
    if not (AUS / "cover.png").exists():
        raise SystemExit("stress/out/cover.png fehlt — erst build_stress.py "
                         "und build_cover.py laufen lassen.")
    ziel = AUS / "werbevideo-9x16.mp4"
    VIDEO = Video()
    for sekunde in (3.0, 6.4, 12.0, 15.4, 19.6, 25.0):
        VIDEO.bild(sekunde).resize((B // 3, H // 3)).save(
            AUS / f"werbevideo-standbild-{sekunde:04.1f}s.png")
    befehl = ["ffmpeg", "-y", "-loglevel", "error",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}",
              "-r", str(FPS), "-i", "-",
              "-c:v", "libx264", "-preset", "medium", "-crf", "17",
              "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(ziel)]
    prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
    anzahl = round(DAUER * FPS)
    with mp.get_context("fork").Pool(4) as pool:
        for daten in pool.imap(rechne, range(anzahl), chunksize=4):
            prozess.stdin.write(daten)
    prozess.stdin.close()
    if prozess.wait() != 0:
        raise SystemExit("ffmpeg ist fehlgeschlagen.")
    print(f"{anzahl} Bilder, {DAUER:.0f} s, {B} x {H}, {FPS} fps")
    print(f"  → {ziel.relative_to(WURZEL)}  "
          f"({ziel.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
