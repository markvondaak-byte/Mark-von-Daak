"""Action-Pack-Angebote (ohne Preisangabe) aus der Vorlage vorlage.jpg bauen.

Aufruf: python3 build_action_packs.py  → Bilder in out/
Die Produktgruppen werden aus der Vorlage ausgeschnitten und je Paket neu
angeordnet; Inhaltsleiste und Preisbalken werden neu gezeichnet.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HIER = Path(__file__).parent
OUT = HIER / "out"
INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"


def font(stil, groesse):
    return ImageFont.truetype(INTER.format(stil), groesse)


# Produktgruppen in der Vorlage (x von, x bis) – Schnitte an Kanten,
# an denen die vordere Dose/Packung endet. Reihenfolge wie im Foto.
ZEILE_Y = (372, 612)
GRUPPEN = {
    "activize": (150, 551),
    "beauty": (551, 797),
    "cbalance": (797, 1000),
    "proshape": (1000, 1240),
    "zellschutz": (1240, 1545),
}

# Texte der Inhaltsleiste: (fett, Zusatz)
TEXTE = {
    "activize": ("Activize", "(nach Wahl)"),
    "beauty": ("Beauty", ""),
    "cbalance": ("C-Balance", ""),
    "proshape": ("Proshape", "(Amino)"),
    "zellschutz": ("Zellschutz", "(Antioxy®)"),
}
# Mengen auf dem Gruppenfoto
MENGE_GRUPPE = {"activize": 6, "beauty": 3, "cbalance": 3, "proshape": 3, "zellschutz": 3}

# Einzelne Dosen/Packungen (vorderste Reihe) in der Vorlage: x0, y0, x1, y1
EINZEL = {
    "activize": (162, 425, 283, 600),
    "beauty": (550, 402, 673, 600),
    "cbalance": (808, 433, 992, 600),
    "proshape": (1001, 408, 1116, 600),
    "zellschutz": (1277, 430, 1409, 600),
}

# Kleine Packs aus Einzelprodukten: (slug, Name, Zeile, [(Produkt, Menge)])
MINI_PAKETE = [
    ("mini", "Mini-Pack", "Von allem etwas",
     [("activize", 2), ("beauty", 1), ("cbalance", 1), ("proshape", 1), ("zellschutz", 1)]),
]

PAKETE = [
    ("komplett", "Komplett-Pack", "Alles drin für Dezember",
     ["activize", "beauty", "cbalance", "proshape", "zellschutz"]),
    ("power", "Power-Pack", "Activize + Zellschutz",
     ["activize", "zellschutz"]),
    ("beauty", "Beauty-Pack", "Von innen gepflegt",
     ["beauty", "cbalance", "zellschutz"]),
    ("sport", "Sport-Pack", "Für Training und Alltag",
     ["activize", "proshape"]),
    ("vitamin", "Vitamin-Pack", "Activize + C-Balance + Zellschutz",
     ["activize", "cbalance", "zellschutz"]),
]

ROT_DUNKEL = (110, 10, 14)
GOLD = (240, 205, 140)
TEXT_DUNKEL = (30, 30, 40)
TEXT_BLAU = (40, 40, 110)
HAKEN = (140, 20, 25)


def _randfarben(vorlage, x0, x1, y0, y1):
    streifen = vorlage.crop((x0, y0, x1, y1)).resize((1, y1 - y0), Image.BOX)
    streifen = streifen.filter(ImageFilter.GaussianBlur(6))
    return [streifen.getpixel((0, y)) for y in range(y1 - y0)]


def leerer_hintergrund(vorlage):
    """Produktzeile ohne Produkte: je Bildzeile von links nach rechts zwischen
    den (gemittelten) Randfarben interpolieren, zur Mitte leicht aufhellen."""
    y0, y1 = ZEILE_Y
    b = vorlage.width
    links = _randfarben(vorlage, 20, 145, y0, y1)
    rechts = _randfarben(vorlage, 1550, 1660, y0, y1)
    bg = Image.new("RGB", (b, y1 - y0))
    px = bg.load()
    for yi in range(y1 - y0):
        for x in range(b):
            t = x / (b - 1)
            mitte = 1 - abs(t - 0.5) * 2  # 0 am Rand, 1 in der Mitte
            c = []
            for k in range(3):
                v = links[yi][k] * (1 - t) + rechts[yi][k] * t
                v = v + (255 - v) * 0.30 * mitte
                c.append(int(v))
            px[x, yi] = tuple(c)
    return bg.filter(ImageFilter.GaussianBlur(8))


def maske(b, h, rand_l, rand_r, feder=26, oben=26, unten=22):
    """Weiche Maske ringsum; an Schnittkanten zu Nachbarn etwas breiter."""
    m = Image.new("L", (b, h), 0)
    d = ImageDraw.Draw(m)
    l = feder if rand_l else 14
    r = feder if rand_r else 14
    d.rectangle([l, oben, b - 1 - r, h - 1 - unten], fill=255)
    return m.filter(ImageFilter.GaussianBlur(max(feder, oben, unten) / 2.2))


def produktzeile(vorlage, schluessel):
    y0, y1 = ZEILE_Y
    zeile = leerer_hintergrund(vorlage)
    teile = [vorlage.crop((GRUPPEN[s][0], y0, GRUPPEN[s][1], y1)) for s in schluessel]
    luecke = -12  # leicht überlappen, damit keine Kante entsteht
    gesamt = sum(t.width for t in teile) + luecke * (len(teile) - 1)
    x = (vorlage.width - gesamt) // 2
    namen = list(GRUPPEN)
    for i, (s, t) in enumerate(zip(schluessel, teile)):
        # Ränder, die im Original an einen Nachbarn grenzen, weich auslaufen
        idx = namen.index(s)
        nachbar_l = idx > 0 and (i == 0 or schluessel[i - 1] != namen[idx - 1])
        nachbar_r = idx < 4 and (i == len(teile) - 1 or schluessel[i + 1] != namen[idx + 1])
        zeile.paste(t, (x, 0), maske(t.width, t.height, nachbar_l, nachbar_r))
        x += t.width + luecke
    return zeile


def einzel_maske(b, h):
    m = Image.new("L", (b, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([3, 2, b - 4, h - 20], radius=14, fill=255)
    return m.filter(ImageFilter.GaussianBlur(4))


def produktzeile_einzeln(vorlage, posten):
    """Einzelne Dosen nebeneinander, unten bündig wie im Original."""
    y0, _ = ZEILE_Y
    zeile = leerer_hintergrund(vorlage)
    teile = []
    for s, menge in posten:
        teile += [(vorlage.crop(EINZEL[s]), EINZEL[s][1])] * menge
    luecke = 22
    gesamt = sum(t.width for t, _ in teile) + luecke * (len(teile) - 1)
    x = (vorlage.width - gesamt) // 2
    for t, top in teile:
        zeile.paste(t, (x, top - y0), einzel_maske(t.width, t.height))
        x += t.width + luecke
    return zeile


def haken(d, x, y, g):
    d.line([(x, y + g * 0.5), (x + g * 0.38, y + g * 0.88), (x + g, y)],
           fill=HAKEN, width=max(4, int(g * 0.2)), joint="curve")


def inhaltsleiste(bild, posten):
    """posten: Liste von (Produkt, Menge)."""
    d = ImageDraw.Draw(bild)
    # weißen Listenbereich rechts der roten Marke leeren
    d.rectangle([386, 619, 1613, 674], fill=(249, 245, 242))
    frei = 1585 - 395
    for g in range(25, 15, -1):  # Schrift verkleinern, bis alles passt
        f_fett = font("Bold", g)
        f_zusatz = font("Medium", g - 4)
        elemente = []
        for s, menge in posten:
            fett, zusatz = TEXTE[s]
            fett = f"{menge}× {fett}"
            w = 28 + 10 + d.textlength(fett, font=f_fett)
            if zusatz:
                w += 8 + d.textlength(zusatz, font=f_zusatz)
            elemente.append((fett, zusatz, w))
        breite = sum(e[2] for e in elemente)
        if breite + 30 * (len(elemente) - 1) <= frei:
            break
    abstand = min(70, (frei - breite) / max(1, len(elemente) - 1)) if len(elemente) > 1 else 0
    x = 395 + (frei - breite - abstand * (len(elemente) - 1)) / 2
    ym = 646
    for fett, zusatz, w in elemente:
        haken(d, x, ym - 10, 24)
        tx = x + 38
        d.text((tx, ym), fett, font=f_fett, fill=TEXT_DUNKEL, anchor="lm")
        if zusatz:
            tx += d.textlength(fett, font=f_fett) + 8
            d.text((tx, ym + 1), zusatz, font=f_zusatz, fill=TEXT_BLAU, anchor="lm")
        x += w + abstand


def angebotsbalken(bild, vorlage, name, zeile2):
    # Innenfläche des Balkens mit dem Verlauf der linken Kante überdecken
    x0, y0, x1, y1 = 152, 719, 1519, 878
    spalte = vorlage.crop((168, y0, 169, y1)).resize((x1 - x0, y1 - y0))
    m = Image.new("L", spalte.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, spalte.width - 1, spalte.height - 1], radius=20, fill=255)
    bild.paste(spalte, (x0, y0), m)

    d = ImageDraw.Draw(bild)
    mx = (x0 + x1) // 2
    # links: Paketname
    d.text((215, 748), "DEIN WEIHNACHTS-ANGEBOT", font=font("Bold", 24), fill=GOLD, anchor="lt")
    schatten = Image.new("RGBA", bild.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(schatten)
    ds.text((217, 785), name, font=font("Black", 76), fill=(40, 0, 0, 170), anchor="lt")
    schatten = schatten.filter(ImageFilter.GaussianBlur(4))
    bild.paste(schatten, (0, 0), schatten)
    d = ImageDraw.Draw(bild)
    d.text((213, 781), name, font=font("Black", 76), fill=(255, 250, 240), anchor="lt")
    # Trennlinie
    d.line([(mx + 120, 745), (mx + 120, 852)], fill=(200, 150, 90), width=2)
    # rechts: Hinweis ohne Preis
    rx = (mx + 120 + x1) // 2
    d.text((rx, 765), zeile2, font=font("SemiBold", 26), fill=GOLD, anchor="mm")
    d.text((rx, 818), "Jetzt anfragen!", font=font("Black", 50), fill=(255, 250, 240), anchor="mm")


def ohne_rabatt(vorlage):
    """Rabatt-Kugel oben rechts entfernen: Fläche zwischen den Hintergrund-
    spalten links (x 1298) und rechts (x 1664) waagerecht auffüllen."""
    x0, x1, y1 = 1298, 1664, 392
    links = _randfarben(vorlage, x0 - 4, x0 + 1, 0, y1)
    rechts = _randfarben(vorlage, x1, x1 + 6, 0, y1)
    flaeche = Image.new("RGB", (x1 - x0, y1))
    px = flaeche.load()
    for y in range(y1):
        for x in range(x1 - x0):
            t = x / (x1 - x0 - 1)
            px[x, y] = tuple(int(links[y][k] * (1 - t) + rechts[y][k] * t) for k in range(3))
    flaeche = flaeche.filter(ImageFilter.GaussianBlur(6))
    m = Image.new("L", flaeche.size, 0)
    ImageDraw.Draw(m).rectangle([8, 0, flaeche.width - 9, y1 - 16], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(6))
    bild = vorlage.copy()
    bild.paste(flaeche, (x0, 0), m)
    return bild


def bauen():
    OUT.mkdir(exist_ok=True)
    vorlage = ohne_rabatt(Image.open(HIER / "vorlage.jpg").convert("RGB"))
    for slug, name, zeile2, schluessel in PAKETE:
        bild = vorlage.copy()
        if len(schluessel) == len(GRUPPEN):
            # Komplett-Pack: Produktfoto und Inhaltsleiste wie in der Vorlage
            angebotsbalken(bild, vorlage, name, zeile2)
            ziel = OUT / f"action-pack-{slug}.jpg"
            bild.save(ziel, quality=95)
            print(ziel)
            continue
        zeile = produktzeile(vorlage, schluessel)
        # oben weich in die Vorlage übergehen, unten hart (Inhaltsleiste folgt)
        m = Image.new("L", zeile.size, 255)
        dm = ImageDraw.Draw(m)
        for i in range(24):
            dm.line([(0, i), (zeile.width, i)], fill=int(255 * i / 24))
        bild.paste(zeile, (0, ZEILE_Y[0]), m)
        inhaltsleiste(bild, [(k, MENGE_GRUPPE[k]) for k in schluessel])
        angebotsbalken(bild, vorlage, name, zeile2)
        ziel = OUT / f"action-pack-{slug}.jpg"
        bild.save(ziel, quality=95)
        print(ziel)

    for slug, name, zeile2, posten in MINI_PAKETE:
        bild = vorlage.copy()
        zeile = produktzeile_einzeln(vorlage, posten)
        # kurzer Übergang, damit keine Dosendeckel der Vorlage durchscheinen
        m = Image.new("L", zeile.size, 255)
        dm = ImageDraw.Draw(m)
        for i in range(9):
            dm.line([(0, i), (zeile.width, i)], fill=int(255 * i / 9))
        bild.paste(zeile, (0, ZEILE_Y[0]), m)
        inhaltsleiste(bild, posten)
        angebotsbalken(bild, vorlage, name, zeile2)
        ziel = OUT / f"action-pack-{slug}.jpg"
        bild.save(ziel, quality=95)
        print(ziel)


if __name__ == "__main__":
    bauen()
