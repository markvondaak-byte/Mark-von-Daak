#!/usr/bin/env python3
"""Erzeugt die HTML-Vorlagen für die Instagram-Karussells.

    python3 marke/instagram/_vorlage/karussells.py

Stil und Bausteine stammen aus karussell-kniebeugen.html (CSS und Icons
werden von dort übernommen), damit alle Karussells gleich aussehen.
Gerendert wird anschließend mit Playwright (siehe ANLEITUNG.md).
"""
import html
import re
from pathlib import Path

HIER = Path(__file__).resolve().parent
BASIS = (HIER / "karussell-kniebeugen.html").read_text(encoding="utf-8")
CSS = re.search(r"<style>(.*?)</style>", BASIS, re.S).group(1)
DEFS = re.search(r"<defs>(.*?)</defs>", BASIS, re.S).group(1)

EXTRA_CSS = """
  .box.info { background: rgba(56,182,255,.08); border-color: rgba(56,182,255,.45); }
  .box.info .t { color: var(--blue); }
  .uebung h2 { font-size: 104px; margin-top: 40px; }
  .uebung .box ul { font-size: 40px; line-height: 1.45; }
  .uebung .box p { font-size: 38px; }
  .uebung .box { padding: 40px 42px; }
  .chip { display: inline-flex; align-items: center; gap: 12px; margin-top: 30px; padding: 14px 24px; border-radius: 999px; background: rgba(56,182,255,.14); color: var(--blue); font-weight: 600; font-size: 30px; }
  .chip svg { width: 34px; height: 34px; }
  .tabelle { margin-top: 44px; display: grid; gap: 16px; }
  .zeile { display: flex; align-items: center; justify-content: space-between; gap: 20px; background: var(--card); border: 2px solid var(--line); border-radius: 24px; padding: 24px 30px; font-size: 34px; }
  .zeile small { display: block; color: var(--soft); font-size: 26px; margin-top: 4px; }
  .zeile b { font-family: "Inter Display", sans-serif; font-weight: 800; color: var(--blue); font-size: 40px; white-space: nowrap; }
  .zeile.summe { background: var(--blue); border-color: var(--blue); color: var(--dark); font-weight: 600; }
  .zeile.summe b { color: var(--dark); }
  .mythos h2 { font-size: 76px; margin-top: 36px; line-height: 1.02; }
  .mythos .box { padding: 30px 36px; }
  .mythos .box p { font-size: 34px; }
  .mythos .box ul { font-size: 34px; line-height: 1.38; }
  .mythos .quelle { margin-top: 22px; font-size: 24px; color: var(--soft); }
  .s > .hg { position: absolute; inset: 0; background-size: cover; background-repeat: no-repeat; }
  .s > .hg::after { content: ""; position: absolute; inset: 0; background: var(--verlauf); }
  .s.mitbild > *:not(.hg):not(.fuss):not(.gross-zahl):not(.foto) { position: relative; z-index: 1; }
  .s.mitbild > .fuss { z-index: 1; }
  .foto { position: absolute; left: 80px; right: 80px; bottom: 150px; border-radius: 28px; overflow: hidden; border: 2px solid var(--line); }
  .foto img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .hinweis { margin-top: 26px; font-size: 26px; color: var(--soft); line-height: 1.4; }
"""

EXTRA_DEFS = """
    <symbol id="uhr" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
    <symbol id="info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="12" cy="12" r="10" stroke-width="2"/><path d="M12 11v6M12 7.5h.01"/></symbol>
"""

FUSS_MARKE = ('<div class="marke"><img src="pin.png" alt=""><div><b>MARK VON DAAK</b>'
              '<span>PERSONAL TRAINING</span></div></div>')


def e(text):
    return html.escape(text, quote=False)


def fuss(nr, gesamt):
    punkte = "".join('<i class="an"></i>' if i == nr else "<i></i>" for i in range(1, gesamt + 1))
    return f'<div class="fuss">{FUSS_MARKE}<div class="punkte">{punkte}</div></div>'


def liste(punkte):
    return "<ul>" + "".join(f"<li>{e(p)}</li>" for p in punkte) + "</ul>"


def folie(nr, gesamt, f):
    art = f["art"]
    if art == "cover":
        inhalt = (f'<div class="gross-zahl">{e(f.get("zahl", ""))}</div>'
                  f'<p class="eyebrow">{e(f["eyebrow"])}</p>'
                  f'<h1>{f["titel"]}</h1><p>{e(f["text"])}</p>'
                  '<span class="wisch">Wischen <svg><use href="#pfeil"/></svg></span>')
        klasse = "cover"
    elif art == "fehler":
        inhalt = (f'<div class="kopf"><span class="nr">{f["nr"]}</span><p class="eyebrow">{e(f["eyebrow"])}</p></div>'
                  f'<h2>{e(f["titel"])}</h2>'
                  f'<div class="box falsch"><p class="t"><svg><use href="#x"/></svg>So nicht</p><p>{e(f["falsch"])}</p></div>'
                  f'<div class="box richtig"><p class="t"><svg><use href="#ok"/></svg>So geht\'s</p>{liste(f["richtig"])}</div>')
        klasse = "fehler"
    elif art == "mythos":
        inhalt = (f'<div class="kopf"><span class="nr">{f["nr"]}</span><p class="eyebrow">{e(f["eyebrow"])}</p></div>'
                  f'<h2>„{e(f["titel"])}“</h2>'
                  f'<div class="box falsch"><p class="t"><svg><use href="#x"/></svg>Stimmt so nicht</p><p>{e(f["falsch"])}</p></div>'
                  f'<div class="box richtig"><p class="t"><svg><use href="#ok"/></svg>Das stimmt</p>{liste(f["richtig"])}</div>')
        if f.get("quelle"):
            inhalt += f'<p class="quelle">Studienlage: {e(f["quelle"])}</p>'
        klasse = "fehler mythos"
    elif art == "tipp":
        chip = f'<span class="chip"><svg><use href="#uhr"/></svg>{e(f["chip"])}</span>' if f.get("chip") else ""
        inhalt = (f'<div class="kopf"><span class="nr">{f["nr"]}</span><p class="eyebrow">{e(f["eyebrow"])}</p></div>'
                  f'<h2>{e(f["titel"])}</h2>{chip}'
                  f'<div class="box richtig"><p class="t"><svg><use href="#ok"/></svg>{e(f.get("boxtitel", "So geht\'s"))}</p>{liste(f["punkte"])}</div>')
        if f.get("info"):
            inhalt += f'<div class="box info"><p class="t"><svg><use href="#info"/></svg>{e(f.get("infotitel", "Gut zu wissen"))}</p><p>{e(f["info"])}</p></div>'
        klasse = "uebung"
    elif art == "tabelle":
        zeilen = "".join(f'<div class="zeile"><span>{e(z[0])}<small>{e(z[1])}</small></span><b>{e(z[2])}</b></div>' for z in f["zeilen"])
        zeilen += f'<div class="zeile summe"><span>{e(f["summe"][0])}</span><b>{e(f["summe"][1])}</b></div>'
        inhalt = (f'<p class="eyebrow">{e(f["eyebrow"])}</p><h2 style="font-size:96px;margin-top:36px">{e(f["titel"])}</h2>'
                  f'<div class="tabelle">{zeilen}</div><p class="hinweis">{e(f["hinweis"])}</p>')
        klasse = "check"
    elif art == "check":
        punkte = "".join(f"<li>{e(p)}</li>" for p in f["punkte"])
        inhalt = f'<p class="eyebrow">{e(f["eyebrow"])}</p><h2>{e(f["titel"])}</h2><ol>{punkte}</ol>'
        if f.get("hinweis"):
            inhalt += f'<p class="hinweis">{e(f["hinweis"])}</p>'
        klasse = "check"
    elif art == "cta":
        inhalt = (f'<p class="eyebrow">{e(f["eyebrow"])}</p><h2>{f["titel"]}</h2><p>{e(f["text"])}</p>'
                  '<div class="buttons">'
                  f'<div class="b haupt"><svg><use href="#cal"/></svg>{e(f["knopf"])}</div>'
                  '<div class="b"><svg><use href="#merken"/></svg>Speichern für später</div></div>')
        klasse = "cta"
    else:
        raise ValueError(art)
    if f.get("hintergrund"):
        h = f["hintergrund"]
        inhalt = (f'<div class="hg" style="background-image:url({h["datei"]});background-position:{h.get("position", "center")};'
                  f'--verlauf:{h["verlauf"]}"></div>' + inhalt)
        klasse += " mitbild"
    if f.get("foto"):
        b = f["foto"]
        inhalt += (f'<div class="foto" style="height:{b["hoehe"]}px"><img src="{b["datei"]}" alt="" '
                   f'style="object-position:{b.get("position", "center")}"></div>')
    if f.get("css"):
        inhalt = f'<style>{f["css"].replace("#k", f"#k{nr}")}</style>' + inhalt
    return f'<div class="s {klasse}" id="k{nr}">{inhalt}{fuss(nr, gesamt)}</div>'


def seite(folien):
    teile = [folie(i + 1, len(folien), f) for i, f in enumerate(folien)]
    return ("<!DOCTYPE html><html lang=\"de\"><head><meta charset=\"UTF-8\"><style>"
            + CSS + EXTRA_CSS + "</style></head><body>"
            + '<svg width="0" height="0" style="position:absolute"><defs>' + DEFS + EXTRA_DEFS + "</defs></svg>"
            + "\n".join(teile) + "</body></html>")


KARUSSELLS = {
    "liegestuetz": [
        {"art": "cover", "zahl": "3", "eyebrow": "Technik-Check",
         "titel": '3 Fehler bei <span>Liegestütz</span>', "text": "…und wie du sie ab heute korrigierst."},
        {"art": "fehler", "nr": 1, "eyebrow": "Fehler Nummer eins", "titel": "Die Hüfte hängt durch.",
         "falsch": "Der Körper sackt in der Mitte ab. Das belastet den unteren Rücken und die Brust arbeitet kaum.",
         "richtig": ["Körper bildet eine Linie vom Kopf bis zu den Fersen", "Bauch und Po fest anspannen",
                     "Zu schwer? Erst erhöht an Bank oder Wand üben"]},
        {"art": "fehler", "nr": 2, "eyebrow": "Fehler Nummer zwei", "titel": "Die Ellbogen stehen weit ab.",
         "falsch": "Die Arme zeigen wie ein „T“ zur Seite. Das bringt unnötig viel Druck auf die Schultern.",
         "richtig": ["Ellbogen etwa 45 Grad zum Körper", "Hände etwa schulterbreit, unter den Schultern",
                     "Finger zeigen nach vorn"]},
        {"art": "fehler", "nr": 3, "eyebrow": "Fehler Nummer drei", "titel": "Nur die halbe Bewegung.",
         "falsch": "Ein paar Zentimeter runter und wieder hoch. So trainierst du nur einen Teil der Muskulatur.",
         "richtig": ["Brust bis knapp über den Boden", "Oben die Arme ganz strecken",
                     "Lieber weniger Wiederholungen, dafür vollständig"]},
        {"art": "check", "eyebrow": "Zum Speichern", "titel": "Dein Liegestütz in 5 Punkten",
         "punkte": ["Hände unter den Schultern", "Körper eine gerade Linie", "Ellbogen etwa 45 Grad",
                    "Brust bis knapp über den Boden", "Beim Hochdrücken ausatmen"]},
        {"art": "cta", "eyebrow": "Wolfsburg und Umgebung", "titel": 'Mehr Kraft mit <span>Plan?</span>',
         "text": "Im Kennenlern-Training prüfe ich deine Technik bei dir vor Ort und zeige dir, wie du Schritt für Schritt stärker wirst.",
         "knopf": "Kennenlern-Training · Link in Bio"},
    ],
    "eiweiss": [
        {"art": "cover", "zahl": "g", "eyebrow": "Ernährung",
         "titel": 'Eiweiß im <span>Alltag</span>', "text": "So schaffst du dein Eiweiß – ohne Shakes und Rechnerei."},
        {"art": "tipp", "nr": 1, "eyebrow": "Warum Eiweiß?", "titel": "Satt, stark, leichter abnehmen.",
         "boxtitel": "Eiweiß hilft dir", "punkte": ["Macht lange satt", "Unterstützt den Muskelaufbau beim Training",
                                                      "Schützt die Muskeln, wenn du abnimmst"],
         "infotitel": "Richtwert", "info": "Wer Krafttraining macht, liegt oft gut bei etwa 1,6 bis 2 g Eiweiß pro kg Körpergewicht am Tag."},
        {"art": "tipp", "nr": 2, "eyebrow": "Tipp Nummer eins", "titel": "Zu jeder Mahlzeit eine Eiweißquelle.",
         "punkte": ["Faustregel: eine Handfläche Eiweiß pro Mahlzeit", "Zuerst die Eiweißquelle planen, dann den Rest",
                    "Drei Mahlzeiten plus ein Snack reichen oft schon"]},
        {"art": "tipp", "nr": 3, "eyebrow": "Tipp Nummer zwei", "titel": "Das Frühstück aufwerten.",
         "punkte": ["Skyr oder Magerquark mit Beeren und Nüssen", "Rührei oder Omelett mit Gemüse",
                    "Haferflocken mit Quark statt nur mit Milch"]},
        {"art": "tipp", "nr": 4, "eyebrow": "Tipp Nummer drei", "titel": "Snacks clever wählen.",
         "punkte": ["Hüttenkäse oder Skyr", "Edamame oder geröstete Kichererbsen",
                    "Thunfisch, Eier oder Putenaufschnitt"]},
        {"art": "tabelle", "eyebrow": "Beispieltag", "titel": "So kommst du auf über 100 g",
         "zeilen": [["Frühstück", "250 g Skyr mit Beeren", "ca. 27 g"],
                    ["Mittag", "150 g Hähnchenbrust", "ca. 35 g"],
                    ["Snack", "200 g Hüttenkäse", "ca. 24 g"],
                    ["Abendessen", "200 g Tofu mit Gemüse", "ca. 30 g"]],
         "summe": ["Zusammen", "ca. 116 g"],
         "hinweis": "Werte gerundet. Bei Nierenerkrankungen die Eiweißmenge bitte ärztlich abklären."},
        {"art": "cta", "eyebrow": "Ernährungs-Coaching", "titel": 'Ernährung ohne <span>Diätfrust.</span>',
         "text": "Persönliche Kalorien- und Eiweißziele, Rezepte und Einkaufsliste in meiner App SMART Coaching – auch ohne Training buchbar.",
         "knopf": "Jetzt anfragen · Link in Bio"},
    ],
    "rueckentraining-buero": [
        {"art": "cover", "zahl": "5", "eyebrow": "Fit im Büro",
         "titel": 'Rücken&shy;training im <span>Büro</span>', "text": "5 Übungen für zwischendurch – direkt am Schreibtisch."},
        {"art": "tipp", "nr": 1, "eyebrow": "Übung eins", "titel": "Katze und Kuh im Sitzen.", "chip": "10 Wiederholungen",
         "punkte": ["Aufrecht sitzen, Hände auf die Knie", "Ausatmen: Rücken rund, Kinn zur Brust",
                    "Einatmen: Brust nach vorn, leichtes Hohlkreuz"]},
        {"art": "tipp", "nr": 2, "eyebrow": "Übung zwei", "titel": "Schulterblätter zusammen.", "chip": "10 × 3 Sekunden halten",
         "punkte": ["Arme anwinkeln wie ein „U“", "Schulterblätter nach hinten unten ziehen",
                    "Kurz halten, dann locker lassen"]},
        {"art": "tipp", "nr": 3, "eyebrow": "Übung drei", "titel": "Drehung im Sitzen.", "chip": "Je Seite 20 Sekunden",
         "punkte": ["Aufrecht sitzen, Füße fest am Boden", "Oberkörper zur Seite drehen, Hand an die Lehne",
                    "Ruhig weiteratmen, dann Seite wechseln"]},
        {"art": "tipp", "nr": 4, "eyebrow": "Übung vier", "titel": "Hüfte öffnen im Stehen.", "chip": "Je Seite 30 Sekunden",
         "punkte": ["Großer Schritt nach vorn, hinteres Knie leicht gebeugt", "Po anspannen, Becken nach vorn schieben",
                    "Dehnung vorne an der Hüfte spüren"]},
        {"art": "tipp", "nr": 5, "eyebrow": "Übung fünf", "titel": "Kinn zurück.", "chip": "10 × 5 Sekunden halten",
         "punkte": ["Aufrecht sitzen, Blick geradeaus", "Kinn waagerecht nach hinten schieben – Doppelkinn",
                    "Nacken wird lang, Schultern bleiben locker"]},
        {"art": "check", "eyebrow": "Bonus-Tipp", "titel": "Bewegung schlägt die perfekte Haltung",
         "punkte": ["Alle 30 bis 60 Minuten aufstehen", "Telefonate im Stehen oder Gehen",
                    "Bildschirm auf Augenhöhe", "Wasserflasche weiter weg stellen", "Treppe statt Aufzug"],
         "hinweis": "Bei akuten oder anhaltenden Schmerzen bitte ärztlich abklären."},
        {"art": "cta", "eyebrow": "Firmenfitness", "titel": 'Fit im Büro – mit dem ganzen <span>Team?</span>',
         "text": "Workshops „Gesunder Rücken im Büro“ und Einzel-Coachings direkt bei euch in der Firma in Wolfsburg und Umgebung.",
         "knopf": "Jetzt anfragen · Link in Bio"},
    ],
    "protein-mythen": [
        {"art": "cover", "zahl": "5", "eyebrow": "Mythen-Check",
         "titel": 'Protein-<span>Mythen</span>', "text": "Was stimmt – und was du getrost vergessen kannst."},
        {"art": "mythos", "nr": 1, "eyebrow": "Mythos Nummer eins",
         "titel": "Mehr als 30 g Eiweiß pro Mahlzeit sind verschwendet.",
         "falsch": "Dein Körper nutzt auch größere Portionen – nur über einen längeren Zeitraum.",
         "richtig": ["Am wichtigsten ist die Menge pro Tag",
                     "3 bis 4 eiweißreiche Mahlzeiten sind praktisch",
                     "Große Portion am Abend? Kein Problem"],
         "quelle": "Trommelen u. a., Cell Reports Medicine 2023"},
        {"art": "mythos", "nr": 2, "eyebrow": "Mythos Nummer zwei",
         "titel": "Ohne Shake kein Muskelaufbau.",
         "falsch": "Ein Shake ist nur ein bequemer Weg zu mehr Eiweiß – kein Muss.",
         "richtig": ["Quark, Eier, Fisch, Fleisch, Hülsenfrüchte reichen",
                     "Der Shake hilft, wenn es schnell gehen muss",
                     "Entscheidend: Training plus genug Eiweiß"],
         "quelle": "Morton u. a., British Journal of Sports Medicine 2018"},
        {"art": "mythos", "nr": 3, "eyebrow": "Mythos Nummer drei",
         "titel": "Direkt nach dem Training – sonst ist alles umsonst.",
         "falsch": "Das berühmte „30-Minuten-Fenster“ ist viel größer als gedacht.",
         "richtig": ["Eiweißreich essen, einige Stunden vor oder nach dem Training",
                     "Die Tagesmenge zählt mehr als die Uhrzeit",
                     "Kein Stress, wenn das Essen später kommt"],
         "quelle": "Schoenfeld u. a., JISSN 2013"},
        {"art": "mythos", "nr": 4, "eyebrow": "Mythos Nummer vier",
         "titel": "Viel Eiweiß schadet den Nieren.",
         "falsch": "Bei gesunden Menschen zeigen Studien keine Schäden durch eine höhere Eiweißzufuhr.",
         "richtig": ["Das gilt für gesunde Nieren",
                     "Bei einer Nierenerkrankung die Menge ärztlich abklären",
                     "Genug trinken gehört immer dazu"],
         "quelle": "Devries u. a., Journal of Nutrition 2018"},
        {"art": "mythos", "nr": 5, "eyebrow": "Mythos Nummer fünf",
         "titel": "Pflanzliches Eiweiß bringt nichts.",
         "falsch": "Auch pflanzliche Quellen zählen – gut kombiniert und in genug Menge.",
         "richtig": ["Tofu, Linsen, Kichererbsen, Bohnen",
                     "Kombinieren, z. B. Linsen mit Reis",
                     "Rein pflanzlich: etwas mehr einplanen"],
         "quelle": "Messina u. a., IJSNEM 2018"},
        {"art": "check", "eyebrow": "Zum Speichern", "titel": "Das bleibt hängen",
         "punkte": ["Die Tagesmenge zählt am meisten", "Beim Krafttraining etwa 1,6 g pro kg Körpergewicht",
                    "Auf 3 bis 4 Mahlzeiten verteilen", "Echte Lebensmittel zuerst, Shake bei Bedarf",
                    "Pflanzlich geht – gut kombiniert"],
         "hinweis": "Richtwerte für gesunde Erwachsene. Bei Nierenerkrankungen die Eiweißmenge bitte ärztlich abklären."},
        {"art": "cta", "eyebrow": "Personal Training", "titel": 'Training und Ernährung mit <span>Plan.</span>',
         "text": "Bei STARK in 12 bekommst du Trainings- und Ernährungsplan in der App und wöchentliche Check-ins – und ich komme zu dir.",
         "knopf": "Kennenlern-Training · Link in Bio"},
    ],
    "essen-vor-dem-training": [
        {"art": "cover", "zahl": "", "eyebrow": "Ernährung",
         "hintergrund": {"datei": "bilder/reispfanne-teller.jpg", "position": "center top",
                         "verlauf": "linear-gradient(180deg, rgba(11,18,24,.55) 0%, rgba(11,18,24,0) 14%, rgba(11,18,24,0) 27%, rgba(11,18,24,.92) 44%, #0B1218 51%)"},
         "css": "#k{padding-top:560px} #k .hg{background-size:100% auto} #k h1{font-size:124px;margin-top:22px} #k .wisch{margin-top:44px} #k .gross-zahl{display:none}",
         "titel": 'Essen vor\u00a0dem <span>Training</span>', "text": "Was, wann und wie viel – für volle Energie im Training."},
        {"art": "tipp", "nr": 1, "eyebrow": "Die Hauptmahlzeit", "titel": "Normal essen – mit etwas Abstand.",
         "chip": "2 bis 3 Stunden vorher",
         "foto": {"datei": "bilder/reispfanne-pfanne.jpg", "hoehe": 190, "position": "center 55%"},
         "punkte": ["Kohlenhydrate als Energie: Reis, Kartoffeln, Nudeln, Brot",
                    "Dazu Eiweiß: Hähnchen, Fisch, Eier, Quark oder Tofu",
                    "Eher wenig Fett – das verdaut langsamer"]},
        {"art": "tipp", "nr": 2, "eyebrow": "Wenn es knapp wird", "titel": "Ein kleiner Snack reicht.",
         "chip": "30 bis 60 Minuten vorher",
         "punkte": ["Banane oder ein anderes Stück Obst",
                    "Reiswaffeln mit etwas Honig",
                    "Ein Joghurt oder Skyr"],
         "infotitel": "Faustregel", "info": "Je näher am Training, desto kleiner und leichter verdaulich."},
        {"art": "tipp", "nr": 3, "eyebrow": "Morgens trainieren", "titel": "Nüchtern ins Training?",
         "boxtitel": "Das geht", "punkte": ["Bei lockerem, kürzerem Training, wenn du dich fit fühlst",
                                            "Schwindelig oder schlapp? Dann kleiner Snack vorher"],
         "infotitel": "Gut zu wissen", "info": "Bei hartem Krafttraining sind die meisten mit einer Kleinigkeit im Magen stärker. Danach gut frühstücken."},
        {"art": "fehler", "nr": 4, "eyebrow": "Lieber nicht direkt davor", "titel": "Schwer im Magen.",
         "falsch": "Burger, Pommes, Sahnesoße oder eine große Portion Bohnen kurz vor dem Training.",
         "richtig": ["Fettiges und sehr Ballaststoffreiches mit Abstand essen",
                     "Keine riesigen Portionen in der letzten Stunde",
                     "Neues lieber nicht vor dem Training testen"]},
        {"art": "tipp", "nr": 5, "eyebrow": "Oft vergessen", "titel": "Trinken gehört dazu.",
         "chip": "ca. 2 Stunden vorher",
         "punkte": ["Über den Tag verteilt gut trinken",
                    "Vor dem Training etwa ein bis zwei Gläser Wasser",
                    "Wasserflasche mit ins Training nehmen"]},
        {"art": "tabelle", "eyebrow": "Zum Speichern", "titel": "Beispiele für deinen Tag",
         "zeilen": [["Training morgens", "Banane und ein Joghurt", "30–60 min"],
                    ["Training mittags", "Haferflocken mit Quark und Beeren", "2–3 h"],
                    ["Nach der Arbeit", "Reis mit Hähnchen und Gemüse zum Mittag", "3–4 h"],
                    ["Plus kurz davor", "Reiswaffeln mit Honig", "30–60 min"]],
         "summe": ["Faustregel", "je näher, desto kleiner"],
         "hinweis": "Richtwerte für gesunde Erwachsene. Teste, was dir bekommt – jeder Magen ist anders."},
        {"art": "cta", "eyebrow": "Personal Training", "titel": 'Training und Ernährung mit <span>Plan.</span>',
         "hintergrund": {"datei": "../../../personal-training/img/mark-portrait-outdoor.webp", "position": "70% top",
                         "verlauf": "linear-gradient(180deg, rgba(11,18,24,.35) 0%, rgba(11,18,24,.85) 35%, rgba(11,18,24,.97) 55%)"},
         "text": "Bei STARK in 12 bekommst du Trainings- und Ernährungsplan in der App und wöchentliche Check-ins – und ich komme zu dir.",
         "knopf": "Kennenlern-Training · Link in Bio"},
    ],
    "cortisol-muskelaufbau": [
        {"art": "cover", "zahl": "", "eyebrow": "Stress & Training",
         "hintergrund": {"datei": "../../../personal-training/img/mark-outdoor.webp", "position": "center 20%",
                         "verlauf": "linear-gradient(180deg, rgba(11,18,24,.45) 0%, rgba(11,18,24,.1) 18%, rgba(11,18,24,.55) 38%, rgba(11,18,24,.95) 55%, #0B1218 62%)"},
         "css": "#k{padding-top:530px} #k h1{font-size:118px;margin-top:22px} #k .wisch{margin-top:36px} #k .gross-zahl{display:none}",
         "titel": 'Cortisol &amp; <span>Muskel\u00adaufbau</span>', "text": "Wie Dauerstress deine Fortschritte bremst\u00a0– und was wirklich hilft."},
        {"art": "tipp", "nr": 1, "eyebrow": "Was ist Cortisol?", "titel": "Kein Feind – ein Alarmhormon.",
         "boxtitel": "Cortisol hilft dir", "punkte": ["Stellt bei Belastung schnell Energie bereit",
                                                       "Steigt morgens an und macht dich wach",
                                                       "Steigt auch beim Training – das ist normal"],
         "infotitel": "Gut zu wissen", "info": "Kurzfristig ist Cortisol sinnvoll. Zum Problem wird es erst, wenn der Stress nie aufhört."},
        {"art": "mythos", "nr": 2, "eyebrow": "Mythos",
         "titel": "Training treibt Cortisol hoch – das frisst Muskeln.",
         "falsch": "Der kurze Anstieg beim Training steht dem Muskelaufbau nicht im Weg. Nach einigen Stunden ist der Wert wieder unten.",
         "richtig": ["Wachstumsreiz, Eiweiß und Erholung entscheiden",
                     "Der Anstieg nach dem Training sagt wenig über deinen Muskelzuwachs",
                     "Bremsen kann Stress, der Tag und Nacht anhält"],
         "quelle": "West & Phillips, Eur J Appl Physiol 2012"},
        {"art": "tipp", "nr": 3, "eyebrow": "Wenn es zum Problem wird", "titel": "Dauerstress bremst.",
         "boxtitel": "Typische Auslöser", "punkte": ["Zu wenig Schlaf über Wochen",
                                                     "Druck im Job oder privat, ohne Pause",
                                                     "Hartes Training plus harte Diät"],
         "infotitel": "Aus der Forschung", "info": "Studierende mit viel Stress legten in 12 Wochen Krafttraining weniger Kraft zu als entspannte (Bartholomew u. a., J Strength Cond Res 2008)."},
        {"art": "tipp", "nr": 4, "eyebrow": "Hebel Nummer eins", "titel": "Schlaf ist Training.",
         "chip": "7 bis 9 Stunden",
         "punkte": ["Feste Schlafzeiten, auch am Wochenende",
                    "Schlafzimmer dunkel, kühl und ruhig",
                    "Handy 30 Minuten vorher weglegen"],
         "infotitel": "Aus der Forschung", "info": "Eine Nacht ohne Schlaf: Muskelaufbau −18 %, Cortisol +21 % (Lamon u. a., Physiological Reports 2021)."},
        {"art": "fehler", "nr": 5, "eyebrow": "Zu viel des Guten", "titel": "Mehr ist nicht immer besser.",
         "falsch": "Jeden Tag bis zur Erschöpfung trainieren, kaum Ruhetage und nebenbei radikal Kalorien sparen.",
         "richtig": ["Ruhetage fest einplanen", "Lieber konzentriert als endlos lange trainieren",
                     "Kein zu großes Kaloriendefizit, genug Eiweiß"]},
        {"art": "check", "eyebrow": "Zum Speichern", "titel": "5 Hebel gegen Dauerstress",
         "punkte": ["7 bis 9 Stunden Schlaf", "Genug essen – vor allem Eiweiß", "Ruhetage gehören zum Plan",
                    "Spazieren gehen, am besten draußen", "Bewusst runterfahren: atmen, Pausen ohne Handy"],
         "hinweis": "Kein Ersatz für ärztlichen Rat. Bei anhaltender Erschöpfung oder Schlafproblemen bitte ärztlich abklären."},
        {"art": "cta", "eyebrow": "Personal Training", "titel": 'Training mit Plan – und mit <span>Pausen.</span>',
         "hintergrund": {"datei": "../../../personal-training/img/mark-portrait-outdoor.webp", "position": "70% top",
                         "verlauf": "linear-gradient(180deg, rgba(11,18,24,.35) 0%, rgba(11,18,24,.85) 35%, rgba(11,18,24,.97) 55%)"},
         "text": "Bei STARK in 12 planen wir Belastung und Erholung gemeinsam – mit Trainings- und Ernährungsplan in der App, wöchentlichen Check-ins, und ich komme zu dir.",
         "knopf": "Kennenlern-Training · Link in Bio"},
    ],
}

if __name__ == "__main__":
    for name, folien in KARUSSELLS.items():
        ziel = HIER / f"karussell-{name}.html"
        ziel.write_text(seite(folien), encoding="utf-8")
        print(ziel.name, len(folien), "Folien")
