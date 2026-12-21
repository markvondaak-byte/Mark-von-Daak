#!/usr/bin/env python3
"""Baut die Posts für Woche 1 des Content-Plans (marketing/content-plan-4-wochen.md).

    python3 marketing/build/woche1.py

Vorher müssen die Umschläge gebaut sein (kopf/out/cover.png,
dopamin/out/cover.png, narzisst/out/cover.png); das Cover von „Chaos mit
System“ liegt unter marketing/assets/, weil das Buch auf einem anderen Branch
gebaut wird.

Ausgabe unter marketing/out/woche1/:

  2026-12-28-reel-kopf-schlaegt-kalorien.mp4      Reel, 9:16, ohne Ton
  2026-12-28-reel-kopf-schlaegt-kalorien-titelbild.jpg
  2026-12-30-karussell-dopamin/01.jpg … 08.jpg     1080 × 1350
  2027-01-01-reel-chaos-mit-system.mp4
  2027-01-01-reel-chaos-mit-system-titelbild.jpg
  2027-01-03-karussell-narzisst/01.jpg … 08.jpg

Alle Texte stehen wortgleich im Content-Plan und stammen aus den Büchern.
Jedes Motiv, auf dem ein KI-generiertes Cover zu sehen ist, trägt sichtbar
„KI-generiert“; die Videos zusätzlich in den Metadaten.
"""

import importlib.util
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
AUS = WURZEL / "marketing" / "out" / "woche1"


def _laden(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


# Bausteine der bisherigen Trailer: Bewegung, kinetische Schrift, Lichtpunkte,
# Lichtschein, Spiegelung, Filmkorn, Vignette.
DT = _laden("dopamin_trailer", WURZEL / "dopamin" / "build" / "build_trailer.py")
KV, NV = DT.KV, DT.NV
schrift = KV.schrift
fenster, aus_kubisch, klemmen, einsetzen = (KV.fenster, KV.aus_kubisch,
                                            KV.klemmen, KV.einsetzen)

B, H, FPS = 1080, 1920, 30
KB, KH = 1080, 1350                     # Karussell, 4:5

# --- Bücher -------------------------------------------------------------------
BUECHER = {
    "kopf": {
        "titel": "Kopf schlägt Kalorien",
        "umschlag": WURZEL / "kopf" / "out" / "cover.png",
        "oben": (13, 24, 41), "unten": (27, 45, 70),
        "text": (246, 242, 234), "leise": (184, 197, 212),
        "akzent": (247, 176, 62),
    },
    "dopamin": {
        "titel": "Die Dopamin-Lüge",
        "umschlag": WURZEL / "dopamin" / "out" / "cover.png",
        "oben": (27, 26, 58), "unten": (14, 13, 34),
        "text": (242, 241, 248), "leise": (172, 168, 204),
        "akzent": (168, 158, 255),
    },
    "adhs": {
        "titel": "Chaos mit System",
        "front": WURZEL / "marketing" / "assets" / "cover-chaos-mit-system.jpg",
        "oben": (29, 41, 55), "unten": (15, 22, 31),
        "text": (240, 243, 248), "leise": (170, 182, 196),
        "akzent": (222, 150, 96),
    },
    "narzisst": {
        "titel": "Der Narzisst in meinem Bett",
        "umschlag": WURZEL / "narzisst" / "out" / "cover.png",
        "oben": (22, 26, 33), "unten": (8, 10, 14),
        "text": (247, 238, 232), "leise": (196, 206, 218),
        "akzent": (240, 168, 150),
    },
}

HILFE = "Bei Gewalt: Notruf 110 · Hilfetelefon 116 016"


def vorderseite(buch):
    """Vorderseite in 2:3 — aus dem Umschlag geschnitten (6 × 9 Zoll, 300 dpi)."""
    if "front" in buch:
        return Image.open(buch["front"]).convert("RGB")
    u = Image.open(buch["umschlag"]).convert("RGB")
    a = round(3.175 / 25.4 * 300)
    w, _ = u.size
    return u.crop((w - a - 1800, a, w - a, a + 2700))


def mockup(front, breite):
    """Stehendes Buch mit Falz, Glanz und Schlagschatten (wie KV.buch_mockup)."""
    hoehe = round(breite * front.height / front.width)
    vorne = front.resize((breite, hoehe), Image.LANCZOS)
    rand = 90
    bild = Image.new("RGBA", (breite + 2 * rand, hoehe + 2 * rand), (0, 0, 0, 0))
    schatten = Image.new("L", bild.size, 0)
    ImageDraw.Draw(schatten).rectangle(
        (rand + 18, rand + 28, rand + breite + 22, rand + hoehe + 30), fill=170)
    bild.paste((0, 0, 0, 255), (0, 0), schatten.filter(ImageFilter.GaussianBlur(28)))
    bild.paste(vorne, (rand, rand))
    z = ImageDraw.Draw(bild, "RGBA")
    for i in range(22):
        z.line((rand + i, rand, rand + i, rand + hoehe),
               fill=(0, 0, 0, round(110 * (1 - i / 22))))
    z.line((rand + 24, rand, rand + 24, rand + hoehe),
           fill=(255, 255, 255, 40), width=2)
    glanz = Image.new("L", bild.size, 0)
    ImageDraw.Draw(glanz).polygon(
        [(rand + breite * 0.55, rand), (rand + breite * 0.80, rand),
         (rand + breite * 0.35, rand + hoehe), (rand + breite * 0.10, rand + hoehe)],
        fill=26)
    bild.paste((255, 255, 255, 255), (0, 0), glanz.filter(ImageFilter.GaussianBlur(30)))
    return bild


def ki_kennzeichen(akzent, text):
    f = schrift("SemiBold", 30)
    breite = ImageDraw.Draw(Image.new("L", (1, 1))).textlength("KI-generiert", font=f)
    b, h = round(breite + 94), 58
    bild = Image.new("RGBA", (b, h), (0, 0, 0, 0))
    z = ImageDraw.Draw(bild)
    z.rounded_rectangle((0, 0, b - 1, h - 1), radius=h / 2, fill=(8, 10, 14, 190),
                        outline=(255, 255, 255, 90), width=2)
    mx, my, r = 39, h / 2, 15
    z.polygon([(mx, my - r), (mx + r * .28, my - r * .28), (mx + r, my),
               (mx + r * .28, my + r * .28), (mx, my + r), (mx - r * .28, my + r * .28),
               (mx - r, my), (mx - r * .28, my - r * .28)], fill=akzent + (255,))
    z.text((66, h / 2), "KI-generiert", font=f, fill=text + (255,), anchor="lm")
    return bild


def schein(radius, farbe, staerke):
    """Weicher Lichtschein, der zu allen Rändern hin vollständig ausläuft.

    Die Variante der Trailer (DT.lichtfleck) ist für ihre Größe zu knapp
    beschnitten — auf ruhigem Grund sieht man dort die Kanten des Bildes.
    """
    groesse = radius * 4
    maske = Image.new("L", (groesse, groesse), 0)
    m = groesse / 2
    ImageDraw.Draw(maske).ellipse((m - radius, m - radius, m + radius, m + radius),
                                  fill=round(255 * staerke))
    maske = maske.filter(ImageFilter.GaussianBlur(radius * 0.5))
    licht = Image.new("RGBA", maske.size, farbe + (0,))
    licht.putalpha(maske)
    return licht


def verlauf(b, h, oben, unten):
    spalte = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        spalte.putpixel((0, y), tuple(round(a + (c - a) * t) for a, c in zip(oben, unten)))
    return spalte.resize((b, h))


def umbrechen(text, font, breite):
    z = ImageDraw.Draw(Image.new("L", (1, 1)))
    zeilen, aktuell = [], ""
    for wort in text.split():
        probe = f"{aktuell} {wort}".strip()
        if z.textlength(probe, font=font) <= breite or not aktuell:
            aktuell = probe
        else:
            zeilen.append(aktuell)
            aktuell = wort
    if aktuell:
        zeilen.append(aktuell)
    return zeilen


# --- Reels --------------------------------------------------------------------
def farben_setzen(buch):
    """Die Trailer-Bausteine lesen ihre Farben aus Modulwerten."""
    DT.AKZENT, DT.TEXT, DT.LEISE = buch["akzent"], buch["text"], buch["leise"]
    DT.BILDSCHIRM = buch["akzent"]


class Reel:
    """Textreel: Szenen mit wortweise einfliegender Schrift, Lichtpunkten und
    einem Abschluss mit Buch, Lichtschein und Spiegelung.

    `szenen`: Liste von Szenen, jede eine Liste von (Text, Größe, Farbe).
    """

    SZENE = 2.6          # Sekunden je Textszene
    ENDE = 5.0           # Abschluss mit Buch

    def __init__(self, buch, szenen):
        farben_setzen(buch)
        self.buch = buch
        self.dauer = len(szenen) * self.SZENE + self.ENDE
        self.grund = verlauf(B, H, buch["oben"], buch["unten"]).convert("RGBA")
        self.teilchen = DT.Teilchen()
        self.schein = schein(480, buch["akzent"], 0.38)
        self.vignette = NV.vignette()
        self.korn = NV.filmkorn(staerke=12)
        self.ki = ki_kennzeichen(buch["akzent"], buch["text"])
        self.buchbild = mockup(vorderseite(buch), 540)
        self.spiegel = DT.spiegelung(self.buchbild)
        farbe = {"text": buch["text"], "leise": buch["leise"], "akzent": buch["akzent"]}
        self.szenen = []
        for zeilen in szenen:
            gebaut = [(DT.Zeile(t, g, "Black" if g >= 90 else "ExtraBold", farbe[f]), g)
                      for t, g, f in zeilen]
            self.szenen.append(gebaut)
        self.ende = [
            (KV.textbild(["JETZT BEI AMAZON"], 46, "SemiBold", buch["akzent"],
                         sperrung=9), 1330, 0.6),
            (KV.textbild([buch["titel"]], 58, "ExtraBold", buch["text"]), 1415, 0.9),
            (KV.textbild(["Link in der Bio"], 50, "Medium", buch["leise"]), 1505, 1.2),
            (KV.textbild(["MARK VON DAAK"], 40, "SemiBold", buch["text"],
                         sperrung=10), 1660, 1.6),
        ]

    def bild(self, t):
        bild = self.grund.copy()
        einsetzen(bild, self.schein, (B - self.schein.width) / 2,
                  H * 0.42 - self.schein.height / 2, 0.55 + 0.15 * math.sin(t * 1.3))
        self.teilchen.zeichnen(bild, t, 0.7)

        # Textszenen: Zeilen untereinander, mittig um die Bildmitte
        for i, zeilen in enumerate(self.szenen):
            start, ende = i * self.SZENE, (i + 1) * self.SZENE - 0.15
            if not start - 0.1 <= t <= ende + 0.4:
                continue
            hoehen = [z.hoehe + 22 for z, _ in zeilen]
            y = H * 0.47 - sum(hoehen) / 2
            for j, (zeile, _) in enumerate(zeilen):
                zeile.zeichnen(bild, y, t, start + 0.15 + j * 0.35, ende, abstand=0.07)
                y += hoehen[j]

        # Abschluss: Buch mit Schein und Spiegelung
        e0 = len(self.szenen) * self.SZENE
        d = fenster(t, e0, self.dauer + 1, ein=0.5)
        if d > 0:
            auf = aus_kubisch((t - e0) / 1.0)
            x = (B - self.buchbild.width) / 2
            y = 150 + (1 - auf) * 200 + math.sin((t - e0) * 1.4) * 6
            einsetzen(bild, self.buchbild, x, y, d)
            einsetzen(bild, self.spiegel, x, y + self.buchbild.height - 86, d * auf)
            for sprite, sy, verz in self.ende:
                KV.einblenden(bild, sprite, sy, t, e0 + verz, self.dauer + 1, hub=26)

        einsetzen(bild, self.vignette, 0, 0, 0.6)
        ergebnis = bild.convert("RGB")
        # Lichtblitz beim Übergang zum Buch
        if e0 <= t < e0 + 0.5:
            ergebnis = Image.blend(ergebnis, Image.new("RGB", (B, H), (255, 255, 255)),
                                   0.45 * math.exp(-(t - e0) / 0.12))
        ergebnis = Image.blend(ergebnis, self.korn[int(t * 12) % len(self.korn)], 0.025)
        if t < 0.3:
            ergebnis = Image.blend(Image.new("RGB", (B, H)), ergebnis, klemmen(t / 0.3))
        if t > self.dauer - 0.8:
            ergebnis = Image.blend(ergebnis, Image.new("RGB", (B, H)),
                                   klemmen((t - (self.dauer - 0.8)) / 0.8))
        ergebnis.paste(self.ki, (56, 210), self.ki)
        return ergebnis

    def rendern(self, ziel, titelbild_zeit):
        hinweis = (f"KI-generierter Inhalt: Buchcover mit KI-Bildmotiv. Reel zu "
                   f"„{self.buch['titel']}“ von Mark von Daak.")
        befehl = ["ffmpeg", "-y", "-loglevel", "error",
                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}",
                  "-r", str(FPS), "-i", "-",
                  "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                  "-pix_fmt", "yuv420p",
                  "-metadata", f"title={self.buch['titel']} — Reel",
                  "-metadata", f"comment={hinweis}",
                  "-metadata", f"description={hinweis}",
                  "-movflags", "+faststart+use_metadata_tags", str(ziel)]
        prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
        for n in range(round(self.dauer * FPS)):
            prozess.stdin.write(self.bild(n / FPS).tobytes())
        prozess.stdin.close()
        if prozess.wait() != 0:
            raise SystemExit("ffmpeg ist fehlgeschlagen.")
        self.bild(titelbild_zeit).save(
            ziel.with_name(ziel.stem + "-titelbild.jpg"), quality=92)
        return ziel


# --- Karussells -------------------------------------------------------------------
class Karussell:
    """Folien 1080 × 1350 im Stil des Covers.

    Folientypen: titel · text · zitat · vergleich · ende.
    """

    RAND = 96

    def __init__(self, buch):
        self.buch = buch
        self.grund = verlauf(KB, KH, buch["oben"], buch["unten"])
        licht = schein(420, buch["akzent"], 0.28)
        self.grund.paste(buch["akzent"], (round(KB * 0.70 - licht.width / 2),
                                          round(-licht.height * 0.42)),
                         licht.split()[3])

    def _rahmen(self, nr, gesamt):
        bild = self.grund.copy()
        z = ImageDraw.Draw(bild)
        b = self.buch
        kopf = schrift("SemiBold", 28)
        x = self.RAND
        for ch in b["titel"].upper():
            z.text((x, 74), ch, font=kopf, fill=b["leise"])
            x += z.textlength(ch, font=kopf) + 4
        z.rounded_rectangle((self.RAND, 120, self.RAND + 70, 126), radius=3,
                            fill=b["akzent"])
        fuss = schrift("Medium", 28)
        z.text((KB - self.RAND, KH - 74), f"{nr} / {gesamt}", font=fuss,
               fill=b["leise"], anchor="rs")
        z.text((self.RAND, KH - 74), "Mark von Daak", font=fuss,
               fill=b["leise"], anchor="ls")
        return bild, z

    def _block(self, z, text, groesse, schnitt, farbe, y, breite=None,
               zeilenabstand=1.18):
        f = schrift(schnitt, groesse)
        for zeile in umbrechen(text, f, breite or KB - 2 * self.RAND):
            z.text((self.RAND, y), zeile, font=f, fill=farbe)
            y += groesse * zeilenabstand
        return y

    def _gesetzt(self, z, teile, mitte=0.47):
        """Setzt (Text, Größe, Schnitt, Farbe, Abstand davor) senkrecht
        zentriert um `mitte` der Folienhöhe."""
        hoehe = 0
        for text, groesse, schnitt, _, abstand in teile:
            zeilen = umbrechen(text, schrift(schnitt, groesse), KB - 2 * self.RAND)
            hoehe += abstand + len(zeilen) * groesse * 1.18
        y = KH * mitte - hoehe / 2
        for text, groesse, schnitt, farbe, abstand in teile:
            y = self._block(z, text, groesse, schnitt, farbe, y + abstand)
        return y

    def folie(self, nr, gesamt, f):
        b = self.buch
        bild, z = self._rahmen(nr, gesamt)
        typ = f["typ"]
        if typ == "titel":
            self._gesetzt(z, [(f["text"], 104, "Black", b["text"], 0),
                              (f.get("akzent", ""), 104, "Black", b["akzent"], 0)])
            z.text((self.RAND, KH - 200), "Wischen  →", font=schrift("SemiBold", 40),
                   fill=b["akzent"])
        elif typ == "zitat":
            f84 = schrift("ExtraBold", 84)
            n = len(umbrechen(f["text"], f84, KB - 2 * self.RAND))
            y = KH * 0.5 - n * 84 * 1.18 / 2
            # Das Zeichen sitzt tief im Schriftkegel: an seiner sichtbaren
            # Unterkante ausrichten, mit Abstand über dem Zitat.
            zeichen = schrift("Black", 240)
            _, oben, _, unten = z.textbbox((0, 0), "„", font=zeichen)
            z.text((self.RAND - 8, y - 40 - unten), "„", font=zeichen,
                   fill=b["akzent"])
            self._block(z, f["text"], 84, "ExtraBold", b["text"], y)
        elif typ == "vergleich":
            teile = []
            for i, (kopf, text) in enumerate(f["paare"]):
                teile += [(kopf, 76, "Black", b["akzent"], 80 if i else 0),
                          (text, 54, "SemiBold", b["text"], 14)]
            self._gesetzt(z, teile)
        elif typ == "text":
            g = f.get("groesse", 80)
            teile = [(f["text"], g, "ExtraBold", b["text"], 0)]
            if f.get("akzent"):
                teile.append((f["akzent"], g, "ExtraBold", b["akzent"], 30))
            if f.get("unten"):
                teile.append((f["unten"], 44, "Medium", b["leise"], 50))
            self._gesetzt(z, teile)
        elif typ == "ende":
            buchbild = mockup(vorderseite(b), 330)
            bild.paste(buchbild, (KB - buchbild.width - 40, 250), buchbild)
            y = self._block(z, f["text"], 70, "Black", b["text"], 300, breite=520)
            self._block(z, f.get("unten", ""), 40, "Medium", b["leise"], y + 30,
                        breite=520)
            z.rounded_rectangle((self.RAND, KH - 330, self.RAND + 470, KH - 230),
                                radius=50, fill=b["akzent"])
            z.text((self.RAND + 235, KH - 280), "Link in der Bio  →",
                   font=schrift("ExtraBold", 40), fill=b["unten"], anchor="mm")
            if f.get("hilfe"):
                z.text((KB / 2, KH - 140), HILFE, font=schrift("Medium", 26),
                       fill=b["leise"], anchor="mm")
            # Das Cover zeigt ein KI-Bildmotiv
            ki = ki_kennzeichen(b["akzent"], b["text"])
            bild.paste(ki, (KB - ki.width - self.RAND + 30, 160), ki)
        return bild

    def bauen(self, folien, ordner):
        ordner.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(folien, 1):
            self.folie(i, len(folien), f).save(ordner / f"{i:02d}.jpg", quality=93)
        return ordner


# --- Woche 1 ------------------------------------------------------------------
def kopf_reel():
    return Reel(BUECHER["kopf"], [
        [("Dein Neujahrsvorsatz", 92, "text"), ("scheitert nicht", 92, "text"),
         ("am Plan.", 112, "akzent")],
        [("Low Carb.", 96, "text"), ("Intervallfasten.", 96, "text"),
         ("Kalorien zählen.", 96, "text")],
        [("Fast jede Diät funktioniert —", 70, "text"),
         ("solange man sie durchhält.", 70, "akzent")],
        [("Genau daran", 104, "text"), ("scheitern die meisten.", 84, "text")],
        [("Nicht am Plan.", 104, "leise"), ("Im Kopf.", 150, "akzent")],
    ])


def adhs_reel():
    return Reel(BUECHER["adhs"], [
        [("Kalender gekauft.", 92, "text"), ("Nach zwei Wochen", 80, "leise"),
         ("liegen gelassen.", 80, "leise")],
        [("Methoden ausprobiert.", 84, "text"), ("Vorsätze gefasst.", 84, "text")],
        [("Und immer dieselbe Erklärung:", 62, "leise"),
         ("zu wenig Disziplin.", 96, "text")],
        [("Sie stimmt nicht.", 120, "akzent")],
        [("Du bist nicht faul.", 104, "text"), ("Dein Werkzeug", 104, "akzent"),
         ("ist anders.", 104, "akzent")],
    ])


DOPAMIN_FOLIEN = [
    {"typ": "titel", "text": "Warum dein Vorsatz", "akzent": "nach drei Wochen stirbt"},
    {"typ": "text", "text": "Dopamin gilt als Glückshormon.",
     "akzent": "Das stimmt so nicht."},
    {"typ": "text", "text": "Dopamin ist der Stoff des Wollens —",
     "akzent": "nicht des Mögens."},
    {"typ": "vergleich", "paare": [
        ("Wollen", "Der Sog, das Greifen-Wollen. Kann sehr stark sein, ohne dass "
                   "irgendetwas Angenehmes daran wäre."),
        ("Mögen", "Der tatsächliche Genuss im Moment des Bekommens."),
    ]},
    {"typ": "text", "text": "Zwei Systeme.", "akzent": "Sie können weit auseinanderliegen."},
    {"typ": "text", "text": "Darum greifst du zum Handy,",
     "akzent": "obwohl es keinen Spaß macht."},
    {"typ": "text", "text": "Und darum reicht „mehr Disziplin“",
     "akzent": "als Vorsatz nicht."},
    {"typ": "ende", "text": "Die Dopamin-Lüge",
     "unten": "Was die Forschung wirklich zeigt — und acht Werkzeuge, die am "
              "Alltag ansetzen statt am Willen."},
]

NARZISST_FOLIEN = [
    {"typ": "titel", "text": "5 Sätze, die du", "akzent": "nicht mehr hinnehmen musst"},
    {"typ": "zitat", "text": "Das habe ich nie gesagt."},
    {"typ": "zitat", "text": "Du bildest dir das ein."},
    {"typ": "zitat", "text": "Du bist einfach zu sensibel."},
    {"typ": "zitat", "text": "Alle finden, dass du überreagierst."},
    {"typ": "zitat", "text": "Ohne mich würdest du das nicht hinkriegen."},
    {"typ": "text", "text": "Einmal ist das ein Streit.",
     "akzent": "Über Monate wird es Gaslighting:",
     "unten": "Du zweifelst an deiner eigenen Wahrnehmung.", "groesse": 70},
    {"typ": "ende", "text": "Du bist nicht verrückt. Du steckst in einem Muster.",
     "unten": "Der Narzisst in meinem Bett", "hilfe": True},
]


def main():
    AUS.mkdir(parents=True, exist_ok=True)
    print("Mo 28.12.  Reel Kopf schlägt Kalorien …")
    kopf_reel().rendern(AUS / "2026-12-28-reel-kopf-schlaegt-kalorien.mp4", 2.3)
    print("Mi 30.12.  Karussell Die Dopamin-Lüge …")
    Karussell(BUECHER["dopamin"]).bauen(DOPAMIN_FOLIEN,
                                        AUS / "2026-12-30-karussell-dopamin")
    print("Fr 01.01.  Reel Chaos mit System …")
    adhs_reel().rendern(AUS / "2027-01-01-reel-chaos-mit-system.mp4", 2.3)
    print("So 03.01.  Karussell Der Narzisst in meinem Bett …")
    Karussell(BUECHER["narzisst"]).bauen(NARZISST_FOLIEN,
                                         AUS / "2027-01-03-karussell-narzisst")
    print(f"  → {AUS.relative_to(WURZEL)}")


if __name__ == "__main__":
    main()
