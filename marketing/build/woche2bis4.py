#!/usr/bin/env python3
"""Baut die Posts für Woche 2 bis 4 des Content-Plans.

    python3 marketing/build/woche2bis4.py

Setzt auf marketing/build/woche1.py auf (Reel, Karussell, Bücher, Mockup).
Vorher gebaut sein müssen die Umschläge von „Kopf schlägt Kalorien“,
„Die Dopamin-Lüge“ und „Der Narzisst in meinem Bett“, dazu
narzisst/out/werbevideo-9x16.mp4 und dopamin/out/trailer-9x16.mp4 — die
werden nur kopiert. Die Cover von „Chaos mit System“ und „Was uns die
Maschine abnimmt“ liegen unter marketing/assets/.

Ausgabe unter marketing/out/woche2 … woche4, Dateinamen mit Postingdatum.
Alle Texte stehen wortgleich im Content-Plan und stammen aus den Büchern.
"""

import importlib.util
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

WURZEL = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "woche1", WURZEL / "marketing" / "build" / "woche1.py")
W1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W1)

B, H, KB, KH = W1.B, W1.H, W1.KB, W1.KH
schrift, umbrechen, mockup, vorderseite = (W1.schrift, W1.umbrechen, W1.mockup,
                                           W1.vorderseite)
OUT = WURZEL / "marketing" / "out"

BUECHER = dict(W1.BUECHER)
BUECHER["ki"] = {
    "titel": "Was uns die Maschine abnimmt",
    "front": WURZEL / "marketing" / "assets" / "cover-was-uns-die-maschine-abnimmt.jpg",
    "oben": (21, 36, 50), "unten": (12, 20, 29),
    "text": (238, 244, 248), "leise": (160, 182, 196),
    "akzent": (104, 210, 226),
}
# Neutral wie der Bücher-Linktree — für den Überblick über alle Bücher
BUECHER["autor"] = {
    "titel": "Mark von Daak · Bücher",
    "oben": (30, 31, 36), "unten": (14, 15, 18),
    "text": (244, 244, 245), "leise": (161, 161, 170),
    "akzent": (228, 228, 231),
}


# --- Reels --------------------------------------------------------------------
class FotoReel(W1.Reel):
    """Reel auf einem abgedunkelten, weichgezeichneten Foto statt auf Verlauf.
    Optional mit dem Hilfehinweis im Abschluss (Narzissmus-Themen)."""

    def __init__(self, buch, szenen, foto, hilfe=False):
        super().__init__(buch, szenen)
        bild = Image.open(foto).convert("RGB")
        faktor = max(B / bild.width, H / bild.height)
        bild = bild.resize((round(bild.width * faktor), round(bild.height * faktor)),
                           Image.LANCZOS)
        x = round((bild.width - B) * 0.3)
        bild = bild.crop((x, 0, x + B, H)).filter(ImageFilter.GaussianBlur(10))
        bild = Image.blend(bild, Image.new("RGB", (B, H), buch["unten"]), 0.55)
        self.grund = bild.convert("RGBA")
        if hilfe:
            self.ende.append((W1.KV.textbild([W1.HILFE], 30, "Medium", buch["leise"]),
                              1780, 2.0))


NARZISST_FOTO = WURZEL / "narzisst" / "cover" / "titelbild.png"


def reel_traumabindung():
    return FotoReel(BUECHER["narzisst"], [
        [("„Warum gehst du", 92, "text"), ("nicht einfach?“", 92, "text")],
        [("Weil die Bindung", 88, "text"), ("stärker ist", 88, "text"),
         ("als die Vernunft.", 88, "akzent")],
        [("Ein Spielautomat,", 84, "text"), ("der fast nie auszahlt —", 68, "leise"),
         ("aber manchmal den Jackpot.", 68, "akzent")],
        [("Tage der Kälte.", 92, "leise"), ("Dann ein Abend", 92, "text"),
         ("wie am Anfang.", 92, "text")],
        [("Genau dieser Wechsel", 84, "text"), ("hält dich fest.", 104, "akzent")],
        [("Das ist keine Schwäche.", 76, "text"), ("Das ist eine", 84, "leise"),
         ("Traumabindung.", 108, "akzent")],
    ], NARZISST_FOTO, hilfe=True)


def reel_zeitblindheit():
    return W1.Reel(BUECHER["adhs"], [
        [("Es gibt", 100, "text"), ("zwei Zeitpunkte:", 100, "text")],
        [("JETZT.", 190, "akzent")],
        [("Und", 96, "leise"), ("NICHT JETZT.", 130, "text")],
        [("Die Frist in vier Wochen?", 70, "text"), ("Existiert nicht.", 100, "akzent"),
         ("Bis sie in „jetzt“ umkippt.", 60, "leise")],
        [("Was „zehn Minuten“ dauert,", 66, "text"), ("dauert vierzig.", 104, "akzent")],
        [("Das ist keine Nachlässigkeit.", 62, "leise"), ("Das ist", 96, "text"),
         ("Zeitblindheit.", 112, "akzent")],
    ])


def reel_anfangen():
    return W1.Reel(BUECHER["adhs"], [
        [("Du willst anfangen.", 88, "text"), ("Und kommst nicht rein.", 80, "leise")],
        [("Der Trick:", 80, "leise"), ("zerlegen bis zum", 88, "text"),
         ("Lächerlichen.", 112, "akzent")],
        [("Nicht:", 80, "leise"), ("„Steuererklärung", 92, "text"),
         ("machen.“", 92, "text")],
        [("Sondern:", 80, "leise"), ("„Ordner auf den", 92, "akzent"),
         ("Tisch legen.“", 92, "akzent")],
        [("Fünf Minuten.", 112, "text"), ("Mehr nicht.", 96, "akzent")],
        [("Der stärkste Griff:", 70, "leise"), ("ein anderer Mensch", 86, "text"),
         ("im Raum.", 108, "akzent")],
    ])


def reel_aendern():
    return FotoReel(BUECHER["narzisst"], [
        [("„Ich ändere mich.", 92, "text"), ("Versprochen.“", 108, "akzent")],
        [("Versprechen kommen,", 84, "text"), ("wenn du gehen willst.", 80, "leise")],
        [("Veränderung kommt", 84, "text"), ("aus eigenem Antrieb.", 80, "akzent")],
        [("Versprechen", 96, "text"), ("halten Wochen.", 96, "leise")],
        [("Veränderung hält Jahre —", 74, "text"), ("auch unter Stress.", 86, "akzent")],
        [("Die wichtigste Frage:", 62, "leise"), ("Will ich so leben,", 82, "text"),
         ("wenn alles bleibt,", 82, "text"), ("wie es ist?", 104, "akzent")],
    ], NARZISST_FOTO, hilfe=True)


# --- Karussells -------------------------------------------------------------------
class Karussell(W1.Karussell):
    """Ergänzt die Folientypen von Woche 1 um

    nummer  große Ziffer oder Kurzlabel, Überschrift, Text
    liste   zwei nummerierte Fragen untereinander
    frage   Frage, darunter Cover und Buchtitel
    regal   alle Cover nebeneinander, Text, Link-Button
    """

    def folie(self, nr, gesamt, f):
        typ = f["typ"]
        if typ not in ("nummer", "liste", "frage", "regal"):
            return super().folie(nr, gesamt, f)
        b = self.buch
        bild, z = self._rahmen(nr, gesamt)
        r = self.RAND
        if typ == "nummer":
            gross = schrift("Black", 200 if len(f["nr"]) <= 2 else 110)
            teile = [(f["titel"], 82, "Black", b["text"], 20),
                     (f["text"], 52, "SemiBold", b["leise"], 26)]
            hoehe = gross.size * 0.9 + sum(
                a + len(umbrechen(t, schrift(s, g), KB - 2 * r)) * g * 1.18
                for t, g, s, _, a in teile)
            y = KH * 0.48 - hoehe / 2
            z.text((r - 6, y), f["nr"], font=gross, fill=b["akzent"])
            y += gross.size * 0.9
            for t, g, s, farbe, a in teile:
                y = self._block(z, t, g, s, farbe, y + a)
        elif typ == "liste":
            teile = []
            for i, (zahl, text) in enumerate(f["punkte"]):
                teile += [(zahl, 120, "Black", b["akzent"], 70 if i else 0),
                          (text, 64, "ExtraBold", b["text"], 6)]
            self._gesetzt(z, teile)
        elif typ == "frage":
            y = self._block(z, f["text"], 70, "ExtraBold", b["text"], 250)
            ziel = BUECHER[f["buch"]]
            buchbild = mockup(vorderseite(ziel), 300)
            oben = round(y) + 30
            bild.paste(buchbild, (r - 90, oben), buchbild)
            rechts = r - 90 + buchbild.width - 40
            z.text((rechts, oben + 150), "→", font=schrift("Black", 84),
                   fill=b["akzent"])
            f60 = schrift("Black", 60)
            ty = oben + 270
            for zeile in umbrechen(ziel["titel"], f60, KB - r - rechts):
                z.text((rechts, ty), zeile, font=f60, fill=ziel["akzent"])
                ty += 60 * 1.18
            self._ki(bild)
        elif typ == "regal":
            schluessel = ["narzisst", "adhs", "dopamin", "ki", "kopf"]
            breite = 176
            gesamtbreite = breite * 5 + 4 * 14
            x = (KB - gesamtbreite) / 2
            for k in schluessel:
                vorne = vorderseite(BUECHER[k]).resize((breite, round(breite * 1.5)),
                                                       Image.LANCZOS)
                schatten = Image.new("L", (breite + 60, round(breite * 1.5) + 60), 0)
                ImageDraw.Draw(schatten).rectangle(
                    (30, 40, breite + 30, round(breite * 1.5) + 40), fill=160)
                bild.paste((0, 0, 0), (round(x) - 30, 290),
                           schatten.filter(ImageFilter.GaussianBlur(16)))
                bild.paste(vorne, (round(x), 300))
                x += breite + 14
            y = self._block(z, f["text"], 76, "Black", b["text"], 650)
            self._block(z, f.get("unten", ""), 42, "Medium", b["leise"], y + 24)
            z.rounded_rectangle((r, KH - 330, r + 470, KH - 230), radius=50,
                                fill=b["akzent"])
            z.text((r + 235, KH - 280), "Link in der Bio  →",
                   font=schrift("ExtraBold", 40), fill=b["unten"], anchor="mm")
            self._ki(bild)
        return bild

    def _ki(self, bild):
        ki = W1.ki_kennzeichen(self.buch["akzent"], self.buch["text"])
        bild.paste(ki, (KB - ki.width - self.RAND + 30, 160), ki)


HILFE_ENDE = {"hilfe": True}

ZYKLUS = [
    {"typ": "titel", "text": "Warum es immer", "akzent": "wieder von vorn beginnt"},
    {"typ": "nummer", "nr": "Phase 1", "titel": "Idealisieren",
     "text": "Liebeserklärungen nach Tagen. Du bist anders als alle anderen."},
    {"typ": "nummer", "nr": "Phase 2", "titel": "Abwerten",
     "text": "Erst als Scherz, dann als Rat, dann als Regel."},
    {"typ": "nummer", "nr": "Phase 3", "titel": "Fallenlassen",
     "text": "Gerade warst du alles. Jetzt bist du austauschbar."},
    {"typ": "nummer", "nr": "Und dann", "titel": "Zurückholen",
     "text": "„Hab gerade an dich gedacht.“"},
    {"typ": "text", "text": "Von innen sieht man keinen Kreis —",
     "akzent": "nur einzelne gute und schlechte Tage."},
    {"typ": "text", "text": "Wer die Tage nebeneinanderlegt,",
     "akzent": "erkennt das Muster."},
    {"typ": "ende", "text": "Der Anfang von Freiheit: das Muster sehen.",
     "unten": "Der Narzisst in meinem Bett", **HILFE_ENDE},
]

GRUENE_ZEICHEN = [
    {"typ": "titel", "text": "6 grüne Zeichen", "akzent": "einer gesunden Beziehung"},
    {"typ": "nummer", "nr": "1", "titel": "Zeit",
     "text": "Er lässt dir Zeit und respektiert dein Tempo."},
    {"typ": "nummer", "nr": "2", "titel": "Nein",
     "text": "Ein Nein wird akzeptiert, ohne dass du es begründen musst."},
    {"typ": "nummer", "nr": "3", "titel": "Freude",
     "text": "Er freut sich über deine Freundschaften und deine Erfolge."},
    {"typ": "nummer", "nr": "4", "titel": "Konflikte",
     "text": "Werden besprochen, nicht bestraft. Beide können sich entschuldigen."},
    {"typ": "nummer", "nr": "5", "titel": "Ruhe",
     "text": "In seiner Nähe bist du ruhig, nicht angespannt."},
    {"typ": "nummer", "nr": "6", "titel": "Verlässlichkeit",
     "text": "Worte und Taten passen über lange Zeit zusammen."},
    {"typ": "ende", "text": "Ruhe ist kein Mangel an Gefühl. Ruhe ist Sicherheit.",
     "unten": "Der Narzisst in meinem Bett", **HILFE_ENDE},
]

GRUNDMUSTER = [
    {"typ": "titel", "text": "Die 4 Muster", "akzent": "hinter dem ADHS-Alltag"},
    {"typ": "nummer", "nr": "1", "titel": "Zeitblindheit",
     "text": "Es gibt nur jetzt und nicht jetzt."},
    {"typ": "nummer", "nr": "2", "titel": "Fehlende Reizschwelle",
     "text": "Alles kommt durch — gleichzeitig und ungefähr gleich laut."},
    {"typ": "nummer", "nr": "3", "titel": "Startsperre",
     "text": "Du willst. Und tust es nicht. Zwischen Vorsatz und Bewegung liegt eine Wand."},
    {"typ": "nummer", "nr": "4", "titel": "Emotionale Wucht",
     "text": "Gefühle kommen schneller, stärker und mit weniger Vorwarnung — "
             "und füllen den ganzen Raum."},
    {"typ": "text", "text": "Welches kostet dich am meisten?",
     "akzent": "Dort fängst du an."},
    {"typ": "text", "text": "Nicht die Person stärken —",
     "akzent": "die Aufgabe schwächen."},
    {"typ": "ende", "text": "Chaos mit System",
     "unten": "ADHS verstehen, annehmen und in den Griff bekommen. Keine Diagnose — "
              "die stellt nur eine Fachperson."},
]

EXTERNES_GEHIRN = [
    {"typ": "titel", "text": "Hör auf, dir", "akzent": "Dinge zu merken"},
    {"typ": "text", "text": "Merken ist bei ADHS keine Option.",
     "akzent": "Auslagern schon."},
    {"typ": "nummer", "nr": "1", "titel": "Immer dabei",
     "text": "Auch nachts, auch im Bad, auch unterwegs."},
    {"typ": "nummer", "nr": "2", "titel": "In drei Sekunden offen",
     "text": "Was länger dauert, benutzt du nicht."},
    {"typ": "nummer", "nr": "3", "titel": "Nur ein Stück",
     "text": "Zwei Systeme sind kein System."},
    {"typ": "text", "text": "Einmal pro Woche:", "akzent": "der Durchgang."},
    {"typ": "text", "text": "Ein Ort für alles,",
     "akzent": "was du dir sonst merken müsstest."},
    {"typ": "ende", "text": "Chaos mit System",
     "unten": "Das externe Gehirn und alle anderen Werkzeuge im Buch."},
]

ZEHN_FRAGEN = [
    {"typ": "titel", "text": "10 Fragen", "akzent": "an jedes KI-System"},
    {"typ": "liste", "punkte": [("1", "Was genau ist es?"),
                                ("2", "Worauf ist es optimiert?")]},
    {"typ": "liste", "punkte": [("3", "Mit welchen Daten wurde es trainiert?"),
                                ("4", "Wie oft irrt es, und wie sehen die Fehler aus?")]},
    {"typ": "liste", "punkte": [("5", "Was passiert im Fehlerfall?"),
                                ("6", "Wer entscheidet — und kann er es wirklich?")]},
    {"typ": "liste", "punkte": [("7", "Wird protokolliert?"),
                                ("8", "Wohin gehen die Daten?")]},
    {"typ": "liste", "punkte": [("9", "Was passiert, wenn der Anbieter ausfällt?"),
                                ("10", "Was ist die Alternative — und was kostet sie?")]},
    {"typ": "text", "text": "Die Technik entscheidet nichts.",
     "akzent": "Wir entscheiden."},
    {"typ": "ende", "text": "Was uns die Maschine abnimmt",
     "unten": "Ohne Untergangsstimmung. Ohne Werbeversprechen."},
]

WELCHES_BUCH = [
    {"typ": "titel", "text": "Welches meiner Bücher passt", "akzent": "gerade zu dir?"},
    {"typ": "frage", "buch": "narzisst",
     "text": "Du zweifelst in deiner Beziehung an dir selbst?"},
    {"typ": "frage", "buch": "adhs",
     "text": "Du bist nicht faul — aber nichts funktioniert so wie bei anderen?"},
    {"typ": "frage", "buch": "dopamin",
     "text": "Du scrollst, obwohl es keinen Spaß macht?"},
    {"typ": "frage", "buch": "ki",
     "text": "Du fragst dich, was KI wirklich kann — und was sie kostet?"},
    {"typ": "frage", "buch": "kopf",
     "text": "Dein Vorsatz scheitert jedes Jahr im Februar?"},
    {"typ": "regal", "text": "Alle Bücher bei Amazon",
     "unten": "Als Taschenbuch und E-Book. Schreib mir, welches Thema dich gerade "
              "beschäftigt."},
]


def main():
    plan = [
        ("woche2", [
            ("kopie", WURZEL / "narzisst" / "out" / "werbevideo-9x16.mp4",
             "2027-01-05-reel-narzisst.mp4"),
            ("kopie", WURZEL / "narzisst" / "out" / "reel-titelbild.jpg",
             "2027-01-05-reel-narzisst-titelbild.jpg"),
            ("karussell", "narzisst", ZYKLUS, "2027-01-07-karussell-zyklus"),
            ("reel", reel_traumabindung, "2027-01-09-reel-traumabindung.mp4"),
            ("karussell", "narzisst", GRUENE_ZEICHEN,
             "2027-01-11-karussell-gruene-zeichen"),
        ]),
        ("woche3", [
            ("reel", reel_zeitblindheit, "2027-01-12-reel-zeitblindheit.mp4"),
            ("karussell", "adhs", GRUNDMUSTER, "2027-01-14-karussell-vier-muster"),
            ("reel", reel_anfangen, "2027-01-16-reel-anfangen.mp4"),
            ("karussell", "adhs", EXTERNES_GEHIRN,
             "2027-01-18-karussell-externes-gehirn"),
        ]),
        ("woche4", [
            ("kopie", WURZEL / "dopamin" / "out" / "trailer-9x16.mp4",
             "2027-01-19-reel-dopamin.mp4"),
            ("bild", lambda: W1.DT.Trailer().bild(2.6),
             "2027-01-19-reel-dopamin-titelbild.jpg"),
            ("karussell", "ki", ZEHN_FRAGEN, "2027-01-21-karussell-zehn-fragen-ki"),
            ("reel", reel_aendern, "2027-01-23-reel-kann-er-sich-aendern.mp4"),
            ("karussell", "autor", WELCHES_BUCH, "2027-01-25-karussell-welches-buch"),
        ]),
    ]
    for woche, posts in plan:
        ordner = OUT / woche
        ordner.mkdir(parents=True, exist_ok=True)
        for post in posts:
            art = post[0]
            print(f"{woche}: {post[-1]} …")
            if art == "kopie":
                if not post[1].exists():
                    raise SystemExit(f"{post[1].relative_to(WURZEL)} fehlt — erst bauen.")
                shutil.copy(post[1], ordner / post[2])
            elif art == "bild":
                post[1]().save(ordner / post[2], quality=92)
            elif art == "reel":
                post[1]().rendern(ordner / post[2], 2.3)
            else:
                Karussell(BUECHER[post[1]]).bauen(post[2], ordner / post[3])
    print(f"  → {OUT.relative_to(WURZEL)}/woche2 … woche4")


if __name__ == "__main__":
    main()
