#!/usr/bin/env python3
"""Baut ein Instagram-Reel / TikTok im festen Reel-Stil von Mark von Daak.

    python3 tools/reel/reel.py tools/reel/beispiel.yaml
    python3 tools/reel/reel.py meinreel.yaml --vorschau   # nur Standbilder

Der Stil ist aus zwei Vorbild-Reels abgeleitet (Analyse in
tools/reel/STIL.md): eine durchgehende Trainingsaufnahme ohne Schnitt,
darüber kurze weiße Sätze im unteren Drittel, ein kleines Instagram-Zeichen
mit Handle als Wasserzeichen, das die Seite wechselt, und eine Endkarte mit
abgedunkeltem Bild, großem Instagram-Zeichen und Handle.

Alles wird Bild für Bild mit Pillow gesetzt und an ffmpeg gereicht – die
Schrift bleibt scharf, und es braucht keine Schnitt-App.

Eingabe ist eine YAML-Datei (Muster: tools/reel/beispiel.yaml):

    handle: "@markvondaak.coaching"
    ausgabe: tools/reel/out/disziplin.mp4
    clips:                      # eigene Aufnahmen, hochkant oder quer
      - datei: roh/schulterdruecken.mov
        von: 1.5                # optional, Sekunden
        bis: 16                 # optional
      - datei: bild.jpg         # Fotos gehen auch (langsame Fahrt)
        dauer: 4
    texte:                      # 3–4 Sätze, gleichmäßig verteilt
      - "Disziplin heißt nicht, jeden Tag motiviert zu sein."
      - text: "Sie beginnt an den Tagen, an denen du keine Lust hast."
        von: 4.0                # optional feste Zeiten
        bis: 8.0
    text_start: 0.5             # 3.0 = erst 3 s nur Bewegung (Hook)
    endkarte: 4.0               # Sekunden am Ende (Bild läuft gedimmt weiter)
    musik: null                 # optional eigene, lizenzierte Datei
    ton_original: false         # Originalton der Clips behalten?
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[1]
FONTS = HIER / "fonts"

B, H, FPS = 1080, 1920, 30

# --- Stilwerte (aus den Vorbildern gemessen, auf 1080 × 1920 umgerechnet) ---
TEXT_SCHRIFT = FONTS / "Poppins-SemiBold.ttf"
HANDLE_SCHRIFT = FONTS / "BebasNeue-Regular.ttf"
TEXT_GROESSE = 54            # px
TEXT_BREITE = 800            # max. Zeilenbreite
TEXT_MITTE_Y = 0.755         # Mitte des Textblocks (Anteil der Höhe)
TEXT_ZEILENABSTAND = 1.18
SCHATTEN_DECKKRAFT = 165     # 0–255
SCHATTEN_WEICH = 7
TEXT_EINBLENDEN = 0.25       # s, nur beim ersten Satz (danach harter Wechsel)

WZ_GLYPHE = 58               # kleines Instagram-Zeichen
WZ_HANDLE = 34
WZ_RECHTS = (0.915, 0.255)   # rechter Rand / obere Kante (Anteile)
WZ_LINKS = (0.055, 0.545)    # linker Rand / obere Kante nach dem Wechsel
WZ_WECHSEL = 0.62            # Anteil der Laufzeit bis zur Endkarte
WZ_FARBIG = (2.3, 3.8)       # s, in denen das Zeichen bunt aufleuchtet

END_DIMMEN = 0.30            # Helligkeit des Bildes unter der Endkarte
END_GLYPHE = 165
END_HANDLE = 66
END_GLYPHE_Y = 0.475
END_HANDLE_Y = 0.572

# Instagram-Verlauf (gelb → orange → pink → violett)
IG_VERLAUF = [(254, 218, 117), (250, 126, 30), (214, 41, 118),
              (150, 47, 191), (79, 91, 213)]


# ---------------------------------------------------------------- Helfer ----
def lerp(a, b, t):
    return a + (b - a) * t


def glatt(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def schrift(pfad, groesse):
    return ImageFont.truetype(str(pfad), groesse)


def verlauf(groesse, winkel=45.0, versatz=0.0):
    """Quadratischer Instagram-Verlauf; versatz verschiebt die Farben."""
    klein = 64
    bild = Image.new("RGB", (klein, klein))
    px = bild.load()
    w = math.radians(winkel)
    dx, dy = math.cos(w), math.sin(w)
    n = len(IG_VERLAUF) - 1
    for y in range(klein):
        for x in range(klein):
            t = ((x / klein) * dx + ((klein - y) / klein) * dy) / (abs(dx) + abs(dy))
            t = (t + versatz) % 1.0
            t = 1 - abs(2 * t - 1) if versatz else t  # pendelt beim Animieren
            i = min(int(t * n), n - 1)
            f = t * n - i
            a, b = IG_VERLAUF[i], IG_VERLAUF[i + 1]
            px[x, y] = tuple(int(lerp(a[k], b[k], f)) for k in range(3))
    return bild.resize((groesse, groesse), Image.BICUBIC)


_glyphen = {}


def glyphe_maske(groesse):
    """Instagram-Zeichen (Umriss) als Graustufenmaske, 4-fach überabgetastet."""
    if groesse in _glyphen:
        return _glyphen[groesse]
    s = groesse * 4
    m = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(m)
    strich = round(s * 0.085)
    d.rounded_rectangle([strich / 2, strich / 2, s - strich / 2, s - strich / 2],
                        radius=s * 0.28, outline=255, width=strich)
    r = s * 0.215
    d.ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], outline=255, width=strich)
    p = s * 0.055
    cx, cy = s * 0.745, s * 0.255
    d.ellipse([cx - p, cy - p, cx + p, cy + p], fill=255)
    m = m.resize((groesse, groesse), Image.LANCZOS)
    _glyphen[groesse] = m
    return m


def glyphe(groesse, farbig=0.0, versatz=0.0, deckkraft=1.0):
    """RGBA-Zeichen; farbig 0 = weiß, 1 = Instagram-Verlauf."""
    maske = glyphe_maske(groesse)
    weiss = Image.new("RGB", (groesse, groesse), (255, 255, 255))
    if farbig > 0:
        farbe = Image.blend(weiss, verlauf(groesse, versatz=versatz), farbig)
    else:
        farbe = weiss
    bild = farbe.convert("RGBA")
    a = maske if deckkraft >= 1 else maske.point(lambda v: int(v * deckkraft))
    bild.putalpha(a)
    return bild


def mit_schatten(ebene, deckkraft=SCHATTEN_DECKKRAFT, weich=SCHATTEN_WEICH, dy=3):
    """Legt einen weichen dunklen Schatten unter eine RGBA-Ebene."""
    rand = weich * 3
    w, h = ebene.size
    out = Image.new("RGBA", (w + 2 * rand, h + 2 * rand), (0, 0, 0, 0))
    alpha = ebene.getchannel("A").point(lambda v: v * deckkraft // 255)
    schatten = Image.new("RGBA", ebene.size, (0, 0, 0, 255))
    schatten.putalpha(alpha)
    out.alpha_composite(schatten, (rand, rand + dy))
    out = out.filter(ImageFilter.GaussianBlur(weich))
    if deckkraft >= 200:  # enge Kontur zusätzlich zum weichen Schatten
        eng = Image.new("RGBA", out.size, (0, 0, 0, 0))
        eng.alpha_composite(schatten, (rand, rand + 1))
        out.alpha_composite(eng.filter(ImageFilter.GaussianBlur(2.5)))
    out.alpha_composite(ebene, (rand, rand))
    return out, rand


def umbrechen(text, font, breite):
    """Bricht ausgeglichen um (keine Einzelwörter in der letzten Zeile)."""
    woerter = text.split(" ")  # geschützte Leerzeichen (\u00a0) halten zusammen
    zeilen, akt = [], ""
    for w in woerter:
        probe = (akt + " " + w).strip()
        if font.getlength(probe) <= breite or not akt:
            akt = probe
        else:
            zeilen.append(akt)
            akt = w
    zeilen.append(akt)
    # Ausgleich: solange die letzte Zeile viel kürzer ist, Wörter nach unten
    if len(zeilen) >= 2:
        for _ in range(6):
            vor, letzte = zeilen[-2].split(" "), zeilen[-1]
            if len(vor) < 2:
                break
            neu_letzte = vor[-1] + " " + letzte
            if (font.getlength(neu_letzte) <= breite and
                    font.getlength(neu_letzte) <= font.getlength(" ".join(vor[:-1])) * 1.05):
                zeilen[-2], zeilen[-1] = " ".join(vor[:-1]), neu_letzte
            else:
                break
    return zeilen


_textsprites = {}


def textsprite(text):
    if text in _textsprites:
        return _textsprites[text]
    font = schrift(TEXT_SCHRIFT, TEXT_GROESSE)
    zeilen = umbrechen(text, font, TEXT_BREITE)
    zh = round(TEXT_GROESSE * TEXT_ZEILENABSTAND)
    w = TEXT_BREITE + 40
    h = zh * len(zeilen) + 20
    ebene = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ebene)
    for i, z in enumerate(zeilen):
        d.text((w / 2, 8 + i * zh + zh / 2), z, font=font, fill=(255, 255, 255, 255),
               anchor="mm")
    sprite = mit_schatten(ebene, SCHATTEN_DECKKRAFT, SCHATTEN_WEICH)
    _textsprites[text] = sprite
    return sprite


def handle_sprite(handle, groesse):
    font = schrift(HANDLE_SCHRIFT, groesse)
    text = handle.upper()
    w = int(font.getlength(text)) + 8
    ebene = Image.new("RGBA", (w, groesse + 8), (0, 0, 0, 0))
    ImageDraw.Draw(ebene).text((4, 4), text, font=font, fill=(255, 255, 255, 255))
    return ebene


def einfuegen(rahmen, sprite, x, y, deckkraft=1.0):
    if deckkraft <= 0:
        return
    if deckkraft < 1:
        sprite = sprite.copy()
        sprite.putalpha(sprite.getchannel("A").point(lambda v: int(v * deckkraft)))
    rahmen.alpha_composite(sprite, (int(round(x)), int(round(y))))



# ------------------------------------------------- Varianten-Bausteine ----
WUCHT_SCHRIFT = FONTS / "Anton-Regular.ttf"      # schmale, schwere Versalien
WUCHT_GROSS = 168
WUCHT_KLEIN = 72
MARKE_SCHRIFT = FONTS / "Poppins-BoldItalic.ttf"
MARKE_GROESSE = 44
MARKE_Y = 0.773
MARKE_FARBE = (236, 222, 190)                     # helles Gold wie im Vorbild
TAG_SCHRIFT = FONTS / "Cinzel.ttf"               # Serifen-Versalien
TAG_GROESSE = 22
TAG_Y = 0.50
BALKEN = 240                                      # px oben/unten → Bildfeld 3:4


def marke_sprite(text):
    """Schräger, gesperrter Markenschriftzug unten mittig (Vorbild @gym.zenoz)."""
    font = schrift(MARKE_SCHRIFT, MARKE_GROESSE)
    text = " ".join(text.upper())                    # gesperrt
    text = text.replace("   ", "     ")              # Wortabstand größer
    w = int(font.getlength(text)) + 20
    ebene = Image.new("RGBA", (w, MARKE_GROESSE + 24), (0, 0, 0, 0))
    ImageDraw.Draw(ebene).text((10, 6), text, font=font, fill=MARKE_FARBE + (255,))
    return mit_schatten(ebene, 210, 5, 2)[0]


def tag_sprite(text):
    """Winzige, weit gesperrte Serifen-Zeile mittig („DONT BE LAZY“-Stil)."""
    font = schrift(TAG_SCHRIFT, TAG_GROESSE)
    try:
        font.set_variation_by_name("Bold")
    except Exception:
        pass
    text = "  ".join(text.upper()).replace("     ", "        ")
    w = int(font.getlength(text)) + 16
    ebene = Image.new("RGBA", (w, TAG_GROESSE + 16), (0, 0, 0, 0))
    ImageDraw.Draw(ebene).text((8, 4), text, font=font, fill=(255, 255, 255, 200))
    return mit_schatten(ebene, 150, 3, 1)[0]


_wortsprites = {}


def wort_sprite(wort, groesse):
    key = (wort, groesse)
    if key not in _wortsprites:
        font = schrift(WUCHT_SCHRIFT, groesse)
        w = int(font.getlength(wort)) + 8
        ebene = Image.new("RGBA", (w, int(groesse * 1.35)), (0, 0, 0, 0))
        ImageDraw.Draw(ebene).text((4, 0), wort, font=font, fill=(255, 255, 255, 255))
        _wortsprites[key] = mit_schatten(ebene, 170, 9, 3)
    return _wortsprites[key]


def wucht_layout(tx):
    """Zeilen aus „klein|*GROSS*“ → Liste (wort, größe, x, y) + Zeitplan je Wort."""
    zeilen = [z.strip() for z in tx["text"].split("|")]
    ausr = tx.get("ausrichtung", "links")
    y = H * float(tx.get("y", 0.20))
    rand_x = B * 0.065
    woerter = []
    for z in zeilen:
        gross = z.startswith("*") and z.endswith("*")
        z = z.strip("*").upper()
        g = WUCHT_GROSS if gross else WUCHT_KLEIN
        font = schrift(WUCHT_SCHRIFT, g)
        # zu breite große Zeilen verkleinern
        while font.getlength(z) > B * 0.87 and g > 60:
            g -= 6
            font = schrift(WUCHT_SCHRIFT, g)
        breite = font.getlength(z)
        x = rand_x if ausr == "links" else (B - breite) / 2
        luecke = font.getlength(" ")
        for w in z.split():
            woerter.append((w, g, x, y))
            x += font.getlength(w) + luecke
        y += g * (1.02 if gross else 1.12)
    dauer = tx["bis"] - tx["von"]
    takt = float(tx.get("wort_takt", min(0.32, dauer * 0.7 / max(len(woerter), 1))))
    return [(w, g, x, y, tx["von"] + i * takt) for i, (w, g, x, y) in enumerate(woerter)]


_korn = []


def korn(n):
    if not _korn:
        import random
        rnd = random.Random(7)
        for _ in range(4):
            k = Image.effect_noise((B // 2, H // 2), 48).resize((B, H), Image.BILINEAR)
            _korn.append(Image.merge("RGB", (k, k, k)))
            rnd.random()
    return _korn[n % len(_korn)]


# ------------------------------------------------------------ Aufnahmen ----
def probe_dauer(pfad):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", str(pfad)], capture_output=True, text=True,
                         check=True).stdout
    return float(json.loads(out)["format"]["duration"])


BILDENDUNGEN = {".jpg", ".jpeg", ".png", ".webp"}

# Farblooks (ffmpeg-Filter). Abgeleitet aus den Vorbildern:
#   standard – leicht kontrastreich, warm (Vorbilder 1+2, Gym-Clips)
#   warm     – Kino-Amber: tiefe Schatten, goldene Lichter, Vignette (@gym.zenoz)
#   kalt     – kühle Blau-/Petrol-Schatten, neutrale Haut (Gymshark „Winter Arc“)
#   sw       – Schwarzweiß, harter Kontrast, Filmkorn (Backstage-Doku)
LOOKS = {
    "standard": "eq=contrast=1.08:brightness=-0.015:saturation=1.06,"
                "colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02",
    "warm": "eq=contrast=1.16:brightness=-0.035:saturation=1.08,"
            "colorbalance=rs=0.02:bs=-0.06:rm=0.07:gm=0.01:bm=-0.09:rh=0.05:bh=-0.07,"
            "vignette=angle=0.5",
    "kalt": "eq=contrast=1.12:brightness=-0.02:saturation=0.92,"
            "colorbalance=rs=-0.05:gs=0.01:bs=0.09:rm=-0.01:bm=0.03:rh=0.04:bh=-0.02,"
            "vignette=angle=0.45",
    "sw": "hue=s=0,eq=contrast=1.28:brightness=-0.03,vignette=angle=0.5",
    # dunkel – Low-Key wie @joshuamaier_ (Ø-Helligkeit ~12 %): tiefe Schatten,
    #          entsättigt, Haut leicht warm, Lichter bleiben
    "dunkel": "eq=contrast=1.18:brightness=-0.07:saturation=0.82:gamma=0.92,"
              "colorbalance=rs=0.01:bs=0.02:rm=0.04:bm=-0.03,vignette=angle=0.55",
}


def look_filter(look):
    if look is True or look is None:
        return LOOKS["standard"]
    if look is False:
        return None
    return LOOKS[look]


def _bild_filtern(bild, filt):
    """Ein Foto einmal durch denselben ffmpeg-Filter schicken wie die Videos."""
    if not filt:
        return bild
    w, h = bild.size
    w, h = w - w % 2, h - h % 2
    bild = bild.crop((0, 0, w, h))
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{w}x{h}", "-i", "-", "-vf", filt + ",format=rgb24",
                          "-f", "rawvideo", "-"], input=bild.tobytes(),
                         capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (w, h), out)


BILDQUALITAET = None        # „hoch“: stabilisieren, entrauschen, nachschärfen


def _stabil_daten(pfad, von, dauer):
    """Pass 1 von vidstab: Verwacklungen messen (Datei im Ausgabeordner)."""
    import hashlib
    ziel = HIER / "out" / "stabil"
    ziel.mkdir(parents=True, exist_ok=True)
    trf = ziel / (hashlib.md5(f"{pfad}|{von}|{dauer}".encode()).hexdigest() + ".trf")
    if not trf.exists():
        cmd = ["ffmpeg", "-v", "error", "-ss", str(von)]
        if dauer is not None:
            cmd += ["-t", str(dauer)]
        cmd += ["-i", str(pfad), "-an", "-vf",
                f"vidstabdetect=shakiness=6:accuracy=15:result={trf}", "-f", "null", "-"]
        subprocess.run(cmd, check=True)
    return trf


def clip_frames(clip, look):
    """Liefert Einzelbilder (PIL, 1080 × 1920) eines Clips."""
    pfad = Path(clip["datei"])
    if not pfad.is_absolute():
        pfad = (WURZEL / pfad) if (WURZEL / pfad).exists() else pfad
    if pfad.suffix.lower() in BILDENDUNGEN:
        dauer = float(clip.get("dauer", 4))
        foto = ImageOps.exif_transpose(Image.open(pfad)).convert("RGB")  # Handy-Drehung
        foto = _bild_filtern(foto, look_filter(look))
        fw, fh = foto.size
        if clip.get("motiv"):
            yield from _foto_einpassen(foto, clip, dauer, look)
            return
        s = max(B / fw, H / fh) * 1.10
        foto = foto.resize((round(fw * s), round(fh * s)), Image.LANCZOS)
        n = round(dauer * FPS)
        for i in range(n):
            t = glatt(i / max(n - 1, 1))
            z = lerp(1.0, 1.08, t)                   # langsame Fahrt hinein
            cw, ch = foto.width / z, foto.height / z
            cx = foto.width / 2
            cy = foto.height / 2 - lerp(0, foto.height * 0.02, t)
            box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
            bild = foto.resize((B, H), Image.BICUBIC, box=box)
            yield bild
        return

    von = float(clip.get("von", 0))
    bis = clip.get("bis")
    filt = (f"scale={B}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={B}:{H},fps={FPS},format=rgb24")
    hoch = clip.get("bildqualitaet", BILDQUALITAET) == "hoch"
    if hoch:                                         # nach dem Hochrechnen schärfen
        filt = filt.replace(f"crop={B}:{H},", f"crop={B}:{H},cas=0.55,")
    if look_filter(look):
        filt = look_filter(look) + "," + filt
    if clip.get("spiegeln"):                         # Frontkamera: Schrift wieder lesbar
        filt = "hflip," + filt
    if hoch:                                         # vorher: ruhig + rauscharm
        trf = _stabil_daten(pfad, von, None if bis is None else float(bis) - von)
        filt = (f"vidstabtransform=input={trf}:smoothing=24:optzoom=1:interpol=bicubic,"
                f"hqdn3d=2:2:6:6," + filt)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(von)]
    if bis is not None:
        cmd += ["-t", str(float(bis) - von)]
    cmd += ["-i", str(pfad), "-an", "-vf", filt, "-f", "rawvideo", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    groesse = B * H * 3
    try:
        while True:
            daten = proc.stdout.read(groesse)
            if len(daten) < groesse:
                break
            yield Image.frombytes("RGB", (B, H), daten)
    finally:
        if proc.poll() is None:                      # vorzeitig beendet: still abbrechen
            proc.terminate()
        proc.stdout.close()
        proc.wait()


def _foto_einpassen(foto, clip, dauer, look):
    """Foto so setzen, dass das Motiv (z. B. der Teller) ganz im Bild ist.

    motiv: [x0, y0, x1, y1] als Anteile des Fotos (0–1)
    motiv_breite: Anteil der Bildbreite (Standard 0.86)
    motiv_y: Mitte des Motivs als Anteil der Höhe (Standard 0.42 – über dem Text)
    Lücken füllt dasselbe Foto, groß, weichgezeichnet und abgedunkelt; die
    Kanten des Vordergrunds laufen weich aus. Leichte Fahrt hinein (+4 %)."""
    fw, fh = foto.size
    x0, y0, x1, y1 = clip["motiv"]
    mw, mh = (x1 - x0) * fw, (y1 - y0) * fh
    breite = float(clip.get("motiv_breite", 0.86))
    s = min(breite * B / mw, 0.62 * H / mh)
    mitte = ((x0 + x1) / 2 * fw, (y0 + y1) / 2 * fh)
    ziel = (B / 2, H * float(clip.get("motiv_y", 0.42)))

    hs = max(B / fw, H / fh) * 1.15
    hg = foto.resize((round(fw * hs), round(fh * hs)), Image.LANCZOS)
    hg = hg.crop(((hg.width - B) // 2, (hg.height - H) // 2,
                  (hg.width - B) // 2 + B, (hg.height - H) // 2 + H))
    hg = hg.filter(ImageFilter.GaussianBlur(40))
    hg = Image.blend(hg, Image.new("RGB", (B, H), (0, 0, 0)), 0.35)

    n = round(dauer * FPS)
    for i in range(n):
        z = s * lerp(1.0, 1.04, glatt(i / max(n - 1, 1)))
        vw, vh = round(fw * z), round(fh * z)
        vg = foto.resize((vw, vh), Image.BICUBIC)
        maske = Image.new("L", (vw, vh), 0)
        rand = 60
        ImageDraw.Draw(maske).rectangle([rand, rand, vw - rand, vh - rand], fill=255)
        maske = maske.filter(ImageFilter.GaussianBlur(rand / 2))
        bild = hg.copy()
        bild.paste(vg, (round(ziel[0] - mitte[0] * z), round(ziel[1] - mitte[1] * z)), maske)
        yield bild


def clip_dauer(clip):
    pfad = Path(clip["datei"])
    if not pfad.is_absolute() and (WURZEL / pfad).exists():
        pfad = WURZEL / pfad
    if pfad.suffix.lower() in BILDENDUNGEN:
        return float(clip.get("dauer", 4))
    von = float(clip.get("von", 0))
    bis = clip.get("bis")
    return (float(bis) if bis is not None else probe_dauer(pfad)) - von


# -------------------------------------------------------------- Zeitplan ----
def zeitplan(cfg, gesamt):
    end_start = gesamt - float(cfg.get("endkarte", 4.0))
    start = float(cfg.get("text_start", 0.5))
    texte = [t if isinstance(t, dict) else {"text": t} for t in cfg.get("texte") or []]
    frei = [t for t in texte if "von" not in t]
    if frei:
        schritt = (end_start - start) / len(texte)
        for i, t in enumerate(texte):
            t.setdefault("von", start + i * schritt)
    for i, t in enumerate(texte):
        if "bis" not in t:
            t["bis"] = texte[i + 1]["von"] if i + 1 < len(texte) else gesamt
    return texte, end_start


# ----------------------------------------------------------------- Bauen ----
def bauen(cfg, vorschau=False):
    global SCHATTEN_DECKKRAFT, SCHATTEN_WEICH
    # Unruhiger, heller Hintergrund (z. B. Essen): stärkerer Schatten
    if cfg.get("schatten") == "stark":
        SCHATTEN_DECKKRAFT, SCHATTEN_WEICH = 235, 10
    global BILDQUALITAET
    BILDQUALITAET = cfg.get("bildqualitaet")
    look = cfg.get("look", True)
    handle = cfg.get("handle", "@markvondaak.coaching")
    clips = cfg["clips"]
    dauern = [clip_dauer(c) for c in clips]
    gesamt = sum(dauern)
    texte, end_start = zeitplan(cfg, gesamt)
    wechsel = cfg.get("wasserzeichen_wechsel", WZ_WECHSEL * end_start)

    textart = cfg.get("textart", "satz")            # satz | wucht
    if textart == "wucht":
        for tx in texte:
            tx["layout"] = wucht_layout(tx)
    marke = marke_sprite(cfg["marke"]) if cfg.get("marke") else None
    tag = tag_sprite(cfg["tagline"]) if cfg.get("tagline") else None
    balken = bool(cfg.get("balken"))
    grenzen, anfang = [], 0.0
    for c, d in zip(clips, dauern):
        if c.get("blende") == "schwarz" and anfang > 0:
            grenzen.append(anfang)
        anfang += d
    if cfg.get("look") == "sw":
        print("Look: Schwarzweiß mit Filmkorn")

    def schwarzblende(t):
        f = 1.0
        for b in grenzen:
            if b - 0.25 <= t < b:
                f = min(f, 1 - (t - (b - 0.25)) / 0.25)
            elif b <= t < b + 0.4:
                f = min(f, glatt((t - b) / 0.4))
        return f

    wz_handle = handle_sprite(handle, WZ_HANDLE)
    end_handle, end_rand = mit_schatten(handle_sprite(handle, END_HANDLE), 120, 6)
    end_logo = None                                  # Kundenlogo statt großem IG-Zeichen
    if cfg.get("endkarte_logo"):
        lp = Path(cfg["endkarte_logo"])
        lp = lp if lp.is_absolute() else WURZEL / lp
        end_logo = Image.open(lp).convert("RGBA")
        lb = int(B * float(cfg.get("endkarte_logo_breite", 0.56)))
        end_logo = end_logo.resize((lb, round(end_logo.height * lb / end_logo.width)), Image.LANCZOS)
    end_zeilen = []                                  # z. B. Studio + Adresse
    for i, z in enumerate(cfg.get("endkarte_zeilen") or []):
        g = 46 if i == 0 else 36
        font = schrift(FONTS / "Poppins-SemiBold.ttf", g)
        ebene = Image.new("RGBA", (int(font.getlength(z)) + 12, int(g * 1.5)), (0, 0, 0, 0))
        farbe = (255, 255, 255, 255) if i == 0 else (205, 205, 205, 255)
        ImageDraw.Draw(ebene).text((6, 2), z, font=font, fill=farbe)
        end_zeilen.append(mit_schatten(ebene, 140, 6)[0])

    ausgabe = Path(cfg.get("ausgabe", HIER / "out" / "reel.mp4"))
    if not ausgabe.is_absolute():
        ausgabe = WURZEL / ausgabe
    ausgabe.parent.mkdir(parents=True, exist_ok=True)

    print(f"Laufzeit {gesamt:.1f} s · Endkarte ab {end_start:.1f} s · "
          f"Wasserzeichen wechselt bei {wechsel:.1f} s")
    for t in texte:
        print(f"  {t['von']:5.1f}–{t['bis']:5.1f} s  {t['text']}")

    def setzen(rahmen, t):
        if cfg.get("look") == "sw":
            rahmen = Image.blend(rahmen, korn(round(t * FPS)), 0.07)
        f = schwarzblende(t)
        if f < 1:
            rahmen = Image.blend(Image.new("RGB", rahmen.size), rahmen, f)
        rahmen = rahmen.convert("RGBA")
        if balken:
            d = ImageDraw.Draw(rahmen)
            d.rectangle([0, 0, B, BALKEN], fill=(0, 0, 0, 255))
            d.rectangle([0, H - BALKEN, B, H], fill=(0, 0, 0, 255))
        if tag is not None:                       # bleibt stehen, wird mit der Endkarte gedimmt
            einfuegen(rahmen, tag, (B - tag.width) / 2, H * TAG_Y - tag.height / 2,
                      glatt((t - 0.1) / 0.3))
        if marke is not None and t < end_start:
            einfuegen(rahmen, marke, (B - marke.width) / 2, H * MARKE_Y - marke.height / 2,
                      glatt((t - 0.2) / 0.4))
        # 1a) Wucht-Text: Wort für Wort, große Versalien
        if textart == "wucht":
            for tx in texte:
                if tx["von"] <= t < tx["bis"]:
                    for w, g, x, y, ab in tx["layout"]:
                        if t < ab:
                            continue
                        sp, rd = wort_sprite(w, g)
                        p = glatt((t - ab) / 0.12)
                        if p < 1:
                            z = lerp(1.22, 1.0, p)
                            sp = sp.resize((round(sp.width * z), round(sp.height * z)),
                                           Image.BILINEAR)
                        einfuegen(rahmen, sp, x - rd - (sp.width - wort_sprite(w, g)[0].width) / 2,
                                  y - rd - (sp.height - wort_sprite(w, g)[0].height) / 2, p)
        # 1b) Satz im unteren Drittel
        for i, tx in enumerate(texte if textart == "satz" else []):
            if tx["von"] <= t < tx["bis"]:
                sprite, rand = textsprite(tx["text"])
                deck = glatt((t - tx["von"]) / TEXT_EINBLENDEN) if i == 0 else 1.0
                x = (B - sprite.width) / 2
                y = H * float(tx.get("y", TEXT_MITTE_Y)) - sprite.height / 2
                einfuegen(rahmen, sprite, x, y, deck)
        # 2) kleines Wasserzeichen (vor der Endkarte)
        if t < end_start:
            deck = glatt((t - 0.15) / 0.35)
            farbig = 0.0
            if WZ_FARBIG[0] <= t <= WZ_FARBIG[1]:
                farbig = min(glatt((t - WZ_FARBIG[0]) / 0.3),
                             glatt((WZ_FARBIG[1] - t) / 0.3))
            g = glyphe(WZ_GLYPHE, farbig, versatz=(t * 0.25) % 1 if farbig else 0)
            g, gr = mit_schatten(g, 110, 4, 2)
            hs, hr = mit_schatten(wz_handle, 110, 4, 2)
            if t < wechsel:
                rechts = B * WZ_RECHTS[0]
                oben = H * WZ_RECHTS[1]
                gx = rechts - WZ_GLYPHE * 1.35 - gr
                hx = rechts - wz_handle.width - hr
            else:
                links = B * WZ_LINKS[0]
                oben = H * WZ_LINKS[1]
                gx = links - gr
                hx = links - hr
            einfuegen(rahmen, g, gx, oben - gr, deck)
            einfuegen(rahmen, hs, hx, oben + WZ_GLYPHE * 1.45 - hr, deck)
        # 3) Endkarte: Bild dimmen, großes Zeichen + Handle
        if t >= end_start:
            e = t - end_start
            dimm = lerp(1.0, END_DIMMEN, glatt(e / 0.35))
            schwarz = Image.new("RGBA", rahmen.size, (0, 0, 0, int(255 * (1 - dimm))))
            rahmen.alpha_composite(schwarz)
            dauer = gesamt - end_start
            auf = glatt((e - 0.15) / 0.35)
            farbig = min(glatt((e - 0.45) / 0.35), glatt((dauer - 1.3 - e) / 0.4))
            if end_logo is not None:
                z = lerp(0.92, 1.0, auf)
                lg = end_logo.resize((round(end_logo.width * z), round(end_logo.height * z)), Image.LANCZOS)
                ly = H * 0.44 - lg.height / 2
                einfuegen(rahmen, lg, (B - lg.width) / 2, ly, auf)
                hy = H * 0.44 + end_logo.height / 2 + 70
                kg = round(END_HANDLE * 0.9)          # kleines IG-Zeichen vor dem Handle
                g = glyphe(kg, farbig, versatz=(e * 0.35) % 1 if farbig > 0 else 0)
                gesamtb = kg + 22 + end_handle.width
                x0 = (B - gesamtb) / 2
                d = glatt((e - 0.3) / 0.35)
                einfuegen(rahmen, g, x0, hy - kg / 2, d)
                einfuegen(rahmen, end_handle, x0 + kg + 22, hy - end_handle.height / 2, d)
                zy = hy + end_handle.height / 2 + 34
            else:
                groesse = round(END_GLYPHE * lerp(0.86, 1.0, auf))
                g = glyphe(groesse, farbig, versatz=(e * 0.35) % 1 if farbig > 0 else 0)
                einfuegen(rahmen, g, (B - groesse) / 2, H * END_GLYPHE_Y - groesse / 2, auf)
                einfuegen(rahmen, end_handle, (B - end_handle.width) / 2,
                          H * END_HANDLE_Y - end_handle.height / 2, glatt((e - 0.3) / 0.35))
                zy = H * END_HANDLE_Y + end_handle.height / 2 + 40
            for k, zs in enumerate(end_zeilen):
                einfuegen(rahmen, zs, (B - zs.width) / 2, zy, glatt((e - 0.55 - 0.15 * k) / 0.35))
                zy += zs.height + 4
        return rahmen.convert("RGB")

    def alle_frames():
        # Bildzahl je Clip exakt an die Zeitachse binden (kumuliert gerundet):
        # sonst summieren sich bei vielen kurzen Schnitten Extra-Bilder, das
        # Bild läuft dem Ton davon und der Encoder bricht ab.
        bisher, ende = 0, 0.0
        for clip, d in zip(clips, dauern):
            ende += d
            soll = round(ende * FPS) - bisher
            letztes = None
            for k, f in enumerate(clip_frames(clip, look)):
                if k >= soll:
                    break
                letztes = f
                yield f
            else:
                k = (k + 1) if letztes is not None else 0
                while k < soll and letztes is not None:  # zu wenig Bilder: letztes halten
                    yield letztes
                    k += 1
            bisher += soll

    if vorschau:
        zeiten = [t["von"] + (1.2 if textart == "wucht" else 0.6) for t in texte] + \
                 [z + 0.5 for z in grenzen] + [end_start + 1.5]
        if not texte:
            zeiten = [1.0, end_start / 2] + zeiten
        ziel = {round(z * FPS) for z in zeiten}
        bilder = []
        for i, f in enumerate(alle_frames()):
            if i in ziel:
                bilder.append(setzen(f, i / FPS).resize((B // 3, H // 3), Image.LANCZOS))
        blatt = Image.new("RGB", ((B // 3) * len(bilder), H // 3))
        for i, b in enumerate(bilder):
            blatt.paste(b, (i * (B // 3), 0))
        pfad = ausgabe.with_suffix(".vorschau.png")
        blatt.save(pfad)
        print("Vorschau:", pfad)
        return pfad

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{B}x{H}", "-r", str(FPS), "-i", "-"]
    audio = _tonspur(cfg, clips, gesamt, end_start)
    if audio:
        cmd += audio["eingaenge"] + ["-filter_complex", audio["filter"],
                                     "-map", "0:v", "-map", "[ton]", "-c:a", "aac",
                                     "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-movflags", "+faststart", "-t", f"{gesamt:.3f}",
            str(ausgabe)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    for f in alle_frames():
        enc.stdin.write(setzen(f, n / FPS).tobytes())
        n += 1
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg ist fehlgeschlagen")
    print(f"Fertig: {ausgabe} ({n} Bilder)")
    return ausgabe


def _tonspur(cfg, clips, gesamt, end_start):
    """Musik bis zur Endkarte (kurz ausblenden, wie im Vorbild), danach Stille."""
    musik = cfg.get("musik")
    if not musik and not cfg.get("ton_original"):
        return None
    eingaenge, teile = [], []
    idx = 1
    if musik:
        pfad = Path(musik)
        if not pfad.is_absolute():
            pfad = WURZEL / pfad
        eingaenge += ["-i", str(pfad)]
        ende = gesamt if cfg.get("musik_durch") else end_start
        teile.append(f"[{idx}:a]atrim=0:{ende:.3f},afade=t=in:d=0.05,"
                     f"afade=t=out:st={max(ende - 0.25, 0):.3f}:d=0.25,"
                     f"apad=whole_dur={gesamt:.3f}[m]")
        idx += 1
    if cfg.get("ton_original"):
        quellen = []
        for c in clips:
            p = Path(c["datei"])
            if p.suffix.lower() in BILDENDUNGEN:
                continue
            if not p.is_absolute():
                p = WURZEL / p
            von = float(c.get("von", 0))
            bis = c.get("bis")
            eingaenge += ["-ss", str(von)] + (["-t", str(float(bis) - von)] if bis else []) + \
                         ["-i", str(p)]
            d = clip_dauer(c)
            # kurze Blenden an jedem Schnitt, damit nichts knackt
            teile.append(f"[{idx}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,"
                         f"afade=t=out:st={max(d - 0.04, 0):.3f}:d=0.04[a{idx}]")
            quellen.append(f"[a{idx}]")
            idx += 1
        if quellen:
            norm = ",loudnorm=I=-15:TP=-1.5:LRA=11" if cfg.get("ton_normalisieren") else ""
            teile.append("".join(quellen) + f"concat=n={len(quellen)}:v=0:a=1{norm},"
                         f"volume={cfg.get('ton_original_lautstaerke', 0.35)},"
                         f"apad=whole_dur={gesamt:.3f}[o]")
    namen = [n for n, ok in (("[m]", musik), ("[o]", cfg.get("ton_original"))) if ok]
    if len(namen) == 2:
        teile.append("[m][o]amix=inputs=2:normalize=0[ton]")
    else:
        teile[-1] = teile[-1].rsplit("[", 1)[0] + "[ton]"
    return {"eingaenge": eingaenge, "filter": ";".join(teile)}


def sichten(pfad, takt=0.5, ziel=None):
    """Kontaktbogen einer Rohaufnahme: alle `takt` s ein Bild mit Zeitstempel,
    dazu Schnitte (Szenenwechsel), Stille und Lautstärke – zum Auswählen
    des besten Abschnitts (von/bis) für das Reel."""
    pfad = Path(pfad)
    ziel = Path(ziel or HIER / "out" / "sichtung")
    ziel.mkdir(parents=True, exist_ok=True)
    muster = ziel / f"{pfad.stem}_%02d.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pfad), "-vf",
                    f"fps={1 / takt},scale=240:-2,drawtext=text='%{{pts\\:hms}}':"
                    "x=5:y=5:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,"
                    "tile=6x3", str(muster)], check=True)
    info = subprocess.run(
        ["ffmpeg", "-i", str(pfad), "-vf", "select='gt(scene,0.25)',showinfo",
         "-af", "volumedetect,silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    schnitte = [z.split("pts_time:")[1].split()[0] for z in info.splitlines()
                if "pts_time:" in z]
    print(f"Dauer {probe_dauer(pfad):.1f} s")
    print("Schnitte bei:", ", ".join(schnitte) or "keine (durchgehende Aufnahme)")
    for z in info.splitlines():
        if "silence_" in z or "mean_volume" in z or "max_volume" in z:
            print(" ", z.split("] ")[-1])
    bogen = sorted(ziel.glob(f"{pfad.stem}_*.png"))
    for b in bogen:
        print("Kontaktbogen:", b)
    return bogen


def verschriften(pfad, sprache=None):
    """Sprache im Clip verschriften (faster-whisper, Modell small) – damit
    Texte im Reel zum Gesagten passen und Wörter auf die Stimme getaktet
    werden können. Gibt Sätze und Wortzeiten aus."""
    import tempfile
    import wave
    import numpy as np
    from faster_whisper import WhisperModel
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "ton.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pfad), "-ac", "1",
                        "-ar", "16000", str(wav)], check=True)
        w = wave.open(str(wav))
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    modell = WhisperModel("small", device="cpu", compute_type="int8")
    segs, info = modell.transcribe(audio, language=sprache, vad_filter=True,
                                   word_timestamps=True)
    print(f"== {Path(pfad).name} ({info.language})")
    for seg in segs:
        print(f"{seg.start:5.1f}–{seg.end:5.1f}  {seg.text.strip()}")
        print("       " + " ".join(f"{w.word.strip()}@{w.start:.2f}" for w in seg.words))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("yaml", nargs="?")
    ap.add_argument("--vorschau", action="store_true", help="nur Kontaktbogen-PNG")
    ap.add_argument("--sichten", metavar="VIDEO", nargs="+",
                    help="Rohaufnahme(n) sichten: Kontaktbogen + Schnitte + Ton")
    ap.add_argument("--takt", type=float, default=0.5, help="Sekunden je Bild beim Sichten")
    ap.add_argument("--verschriften", metavar="VIDEO", nargs="+",
                    help="Sprache im Clip verschriften (Sätze + Wortzeiten)")
    ap.add_argument("--sprache", default=None, help="z. B. de; leer = automatisch")
    a = ap.parse_args()
    if a.verschriften:
        for v in a.verschriften:
            verschriften(v, a.sprache)
        return
    if a.sichten:
        for v in a.sichten:
            sichten(v, a.takt)
        return
    if not a.yaml:
        ap.error("YAML-Datei angeben (oder --sichten VIDEO)")
    cfg = yaml.safe_load(Path(a.yaml).read_text(encoding="utf-8"))
    bauen(cfg, vorschau=a.vorschau)


if __name__ == "__main__":
    main()
