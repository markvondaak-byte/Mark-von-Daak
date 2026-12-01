#!/usr/bin/env python3
"""Marks Bestellliste (Notizen-Format) einlesen und als Verkaufsliste auswerten.

    python3 rechnungen/import_bestellungen.py rechnungen/privat/import/<datei>.txt

Eingabe: eine Zeile je Eintrag (aus Marks Notizen übertragen):
    Monat;Name;Typ;Positionen;Summe;Status;Zahlart;Datum;Notiz
    Typ:    V Verkauf · E Eigenverbrauch · G Geschenk · S Sponsoring · T Tausch · X Storno · I Info
    Status: B bezahlt · O offen · T teilweise bezahlt · - unklar
    Positionen: "2 acti 41, 1 heart-duo 43.90" (Preis = Zeilenbetrag) oder "3 acti 17.50je"

Ausgabe: rechnungen/out/verkaufsliste-<datei>.xlsx mit den Blättern Verkäufe, Eigenverbrauch &
Geschenke, Nach Monat, Nach Produkt, Nach Kunde, Zu klären. Die Eingabe enthält Kundennamen und
gehört nach rechnungen/privat/ (gitignored) bzw. in die private Ablage.
"""

import datetime as dt
import re
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rechnung as r  # noqa: E402

D = Decimal
KAT = r.lade_katalog("fitline")

# Marks Bezeichnungen -> Katalogschlüssel (oder eigener Eintrag) ; unsicher = Rückfrage nötig
PRODUKTE = {
    "acti": ("activize-oxyplus", "FitLine Activize", None),
    "acti-lemon": ("activize-lemon-lime", None, None),
    "acti-peach": ("acti-peach-eistee", None, None),
    "acti-2go": ("activize2go", None, None),
    "ac-tea": ("ac-tea-punch", None, None),
    "optimal-set": ("optimal-set-powercocktail-plus-restorate", "FitLine Optimal-Set", None),
    "pc": ("powercocktail", None, None),
    "pc-junior": ("powercocktail-junior", None, None),
    "resto": ("restorate-citrus", "FitLine Restorate", None),
    "resto-exotic": ("restorate-exotic", None, None),
    "resto-dose": ("restorate-citrus-dose", None, None),
    "basics": ("basics", None, None),
    "munogen": ("munogen", None, None),
    "zellschutz": ("zellschutz", None, None),
    "heart-duo": ("microsolve-plus-heart-duo", None, None),
    "omega-3": ("microsolve-plus-omega-3", "FitLine microSolve+ Omega 3", None),
    "q10": ("microsolve-plus-q10", None, None),
    "ib5": ("ib", None, None),
    "d-drink": ("d-drink", None, None),
    "c-balance": ("c-balance", None, None),
    "generation-50": ("generation-50-plus", None, None),
    "gelenk-fit": ("gelenk-fit", None, None),
    "men-plus": ("men-plus", None, None),
    "women-plus": ("women-plus", None, None),
    "beauty": ("beauty", None, None),
    "basen-plus": ("basen-plus", None, None),
    "topshape": ("topshape", None, None),
    "aktivierungs-set": ("aktivierungs-set", None, None),
    "protein-max-riegel": ("protein-max-riegel", None, None),
    "proshape-kokos": ("proshape-all-in-1-cocos", None, None),
    "proshape-schoko": ("proshape-all-in-1-chocolate", None, None),
    "proshape-vanille": ("proshape-all-in-1-bourbon-vanille", None, None),
    "joghurt": ("feel-good-yoghurt", "FitLine Feel-Good Yoghurt", None),
    "joghurt-fest": ("feel-good-yoghurt", "FitLine Feel-Good Yoghurt", None),
    "joghurt-drink": ("feel-good-yoghurt-drink", None, None),
    "bereiter": ("yoghurtbereiter", "FitLine Yoghurtbereiter", None),
    "men-face": ("men-face-rich-hydrating", None, None),
    "4ever": ("4ever", None, None),
    "serum": ("activize-serum", None, None),
    "active-gel": ("active-gel", None, None),
    "young-peeling": ("young-care-peeling-maske", None, None),
    "einsteiger-anti-aging": ("einsteiger-set-anti-aging", None, None),
    "shaving-cream": ("men-2-in-1-shaving-cream-limited-edition", "FitLine Men 2-in-1 Shaving Cream", None),
    "dental": ("dental-plus", None, None),
    "aufkleber": ("fitline-3d-effekt-logo-standard-aufkleber-7x5cm", "FitLine Aufkleber", None),
    # Annahmen – bitte bestätigen
    "aminos": ("proshape-amino", "FitLine ProShape Amino",
               "„Aminos“ als ProShape Amino angenommen (37 € = 52,90 € − 30 %)"),
    "tee": ("herbaslim-tee", None, "„Tee“ als Herbaslim Tee angenommen (8,80 € = 11,00 € − 20 %)"),
    # Nicht im Shop / unbekannt – Steuersatz vorläufig
    "power-meal-riegel": ("power-meal-riegel", None, None),   # von Mark bestätigt: 7 %
    "action-pack": ("action-pack", None, None),   # von Mark bestätigt: 7 %
    "ba-ticket": ("ba-ticket", None, None),   # von Mark bestätigt: Veranstaltungsticket, 19 %
    "travel-bag": (None, "FitLine Travel Bag", "Nicht im aktuellen Shop – Zubehör, 19 % vorläufig"),
}
UST_VORLAEUFIG = {"power-meal-riegel": 7, "action-pack": 7, "ba-ticket": 19, "travel-bag": 19}

TYPEN = {"V": "Verkauf", "E": "Eigenverbrauch", "G": "Geschenk", "S": "Sponsoring",
         "T": "Tausch", "X": "Storno", "I": "Info"}
STATUS = {"B": "bezahlt", "O": "offen", "T": "teilweise bezahlt", "-": "unklar"}


def rund(x: Decimal) -> Decimal:
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def produkt(code: str) -> dict:
    if code not in PRODUKTE:
        sys.exit(f"Unbekannter Produktcode „{code}“ – in PRODUKTE ergänzen.")
    key, text, hinweis = PRODUKTE[code]
    e = r.finde_artikel(KAT, key) if key else None
    return {"code": code, "text": text or (e or {}).get("text", code),
            "artikelnr": str((e or {}).get("artikelnr", "") or ""),
            "liste": D(str((e or {}).get("preis") or 0)),
            "ust": D(str((e or {}).get("ust", UST_VORLAEUFIG.get(code, 7)))), "hinweis": hinweis}


def datum(s: str):
    s = s.strip()
    if not s:
        return None
    t, m, j = s.split(".")
    j = int(j) + (2000 if len(j) == 2 else 0)
    return dt.date(j, int(m), int(t))


def lese(pfad: Path) -> list[dict]:
    eintraege = []
    for nr, zeile in enumerate(pfad.read_text(encoding="utf-8").splitlines(), 1):
        if not zeile.strip() or zeile.startswith("#"):
            continue
        teile = zeile.split(";")
        teile += [""] * (9 - len(teile))
        monat, name, typ, pos, summe, status, zahlart, datum_s, notiz = [t.strip() for t in teile[:8]] + [";".join(teile[8:]).strip()]
        positionen = []
        for p in [p.strip() for p in pos.split(",") if p.strip()]:
            w = p.split()
            menge, code = D(w[0]), w[1]
            preis, je = None, False
            if len(w) > 2:
                je = w[2].endswith("je")
                preis = D(w[2].removesuffix("je"))
            positionen.append({**produkt(code), "menge": menge,
                               "betrag": (rund(preis * menge) if je else preis) if preis is not None else None})
        eintraege.append({"zeile": nr, "monat": monat, "name": name, "typ": typ, "positionen": positionen,
                          "summe": D(summe) if summe else None, "status": status or "-", "zahlart": zahlart,
                          "datum": datum(datum_s), "notiz": notiz, "fragen": [], "hinweise": []})
    return eintraege


def auswerten(e: dict) -> None:
    pos, fragen = e["positionen"], e["fragen"]
    bekannt = sum((p["betrag"] for p in pos if p["betrag"] is not None), D(0))
    offen = [p for p in pos if p["betrag"] is None]
    if offen and e["summe"] is not None:
        rest = e["summe"] - bekannt
        gewicht = sum((p["liste"] * p["menge"] for p in offen), D(0))
        verteilt = D(0)
        for i, p in enumerate(offen):
            if i == len(offen) - 1:
                p["betrag"] = rest - verteilt
            else:
                p["betrag"] = rund(rest * p["liste"] * p["menge"] / gewicht) if gewicht else rund(rest / len(offen))
                verteilt += p["betrag"]
            p["aufgeteilt"] = True
            if p["betrag"] == 0:
                fragen.append(f"{p['text']}: kein Betrag übrig – war es im Preis enthalten, oder wie viel hat es gekostet?")
        if len(offen) > 1:
            if len({p["ust"] for p in offen}) > 1:
                fragen.append("7 % und 19 % zusammen in einem Preis – bitte Einzelpreise nennen "
                              "(vorläufig nach Listenpreis aufgeteilt)")
            else:
                e["hinweise"].append("Einzelpreise nach Listenpreis aufgeteilt (Steuer unverändert)")
    elif offen and e["typ"] == "V":
        fragen.append("Preis fehlt")
    elif e["summe"] is not None and not offen and abs(bekannt - e["summe"]) >= D("0.02"):
        fragen.append(f"Summe {r.geld(e['summe'])} passt nicht zu den Einzelpreisen ({r.geld(bekannt)})")
    for p in pos:
        if p["hinweis"]:
            (e["hinweise"] if "angenommen" in p["hinweis"] else fragen).append(p["hinweis"])
    if re.search(r"(?<![\d,])0\s?%\s?USt", e["notiz"]):
        fragen.append("Notiz „0 % USt.“ – was bedeutet das? Vorläufig mit 7 % gerechnet")
    if e["typ"] == "V" and e["status"] == "O":
        fragen.append("Nicht als bezahlt markiert – noch offen?")
    if e["status"] == "-":
        fragen.append("Bezahlt?")
    if e["status"] == "T":
        fragen.append("Nur teilweise bezahlt")
    if "?" in e["notiz"] and "Einzahlung?" in e["notiz"]:
        fragen.append("Bareinnahme: Einzahlung aufs Konto erfolgt?")
    if "doppelt" in e["notiz"]:
        fragen.append("Möglicherweise doppelt eingetragen")
    for p in pos:
        b = p["betrag"]
        p["brutto"] = b
        if b is None:
            p["netto"] = p["ust_betrag"] = None
        else:
            p["netto"] = rund(b / (1 + p["ust"] / 100))
            p["ust_betrag"] = b - p["netto"]


def main():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    quelle = Path(sys.argv[1])
    eintraege = lese(quelle)
    for e in eintraege:
        auswerten(e)

    # Doppelte Einträge erkennen (gleicher Name, Summe und Datum)
    gesehen = defaultdict(list)
    for e in eintraege:
        if e["typ"] == "V" and e["datum"]:
            gesehen[(e["name"].split()[0], e["summe"], e["datum"])].append(e)
    for gruppe in gesehen.values():
        if len(gruppe) > 1:
            for e in gruppe:
                if not any("doppelt" in f for f in e["fragen"]):
                    e["fragen"].append("Möglicherweise doppelt eingetragen (gleicher Name, Betrag, Datum)")

    wb = Workbook()
    blau, weiss = PatternFill("solid", fgColor="0077C2"), Font(bold=True, color="FFFFFF")
    gelb = PatternFill("solid", fgColor="FFF4C2")
    euro, prozent, dformat = '#,##0.00 "€"', "0%", "DD.MM.YYYY"

    def blatt(ws, kopf, zeilen, euro_spalten=(), summen=(), breiten=None, markieren=None):
        ws.append(kopf)
        for z in zeilen:
            ws.append(z)
        n = ws.max_row
        if summen and zeilen:
            ws.append(["Summe"] + [f"=SUBTOTAL(9,{get_column_letter(i)}2:{get_column_letter(i)}{n})"
                                   if kopf[i - 1] in summen else None for i in range(2, len(kopf) + 1)])
            for c in ws[ws.max_row]:
                c.font = Font(bold=True)
        for i, k in enumerate(kopf, 1):
            sp = get_column_letter(i)
            ws[f"{sp}1"].fill, ws[f"{sp}1"].font = blau, weiss
            ws[f"{sp}1"].alignment = Alignment(wrap_text=True, vertical="center")
            for c in ws[sp][1:]:
                if k in euro_spalten:
                    c.number_format = euro
                elif k == "USt-Satz":
                    c.number_format = prozent
                elif "datum" in k.lower():
                    c.number_format = dformat
            ws.column_dimensions[sp].width = (breiten or {}).get(k, max(10, min(40, len(k) + 4)))
        if markieren is not None:
            for zi, z in enumerate(zeilen, 2):
                if z[markieren]:
                    for c in ws[zi]:
                        c.fill = gelb
        ws.freeze_panes = "A2"
        if zeilen:
            ws.auto_filter.ref = f"A1:{get_column_letter(len(kopf))}{n}"

    def pos_zeilen(typen):
        out = []
        for e in eintraege:
            if e["typ"] not in typen:
                continue
            for p in e["positionen"]:
                out.append([e["monat"], int(e["monat"][:4]), e["name"], TYPEN[e["typ"]], p["text"], p["artikelnr"],
                            float(p["menge"]),
                            float(p["brutto"]) if p["brutto"] is not None else None,
                            float(p["ust"]) / 100,
                            float(p["ust_betrag"]) if p["ust_betrag"] is not None else None,
                            float(p["netto"]) if p["netto"] is not None else None,
                            STATUS.get(e["status"], e["status"]), e["zahlart"], e["datum"],
                            e["notiz"], " · ".join(dict.fromkeys(e["fragen"])),
                            " · ".join(dict.fromkeys(e["hinweise"]))])
        return out

    kopf = ["Monat", "Jahr", "Kunde", "Art", "Produkt", "Art.-Nr.", "Menge", "Betrag brutto", "USt-Satz",
            "USt €", "Netto", "Status", "Zahlart", "Zahlungsdatum", "Notiz (Original)", "Zu klären", "Hinweis"]
    br = {"Kunde": 22, "Produkt": 34, "Notiz (Original)": 34, "Zu klären": 60, "Hinweis": 50, "Zahlungsdatum": 13}
    ws = wb.active
    ws.title = "Verkäufe"
    blatt(ws, kopf, pos_zeilen({"V"}), {"Betrag brutto", "USt €", "Netto"},
          {"Menge", "Betrag brutto", "USt €", "Netto"}, br, markieren=15)
    blatt(wb.create_sheet("Eigenverbrauch & Geschenke"), kopf, pos_zeilen({"E", "G", "S", "T"}),
          {"Betrag brutto", "USt €", "Netto"}, {"Menge", "Betrag brutto"}, br)
    blatt(wb.create_sheet("Storno & Info"), kopf, pos_zeilen({"X", "I"}), {"Betrag brutto", "USt €", "Netto"}, (), br)

    verkauf = [(e, p) for e in eintraege if e["typ"] == "V" for p in e["positionen"]]
    # Nach Monat
    monate = defaultdict(lambda: defaultdict(D))
    for e, p in verkauf:
        m = monate[e["monat"]]
        m["Einträge"] += 0
        if p["brutto"] is not None:
            m["brutto"] += p["brutto"]
            m["netto"] += p["netto"]
            m[f"ust{int(p['ust'])}"] += p["ust_betrag"]
            if e["status"] in ("O", "T", "-"):
                m["offen"] += p["brutto"]
    anzahl = defaultdict(int)
    for e in eintraege:
        if e["typ"] == "V":
            anzahl[e["monat"]] += 1
    blatt(wb.create_sheet("Nach Monat"),
          ["Monat", "Verkäufe", "Umsatz brutto", "Umsatz netto", "USt 7 %", "USt 19 %", "davon offen/unklar"],
          [[m, anzahl[m], float(v["brutto"]), float(v["netto"]), float(v["ust7"]), float(v["ust19"]), float(v["offen"])]
           for m, v in sorted(monate.items())],
          {"Umsatz brutto", "Umsatz netto", "USt 7 %", "USt 19 %", "davon offen/unklar"},
          {"Verkäufe", "Umsatz brutto", "Umsatz netto", "USt 7 %", "USt 19 %", "davon offen/unklar"})
    # Nach Produkt
    je = defaultdict(lambda: [D(0), D(0), D(0), set()])
    for e, p in verkauf:
        x = je[(p["text"], p["artikelnr"], p["ust"])]
        x[0] += p["menge"]
        x[1] += p["brutto"] or 0
        x[2] += p["netto"] or 0
        x[3].add(e["name"])
    blatt(wb.create_sheet("Nach Produkt"),
          ["Produkt", "Art.-Nr.", "USt-Satz", "Menge", "Umsatz brutto", "Umsatz netto", "Kunden", "Ø Preis je Stück"],
          [[t, nr, float(u) / 100, float(x[0]), float(x[1]), float(x[2]), len(x[3]),
            float(rund(x[1] / x[0])) if x[0] else None]
           for (t, nr, u), x in sorted(je.items(), key=lambda kv: -kv[1][1])],
          {"Umsatz brutto", "Umsatz netto", "Ø Preis je Stück"}, {"Menge", "Umsatz brutto", "Umsatz netto"},
          {"Produkt": 40})
    # Nach Kunde
    kunden = defaultdict(lambda: [0, D(0), D(0)])
    for e in eintraege:
        if e["typ"] != "V":
            continue
        k = kunden[e["name"]]
        k[0] += 1
        betrag = sum((p["brutto"] or 0 for p in e["positionen"]), D(0))
        k[1] += betrag
        if e["status"] in ("O", "T", "-"):
            k[2] += betrag
    blatt(wb.create_sheet("Nach Kunde"), ["Kunde", "Bestellungen", "Umsatz brutto", "davon offen/unklar"],
          [[n, k[0], float(k[1]), float(k[2])] for n, k in sorted(kunden.items(), key=lambda kv: -kv[1][1])],
          {"Umsatz brutto", "davon offen/unklar"}, {"Bestellungen", "Umsatz brutto", "davon offen/unklar"},
          {"Kunde": 28})
    # Zu klären
    klaeren = [[e["monat"], e["name"], TYPEN[e["typ"]],
                ", ".join(f"{r.zahl(p['menge'])}× {p['text'].removeprefix('FitLine ')}" for p in e["positionen"]),
                float(e["summe"]) if e["summe"] is not None else None, f, e["notiz"]]
               for e in eintraege for f in dict.fromkeys(e["fragen"])]
    blatt(wb.create_sheet("Zu klären"), ["Monat", "Kunde", "Art", "Positionen", "Summe", "Frage", "Notiz (Original)"],
          klaeren, {"Summe"}, (), {"Kunde": 24, "Positionen": 44, "Frage": 60, "Notiz (Original)": 34})

    r.OUT.mkdir(parents=True, exist_ok=True)
    ziel = r.OUT / f"verkaufsliste-{quelle.stem.split('_')[-1]}.xlsx"
    wb.save(ziel)

    # Kurzbericht
    v = [e for e in eintraege if e["typ"] == "V"]
    for jahr in sorted({e["monat"][:4] for e in v}):
        pj = [(e, p) for e, p in verkauf if e["monat"].startswith(jahr) and p["brutto"] is not None]
        b = sum((p["brutto"] for _, p in pj), D(0))
        n = sum((p["netto"] for _, p in pj), D(0))
        u7 = sum((p["ust_betrag"] for _, p in pj if p["ust"] == 7), D(0))
        u19 = sum((p["ust_betrag"] for _, p in pj if p["ust"] == 19), D(0))
        print(f"{jahr}: {sum(1 for e in v if e['monat'].startswith(jahr))} Verkäufe · brutto {r.geld(b)} · "
              f"netto {r.geld(n)} · USt 7 % {r.geld(u7)} · USt 19 % {r.geld(u19)}")
    print(f"Eigenverbrauch/Geschenke/Sponsoring/Tausch: {sum(1 for e in eintraege if e['typ'] in 'EGST')} Einträge")
    print(f"Zu klären: {len(klaeren)} Punkte in {len({(k[0], k[1], k[3]) for k in klaeren})} Einträgen")
    print(f"✓ {r.rel(ziel)}")


if __name__ == "__main__":
    main()
