#!/usr/bin/env python3
"""Bindet Übungsbilder in die App und ins Coach-Cockpit ein.

    python3 coaching/build/uebungsbilder.py

Quellen, in dieser Reihenfolge:
1. Eigene Bilder: coaching/build/uebungsbilder/<übungs-id>.jpg (oder .png/.webp),
   z. B. eigene Fotos oder in Canva erzeugte Bilder. Ein Bild je Übung.
2. Free Exercise DB (gemeinfrei, github.com/yuhonas/free-exercise-db): die
   Zuordnung steht in build/uebungsbilder.json unter "fedb". Zwei Bilder je
   Übung (Start- und Endposition). Sie werden beim ersten Lauf geladen und unter
   build/uebungsbilder/_fedb/ zwischengespeichert.
3. "wie": eine Übung nutzt die Bilder einer anderen.

Jedes Bild wird mittig auf 3:2 zugeschnitten, auf 480 × 320 verkleinert und
als JPEG unter coaching/bilder/uebungen/<id>-1.jpg (-2.jpg) gespeichert. Danach
trägt das Skript in daten/uebungen.json das Feld `bilder` (Anzahl) ein und
entfernt es bei Übungen ohne Bild. Nach dem Lauf VERSION in sw.js erhöhen.
"""

import importlib.util
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

APP = Path(__file__).resolve().parents[1]
QUELLE = APP / "build" / "uebungsbilder"
CACHE = QUELLE / "_fedb"
ZIEL = APP / "bilder" / "uebungen"
ZUORDNUNG = APP / "build" / "uebungsbilder.json"
DATEN = APP / "daten" / "uebungen.json"
FEDB = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"
GROESSE = (480, 320)


def speichern_json(daten):
    spec = importlib.util.spec_from_file_location("uv", APP / "build" / "uebungsvideos.py")
    uv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uv)
    uv.speichern(daten)


def verkleinern(quelle, ziel):
    bild = ImageOps.exif_transpose(Image.open(quelle)).convert("RGB")
    bild = ImageOps.fit(bild, GROESSE, Image.LANCZOS)
    bild.save(ziel, "JPEG", quality=72, optimize=True, progressive=True)


_INDEX = {}


def fedb_index():
    """Bildpfade je Übung laut exercises.json der Free Exercise DB."""
    if not _INDEX:
        CACHE.mkdir(parents=True, exist_ok=True)
        pfad = CACHE / "exercises.json"
        if not pfad.exists():
            urllib.request.urlretrieve(FEDB.replace("exercises/", "dist/exercises.json"), pfad)
        for x in json.loads(pfad.read_text(encoding="utf-8")):
            _INDEX[x["id"]] = x["images"]
    return _INDEX


def fedb_bilder(ordner):
    pfade = []
    for nr, rel in enumerate(fedb_index().get(ordner, [])[:2]):
        pfad = CACHE / f"{ordner}-{nr}.jpg"
        if not pfad.exists():
            try:
                urllib.request.urlretrieve(FEDB + rel, pfad)
            except OSError as fehler:
                print(f"  {rel} nicht geladen: {fehler}")
                continue
        pfade.append(pfad)
    return pfade


def main():
    zuordnung = json.loads(ZUORDNUNG.read_text(encoding="utf-8"))
    daten = json.loads(DATEN.read_text(encoding="utf-8"))
    ZIEL.mkdir(parents=True, exist_ok=True)
    eigene = {p.stem: p for p in QUELLE.iterdir()
              if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}}

    def quellen(uid):
        if uid in eigene:
            return [eigene[uid]]
        if uid in zuordnung.get("fedb", {}):
            return fedb_bilder(zuordnung["fedb"][uid])
        return []

    for alt in ZIEL.glob("*.jpg"):
        alt.unlink()
    ohne = []
    for u in daten["uebungen"]:
        uid = u["id"]
        liste = quellen(zuordnung.get("wie", {}).get(uid, uid))
        for i, q in enumerate(liste, 1):
            verkleinern(q, ZIEL / f"{uid}-{i}.jpg")
        if liste:
            u["bilder"] = len(liste)
        else:
            u.pop("bilder", None)
            ohne.append(uid)
    speichern_json(daten)
    print(f"{len(daten['uebungen']) - len(ohne)} Übungen mit Bild, {len(ohne)} ohne:")
    print("  " + ", ".join(ohne))


if __name__ == "__main__":
    main()
