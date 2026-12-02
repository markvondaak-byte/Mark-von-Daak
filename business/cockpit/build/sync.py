#!/usr/bin/env python3
"""Übernimmt die gemeinsamen Bausteine aus der Coaching-App ins FitLine-Cockpit.

    python3 business/cockpit/build/sync.py

Das FitLine-Cockpit wird bewusst getrennt von markvondaak-coaching.de
ausgeliefert und bringt deshalb eigene Kopien mit: Design (app.css),
Grundfunktionen (gemeinsam.js), Cockpit-Ergänzungen (cockpit.css) und die
Schriften. Nach Änderungen an diesen Dateien in coaching/ dieses Skript laufen
lassen und VERSION in business/cockpit/sw.js erhöhen.
"""
import shutil
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[3]
ZIEL = WURZEL / "business" / "cockpit"
DATEIEN = {
    "coaching/app.css": "app.css",
    "coaching/gemeinsam.js": "gemeinsam.js",
    "coaching/coach/cockpit.css": "cockpit.css",
}
SCHRIFTEN = ["inter-400", "inter-500", "inter-600", "inter-700", "interdisplay-700", "interdisplay-800"]

for quelle, ziel in DATEIEN.items():
    shutil.copy2(WURZEL / quelle, ZIEL / ziel)
    print(f"✓ {quelle} → business/cockpit/{ziel}")
for s in SCHRIFTEN:
    shutil.copy2(WURZEL / "coaching" / "fonts" / f"{s}.woff2", ZIEL / "fonts" / f"{s}.woff2")
print(f"✓ {len(SCHRIFTEN)} Schriften")
print("Jetzt VERSION in business/cockpit/sw.js erhöhen.")
