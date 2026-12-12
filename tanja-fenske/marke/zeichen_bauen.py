#!/usr/bin/env python3
"""Zeichnet das Tresologie-Zeichen (Triskele) als SVG in allen Farbvarianten.

    python3 marke/zeichen_bauen.py

Drei archimedische Spiralen, um je 120° gedreht, beginnen in einer gemeinsamen
Mitte und laufen nach innen aus; der Strich wird zur Spiralmitte hin schmaler.
Rein mathematisch erzeugt – keine fremde Vorlage, daher frei nutzbar.
PNG-Fassungen: SVG im Browser oder z. B. mit Inkscape exportieren.
"""
import math
from pathlib import Path

ORDNER = Path(__file__).resolve().parent


def arm(k, d=100, windungen=2.25, potenz=1.5, n=220, drehung=180):
    th = math.radians(90 + 120 * k + drehung)
    cx, cy = d * math.cos(th), d * math.sin(th)
    a0 = math.atan2(-cy, -cx)
    return [(cx + d * (1 - i / n) ** potenz * math.cos(a0 + 2 * math.pi * windungen * i / n),
             cy + d * (1 - i / n) ** potenz * math.sin(a0 + 2 * math.pi * windungen * i / n))
            for i in range(n + 1)]


def band(pts, w0, w1):
    n = len(pts) - 1
    links, rechts = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        w = (w0 + (w1 - w0) * (i / n) ** 0.8) / 2
        links.append((x + nx * w, y + ny * w))
        rechts.append((x - nx * w, y - ny * w))
    w = w1 / 2
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in links)
    d += f" A{w:.1f},{w:.1f} 0 0 1 {rechts[-1][0]:.1f},{rechts[-1][1]:.1f} L"
    d += " L".join(f"{x:.1f},{y:.1f}" for x, y in reversed(rechts)) + " Z"
    return d


def svg(farbe, grund=None, ring=None, w0=22, w1=9, rand=14, groesse=512):
    arme = [arm(k) for k in range(3)]
    r = max(math.hypot(x, y) for a in arme for x, y in a) + w0 / 2 + rand
    if grund:
        r += 28
    teile = [f'<circle cx="0" cy="0" r="{r:.1f}" fill="{grund}"/>' if grund else "",
             f'<circle cx="0" cy="0" r="{r - 9:.1f}" fill="none" stroke="{ring}" stroke-width="2.5" opacity=".7"/>' if ring else ""]
    pfade = "".join(f'<path d="{band(a, w0, w1)}"/>' for a in arme)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-r:.1f} {-r:.1f} {2 * r:.1f} {2 * r:.1f}" '
            f'width="{groesse}" height="{groesse}"><title>Tresologie</title>{"".join(teile)}'
            f'<g fill="{farbe}">{pfade}<circle cx="0" cy="0" r="{w0 / 2:.1f}"/></g></svg>\n')


if __name__ == "__main__":
    varianten = {
        "tresologie-zeichen-gruen": svg("#1E2B25"),
        "tresologie-zeichen-gold": svg("#D9A23A"),
        "tresologie-zeichen-weiss": svg("#FFFFFF"),
        "tresologie-zeichen-schwarz": svg("#000000"),
        "tresologie-plakette": svg("#D9A23A", grund="#1E2B25", ring="#D9A23A"),
    }
    for name, inhalt in varianten.items():
        (ORDNER / f"{name}.svg").write_text(inhalt, encoding="utf-8")
        print("geschrieben:", name + ".svg")
