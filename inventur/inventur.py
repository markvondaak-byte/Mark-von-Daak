#!/usr/bin/env python3
"""Inventurliste (Excel) zum Ausfüllen erzeugen.

    python3 inventur/inventur.py                      # V8 Fitness, Stichtag 31.12.2026
    python3 inventur/inventur.py --jahr 2027 --firma "…"

Ergebnis: inventur/out/inventur-<jahr>-<firma>.xlsx (gitignored – ausgefüllte
Listen enthalten Firmendaten).
"""
import argparse
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

DUNKEL = "1F2937"
AKZENT = "DC2626"
HELL = "F3F4F6"
EINGABE = "FFFBEB"

WAREN_KATEGORIEN = [
    "Getränke",
    "Proteinriegel & Snacks",
    "Nahrungsergänzung (Pulver, Kapseln)",
    "Merchandise & Bekleidung",
    "Zubehör zum Verkauf (Shaker, Handschuhe, Bänder)",
    "Reinigungs- & Desinfektionsmittel",
    "Hygiene & Sanitärbedarf",
    "Büro- & Verbrauchsmaterial",
]

ANLAGE_KATEGORIEN = [
    "Cardiogeräte",
    "Kraftgeräte (Maschinen, Kabelzüge)",
    "Freihantelbereich (Hanteln, Scheiben, Bänke, Racks)",
    "Funktionaltraining & Kursequipment",
    "Theke, Empfang & Möbel",
    "Umkleiden, Sanitär & Wellness",
    "IT, Kassensystem & Zugangskontrolle",
    "Audio, Video & Beleuchtung",
    "Haustechnik, Reinigungsgeräte & Sonstiges",
]

ZUSTAENDE = ["neuwertig", "gut", "gebraucht", "reparaturbedürftig", "defekt", "ausgesondert"]

duenn = Side(style="thin", color="D1D5DB")
RAHMEN = Border(left=duenn, right=duenn, top=duenn, bottom=duenn)
EURO = '#,##0.00 "€"'
DATUM = "DD.MM.YYYY"


def kopfzeile(ws, zeile, texte, breiten):
    for i, (t, b) in enumerate(zip(texte, breiten), start=1):
        c = ws.cell(row=zeile, column=i, value=t)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=DUNKEL)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = RAHMEN
        ws.column_dimensions[get_column_letter(i)].width = b
    ws.row_dimensions[zeile].height = 32


def titel(ws, text, unter, spalten):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=16, color=DUNKEL)
    ws["A2"] = unter
    ws["A2"].font = Font(italic=True, color="6B7280")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=spalten)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=spalten)


def abschnitt(ws, zeile, text, spalten):
    c = ws.cell(row=zeile, column=1, value=text)
    c.font = Font(bold=True, color=AKZENT)
    c.fill = PatternFill("solid", fgColor=HELL)
    for s in range(1, spalten + 1):
        ws.cell(row=zeile, column=s).fill = PatternFill("solid", fgColor=HELL)
        ws.cell(row=zeile, column=s).border = RAHMEN


def drucklayout(ws, kopf_bis):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{kopf_bis}:{kopf_bis}"
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.oddFooter.center.text = "Seite &P von &N"
    ws.oddFooter.right.text = "Gezählt: ________   Geprüft: ________"


def warenblatt(wb, firma, stichtag, zeilen_je_kat):
    ws = wb.create_sheet("Warenbestand")
    kopf = ["Nr.", "Kategorie", "Artikel-Nr.", "Bezeichnung", "Einheit", "Lagerort",
            "Soll-Bestand", "Ist-Bestand\n(gezählt)", "Differenz", "Einstandspreis\nnetto je Einheit",
            "Wert netto", "MHD\n(frühestes)", "Gezählt von", "Bemerkung"]
    breiten = [6, 26, 13, 34, 9, 14, 11, 11, 10, 15, 14, 12, 13, 28]
    titel(ws, f"Inventur Warenbestand – {firma}",
          f"Stichtag {stichtag} · Umlaufvermögen (Verkaufsware und Verbrauchsmaterial) · "
          "gelbe Felder ausfüllen", len(kopf))
    kopfzeile(ws, 4, kopf, breiten)

    dv_kat = DataValidation(type="list", formula1="=Listen!$A$2:$A$%d" % (len(WAREN_KATEGORIEN) + 1),
                            allow_blank=True)
    ws.add_data_validation(dv_kat)
    dv_zahl = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0",
                             allow_blank=True, error="Bitte eine Zahl ≥ 0 eingeben.")
    ws.add_data_validation(dv_zahl)

    z, nr = 5, 1
    for kat in WAREN_KATEGORIEN:
        abschnitt(ws, z, kat, len(kopf))
        z += 1
        for _ in range(zeilen_je_kat):
            ws.cell(row=z, column=1, value=nr)
            ws.cell(row=z, column=2, value=kat)
            ws.cell(row=z, column=9, value=f'=IF(H{z}="","",H{z}-G{z})')
            ws.cell(row=z, column=11, value=f'=IF(OR(H{z}="",J{z}=""),"",H{z}*J{z})')
            for s in range(1, len(kopf) + 1):
                c = ws.cell(row=z, column=s)
                c.border = RAHMEN
                if s in (3, 4, 5, 6, 7, 8, 10, 12, 13, 14):
                    c.fill = PatternFill("solid", fgColor=EINGABE)
            for s in (10, 11):
                ws.cell(row=z, column=s).number_format = EURO
            ws.cell(row=z, column=12).number_format = DATUM
            dv_kat.add(f"B{z}")
            dv_zahl.add(f"G{z}:H{z}")
            dv_zahl.add(f"J{z}")
            nr += 1
            z += 1
    letzte = z - 1
    ws.cell(row=z, column=10, value="Summe netto").font = Font(bold=True)
    s = ws.cell(row=z, column=11, value=f"=SUM(K6:K{letzte})")
    s.font = Font(bold=True)
    s.number_format = EURO
    s.border = Border(top=Side(style="double"))

    ws.conditional_formatting.add(
        f"I6:I{letzte}", CellIsRule(operator="lessThan", formula=["0"],
                                    font=Font(color=AKZENT, bold=True)))
    ws.freeze_panes = "E5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(kopf))}{letzte}"
    drucklayout(ws, 4)
    return letzte


def anlageblatt(wb, firma, stichtag, zeilen_je_kat):
    ws = wb.create_sheet("Inventar & Geräte")
    kopf = ["Inventar-\nNr.", "Kategorie", "Bezeichnung", "Hersteller / Modell", "Serien-Nr.",
            "Standort / Raum", "Anzahl", "Anschaffungs-\ndatum", "Anschaffungs-\nkosten netto",
            "Buchwert zum\nStichtag", "Zustand", "Nächste Wartung /\nPrüfung", "Vorhanden\n(ja/nein)",
            "Bemerkung"]
    breiten = [10, 30, 30, 22, 15, 15, 8, 13, 15, 15, 16, 15, 11, 28]
    titel(ws, f"Inventur Inventar & Geräte – {firma}",
          f"Stichtag {stichtag} · Anlagevermögen und Ausstattung · Buchwerte aus dem "
          "Anlagenverzeichnis des Steuerbüros übernehmen", len(kopf))
    kopfzeile(ws, 4, kopf, breiten)

    dv_kat = DataValidation(type="list", formula1="=Listen!$B$2:$B$%d" % (len(ANLAGE_KATEGORIEN) + 1),
                            allow_blank=True)
    dv_zust = DataValidation(type="list", formula1="=Listen!$C$2:$C$%d" % (len(ZUSTAENDE) + 1),
                             allow_blank=True)
    dv_jn = DataValidation(type="list", formula1='"ja,nein"', allow_blank=True)
    for dv in (dv_kat, dv_zust, dv_jn):
        ws.add_data_validation(dv)

    kuerzel = {k: re.sub(r"[^A-Z]", "", k.split()[0].upper())[:3] for k in ANLAGE_KATEGORIEN}
    z = 5
    for kat in ANLAGE_KATEGORIEN:
        abschnitt(ws, z, kat, len(kopf))
        z += 1
        for i in range(1, zeilen_je_kat + 1):
            ws.cell(row=z, column=1, value=f"{kuerzel[kat]}-{i:03d}")
            ws.cell(row=z, column=2, value=kat)
            for s in range(1, len(kopf) + 1):
                c = ws.cell(row=z, column=s)
                c.border = RAHMEN
                if s >= 3:
                    c.fill = PatternFill("solid", fgColor=EINGABE)
            ws.cell(row=z, column=8).number_format = DATUM
            ws.cell(row=z, column=12).number_format = DATUM
            ws.cell(row=z, column=9).number_format = EURO
            ws.cell(row=z, column=10).number_format = EURO
            dv_kat.add(f"B{z}")
            dv_zust.add(f"K{z}")
            dv_jn.add(f"M{z}")
            z += 1
    letzte = z - 1
    ws.cell(row=z, column=8, value="Summen").font = Font(bold=True)
    for s in (9, 10):
        L = get_column_letter(s)
        c = ws.cell(row=z, column=s, value=f"=SUM({L}6:{L}{letzte})")
        c.font = Font(bold=True)
        c.number_format = EURO
        c.border = Border(top=Side(style="double"))
    ws.cell(row=z, column=6, value="Stück gesamt").font = Font(bold=True)
    ws.cell(row=z, column=7, value=f"=SUM(G6:G{letzte})").font = Font(bold=True)

    ws.conditional_formatting.add(
        f"K6:K{letzte}", CellIsRule(operator="equal", formula=['"defekt"'],
                                    fill=PatternFill("solid", fgColor="FEE2E2")))
    ws.conditional_formatting.add(
        f"M6:M{letzte}", CellIsRule(operator="equal", formula=['"nein"'],
                                    fill=PatternFill("solid", fgColor="FEE2E2")))
    ws.freeze_panes = "D5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(kopf))}{letzte}"
    drucklayout(ws, 4)
    return letzte


def deckblatt(ws, firma, stichtag, jahr, w_letzte, a_letzte):
    ws.title = "Deckblatt"
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 22
    ws["A1"] = f"Inventurliste {jahr}"
    ws["A1"].font = Font(bold=True, size=22, color=DUNKEL)
    ws["A2"] = firma
    ws["A2"].font = Font(bold=True, size=14, color=AKZENT)

    felder = [
        ("Anschrift", ""),
        ("Steuernummer / Registergericht + HRB", ""),
        ("Inventurstichtag", stichtag),
        ("Geschäftsjahr", f"01.01.{jahr} – {stichtag}"),
        ("Inventurart", "Stichtagsinventur (körperliche Bestandsaufnahme, § 240 HGB)"),
        ("Tag(e) der Zählung", ""),
        ("Verantwortlich (Geschäftsführung)", ""),
        ("Zählteam (Zähler / Schreiber)", ""),
    ]
    z = 4
    for k, v in felder:
        ws.cell(row=z, column=1, value=k).font = Font(bold=True)
        c = ws.cell(row=z, column=2, value=v)
        ws.merge_cells(start_row=z, start_column=2, end_row=z, end_column=4)
        if not v:
            for s in range(2, 5):
                ws.cell(row=z, column=s).fill = PatternFill("solid", fgColor=EINGABE)
        for s in range(1, 5):
            ws.cell(row=z, column=s).border = RAHMEN
        z += 1

    z += 1
    ws.cell(row=z, column=1, value="Zusammenfassung (netto)").font = Font(bold=True, size=13, color=DUNKEL)
    z += 1
    kopfzeile(ws, z, ["Bereich", "Positionen erfasst", "Wert netto", "Anmerkung"], [52, 18, 18, 18])
    z += 1
    zeilen = []
    for kat in WAREN_KATEGORIEN:
        ws.cell(row=z, column=1, value=f"Waren: {kat}")
        ws.cell(row=z, column=2, value=
            f'=COUNTIFS(Warenbestand!$B$6:$B${w_letzte},"{kat}",Warenbestand!$D$6:$D${w_letzte},"<>")')
        ws.cell(row=z, column=3,
                value=f'=SUMIF(Warenbestand!$B$6:$B${w_letzte},"{kat}",Warenbestand!$K$6:$K${w_letzte})')
        zeilen.append(z)
        z += 1
    w_sum = z
    ws.cell(row=z, column=1, value="Summe Warenbestand").font = Font(bold=True)
    ws.cell(row=z, column=3, value=f"=SUM(C{zeilen[0]}:C{zeilen[-1]})").font = Font(bold=True)
    z += 1
    a_zeilen = []
    for kat in ANLAGE_KATEGORIEN:
        ws.cell(row=z, column=1, value=f"Inventar: {kat}")
        ws.cell(row=z, column=2, value=(
            f"=SUMIFS('Inventar & Geräte'!$G$6:$G${a_letzte},'Inventar & Geräte'!$B$6:$B${a_letzte},\"{kat}\")"))
        ws.cell(row=z, column=3, value=(
            f"=SUMIF('Inventar & Geräte'!$B$6:$B${a_letzte},\"{kat}\",'Inventar & Geräte'!$J$6:$J${a_letzte})"))
        ws.cell(row=z, column=4, value="Stück · Buchwert")
        a_zeilen.append(z)
        z += 1
    a_sum = z
    ws.cell(row=z, column=1, value="Summe Inventar (Buchwerte)").font = Font(bold=True)
    ws.cell(row=z, column=3, value=f"=SUM(C{a_zeilen[0]}:C{a_zeilen[-1]})").font = Font(bold=True)
    z += 1
    ws.cell(row=z, column=1, value="Gesamtwert laut Inventur").font = Font(bold=True, color=AKZENT)
    g = ws.cell(row=z, column=3, value=f"=C{w_sum}+C{a_sum}")
    g.font = Font(bold=True, color=AKZENT)
    g.border = Border(top=Side(style="double"))
    for r in range(zeilen[0], z + 1):
        ws.cell(row=r, column=3).number_format = EURO
        for s in range(1, 5):
            ws.cell(row=r, column=s).border = RAHMEN

    z += 2
    ws.cell(row=z, column=1, value="Bestätigung").font = Font(bold=True, size=13, color=DUNKEL)
    z += 1
    ws.cell(row=z, column=1, value=(
        "Die Bestände wurden am Stichtag vollständig körperlich aufgenommen. "
        "Die Angaben sind nach bestem Wissen richtig und vollständig."))
    ws.cell(row=z, column=1).alignment = Alignment(wrap_text=True)
    ws.merge_cells(start_row=z, start_column=1, end_row=z, end_column=4)
    ws.row_dimensions[z].height = 32
    z += 3
    for s, t in ((1, "Ort, Datum"), (2, "Zähler/in"), (3, "Schreiber/in"), (4, "Geschäftsführung")):
        c = ws.cell(row=z, column=s, value=t)
        c.border = Border(top=Side(style="thin"))
        c.font = Font(size=9, color="6B7280")
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def hinweise(wb, stichtag):
    ws = wb.create_sheet("Hinweise")
    ws.column_dimensions["A"].width = 110
    texte = [
        ("So läuft die Inventur", True),
        (f"1. Am Stichtag ({stichtag}) bzw. zeitnah davor/danach zählen; Zu- und Abgänge zwischen "
         "Zähltag und Stichtag festhalten und herausrechnen.", False),
        ("2. Immer zu zweit zählen: eine Person zählt, eine schreibt. Beide zeichnen auf dem Ausdruck ab.", False),
        ("3. Raum für Raum vorgehen (Lager, Theke, Kühlschrank, Trainingsfläche, Kursraum, Umkleiden, Büro).", False),
        ("4. Waren: nur tatsächlich gezählte Mengen in „Ist-Bestand“ eintragen. Bewertet wird zum "
         "Einstandspreis netto (Einkaufspreis ohne USt.) – höchstens zum niedrigeren Tageswert.", False),
        ("5. Abgelaufene oder beschädigte Ware gesondert vermerken (Bemerkung) – sie wird ggf. mit 0 € bewertet.", False),
        ("6. Inventar/Geräte: mit dem Anlagenverzeichnis des Steuerbüros abgleichen. Fehlende Geräte "
         "(„Vorhanden: nein“) und Defekte melden, damit Abgänge gebucht werden.", False),
        ("7. Geringwertige Wirtschaftsgüter (bis 800 € netto) und Sammelposten trotzdem mit erfassen, "
         "wenn sie im Studio genutzt werden.", False),
        ("8. Leere Zeilen einfach frei lassen, weitere Zeilen über „Zeile einfügen“ ergänzen "
         "(Formeln und Summen passen sich an).", False),
        ("", False),
        ("Aufbewahrung", True),
        ("Inventare sind zehn Jahre aufzubewahren (§ 257 HGB, § 147 AO) – Original-Zähllisten mit "
         "Unterschriften und diese Datei gemeinsam ablegen und an das Steuerbüro geben.", False),
        ("", False),
        ("Hinweis: Diese Vorlage ersetzt keine steuerliche Beratung. Bewertungsfragen bitte mit dem "
         "Steuerbüro klären.", False),
    ]
    for i, (t, fett) in enumerate(texte, start=1):
        c = ws.cell(row=i, column=1, value=t)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if fett:
            c.font = Font(bold=True, size=13, color=DUNKEL)


def listen(wb):
    ws = wb.create_sheet("Listen")
    for spalte, (kopf, werte) in enumerate(
            (("Warenkategorien", WAREN_KATEGORIEN), ("Inventarkategorien", ANLAGE_KATEGORIEN),
             ("Zustand", ZUSTAENDE)), start=1):
        ws.cell(row=1, column=spalte, value=kopf).font = Font(bold=True)
        for i, w in enumerate(werte, start=2):
            ws.cell(row=i, column=spalte, value=w)
        ws.column_dimensions[get_column_letter(spalte)].width = 48
    ws.sheet_state = "hidden"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--firma", default="V8 Fitness Heinenkamp GmbH")
    ap.add_argument("--jahr", type=int, default=2026)
    ap.add_argument("--stichtag", help="TT.MM.JJJJ (Standard: 31.12.<jahr>)")
    ap.add_argument("--zeilen-waren", type=int, default=15)
    ap.add_argument("--zeilen-inventar", type=int, default=20)
    a = ap.parse_args()
    stichtag = a.stichtag or f"31.12.{a.jahr}"

    wb = Workbook()
    deck = wb.active
    listen(wb)
    w = warenblatt(wb, a.firma, stichtag, a.zeilen_waren)
    an = anlageblatt(wb, a.firma, stichtag, a.zeilen_inventar)
    deckblatt(deck, a.firma, stichtag, a.jahr, w, an)
    hinweise(wb, stichtag)
    wb.move_sheet("Listen", offset=10)

    slug = re.sub(r"[^a-z0-9]+", "-", a.firma.lower()).strip("-")
    out = Path(__file__).parent / "out" / f"inventur-{a.jahr}-{slug}.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print(out)


if __name__ == "__main__":
    main()
