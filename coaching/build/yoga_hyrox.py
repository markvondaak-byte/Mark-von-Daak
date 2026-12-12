#!/usr/bin/env python3
"""Ergänzt die Bereiche Yoga und Hyrox in daten/uebungen.json (einmalig, idempotent).

    python3 coaching/build/yoga_hyrox.py

Neue Übungen bekommen die Gruppe „Yoga“ bzw. „Hyrox“. Passende vorhandene
Übungen (z. B. Kindhaltung, Ski-Ergometer) bekommen zusätzlich das Feld
`auch`, damit sie in beiden Filtern erscheinen.
"""

import json
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DATEN = APP / "daten" / "uebungen.json"

Y = dict(gruppe="Yoga", orte=["studio", "zuhause"], gewicht=False, zeit=True, geraet="Yogamatte")
H = dict(gruppe="Hyrox", orte=["studio"])

NEU = [
    dict(id="berghaltung", name="Berghaltung (Tadasana)", **Y,
         schritte=["Füße hüftbreit oder geschlossen, Gewicht gleichmäßig auf beiden Füßen.",
                   "Knie locker gestreckt, Becken neutral, Bauch leicht aktiv.",
                   "Brustbein heben, Schultern sinken lassen, Arme hängen locker.",
                   "Ruhig durch die Nase atmen."],
         tipp="Sekunden eintragen. Die Ausgangshaltung für alle Stehhaltungen – hier spürst du, wie du stehst."),
    dict(id="herabschauender-hund", name="Herabschauender Hund", **Y,
         schritte=["Aus dem Vierfüßlerstand die Zehen aufstellen.",
                   "Hüfte nach hinten oben schieben, bis der Körper ein umgekehrtes V bildet.",
                   "Hände schulterbreit, Finger gespreizt, Arme und Rücken in einer Linie.",
                   "Fersen Richtung Boden sinken lassen, Kopf locker zwischen den Armen."],
         tipp="Sekunden eintragen. Knie dürfen gebeugt bleiben – ein langer Rücken ist wichtiger als gestreckte Beine."),
    dict(id="krieger-1", name="Krieger I", **Y,
         schritte=["Großer Schritt nach vorn, hinterer Fuß etwa 45° ausgedreht.",
                   "Vorderes Knie über dem Knöchel beugen, hinteres Bein gestreckt.",
                   "Hüfte nach vorn ausrichten.",
                   "Arme über den Kopf strecken, Schultern bleiben tief."],
         tipp="Sekunden pro Seite eintragen. Kräftigt die Beine und öffnet den Hüftbeuger des hinteren Beins."),
    dict(id="krieger-2", name="Krieger II", **Y,
         schritte=["Weiter Stand, vorderer Fuß zeigt nach vorn, hinterer quer.",
                   "Vorderes Knie über dem Knöchel beugen, es zeigt Richtung kleiner Zeh.",
                   "Hüfte und Brust zur Seite geöffnet.",
                   "Arme auf Schulterhöhe ausstrecken, Blick über die vordere Hand."],
         tipp="Sekunden pro Seite eintragen. Das Knie nicht nach innen fallen lassen."),
    dict(id="krieger-3", name="Krieger III", **Y,
         schritte=["Aus dem Stand das Gewicht auf ein Bein verlagern.",
                   "Oberkörper nach vorn neigen, hinteres Bein gestreckt anheben.",
                   "Oberkörper und Bein bilden eine Linie, Hüfte bleibt gerade.",
                   "Arme nach vorn oder seitlich ausstrecken."],
         tipp="Sekunden pro Seite eintragen. Zum Einstieg die Hände auf einen Stuhl stützen."),
    dict(id="dreieck", name="Dreieck (Trikonasana)", **Y,
         schritte=["Weiter Stand, beide Beine gestreckt, vorderer Fuß zeigt nach vorn.",
                   "Arme auf Schulterhöhe, Oberkörper weit über das vordere Bein schieben.",
                   "Untere Hand ans Schienbein oder auf einen Block, obere Hand zur Decke.",
                   "Brust bleibt offen, beide Flanken lang."],
         tipp="Sekunden pro Seite eintragen. Lieber höher greifen und lang bleiben, als den Rücken krumm zu machen."),
    dict(id="seitwinkel", name="Gestreckter Seitwinkel", **Y,
         schritte=["Aus Krieger II den vorderen Unterarm auf den Oberschenkel legen.",
                   "Obere Hand schräg über den Kopf strecken.",
                   "Linie vom hinteren Fuß bis in die Fingerspitzen.",
                   "Brust zur Decke drehen."],
         tipp="Sekunden pro Seite eintragen. Dehnt die ganze Körperseite und kräftigt die Beine."),
    dict(id="baum", name="Baum (Vrksasana)", **Y,
         schritte=["Gewicht auf ein Bein verlagern.",
                   "Die andere Fußsohle an die Innenseite von Wade oder Oberschenkel legen – nicht ans Knie.",
                   "Knie zeigt zur Seite, Becken bleibt gerade.",
                   "Hände vor der Brust oder über dem Kopf, Blick auf einen festen Punkt."],
         tipp="Sekunden pro Seite eintragen. Gut fürs Gleichgewicht – Wackeln gehört dazu."),
    dict(id="stuhl", name="Stuhl (Utkatasana)", **Y,
         schritte=["Füße zusammen oder hüftbreit.",
                   "Knie beugen und die Hüfte nach hinten schieben, als würdest du dich setzen.",
                   "Gewicht auf den Fersen, Knie bleiben hinter den Zehen.",
                   "Arme über den Kopf strecken, Rücken lang."],
         tipp="Sekunden eintragen. Kräftigt Beine und Po – ruhig weiteratmen."),
    dict(id="kobra", name="Kobra", **Y,
         schritte=["Bauchlage, Hände neben der Brust, Ellbogen nah am Körper.",
                   "Fußrücken und Becken liegen am Boden.",
                   "Mit der Rückenkraft die Brust anheben, Arme helfen nur leicht.",
                   "Schultern weg von den Ohren, Nacken lang."],
         tipp="Sekunden eintragen. Nur so hoch, wie es im unteren Rücken angenehm bleibt."),
    dict(id="heraufschauender-hund", name="Heraufschauender Hund", **Y,
         schritte=["Bauchlage, Hände unter den Schultern.",
                   "Arme strecken und die Brust nach vorn oben schieben.",
                   "Oberschenkel und Knie heben vom Boden ab, Fußrücken drücken in die Matte.",
                   "Schultern tief, Blick nach vorn."],
         tipp="Sekunden eintragen. Teil des Sonnengrußes – wer es sanfter mag, nimmt die Kobra."),
    dict(id="tiefer-ausfallschritt", name="Tiefer Ausfallschritt (Anjaneyasana)", **Y,
         schritte=["Aus dem Ausfallschritt das hintere Knie ablegen.",
                   "Vorderes Knie über dem Knöchel.",
                   "Hüfte sanft nach vorn unten sinken lassen.",
                   "Arme über den Kopf, Brust heben."],
         tipp="Sekunden pro Seite eintragen. Ein Kissen unter dem hinteren Knie schont das Gelenk."),
    dict(id="vorbeuge-stehend", name="Stehende Vorbeuge (Uttanasana)", **Y,
         schritte=["Hüftbreit stehen.",
                   "Aus der Hüfte nach vorn beugen, Knie gern leicht gebeugt.",
                   "Oberkörper hängen lassen, Hände zum Boden oder an die Ellbogen.",
                   "Kopf und Nacken ganz locker."],
         tipp="Sekunden eintragen. Langsam und mit gebeugten Knien wieder aufrollen."),
    dict(id="vorbeuge-sitzend", name="Sitzende Vorbeuge (Paschimottanasana)", **Y,
         schritte=["Aufrecht sitzen, Beine nach vorn gestreckt.",
                   "Einatmen und den Rücken lang machen.",
                   "Ausatmen und mit langem Rücken aus der Hüfte nach vorn neigen.",
                   "Hände an Schienbeine oder Füße."],
         tipp="Sekunden eintragen. Knie dürfen gebeugt sein – ein Kissen unter dem Po hilft beim Aufrichten."),
    dict(id="schmetterling", name="Schmetterling (Baddha Konasana)", **Y,
         schritte=["Aufrecht sitzen, Fußsohlen aneinander.",
                   "Fersen so nah zum Körper, wie es angenehm ist.",
                   "Knie sinken nach außen, Hände halten die Füße.",
                   "Rücken lang, optional mit langem Rücken nach vorn neigen."],
         tipp="Sekunden eintragen. Öffnet die Hüfte und dehnt die Innenseite der Oberschenkel."),
    dict(id="drehsitz", name="Drehsitz (Ardha Matsyendrasana)", **Y,
         schritte=["Aufrecht sitzen, ein Bein angewinkelt über das andere stellen.",
                   "Einatmen und groß werden.",
                   "Ausatmen und zur Seite des aufgestellten Knies drehen.",
                   "Ellbogen außen ans Knie, hintere Hand stützt hinter dem Po."],
         tipp="Sekunden pro Seite eintragen. Die Drehung kommt aus der Brustwirbelsäule, nicht aus dem Nacken."),
    dict(id="schulterbruecke", name="Schulterbrücke (Setu Bandha)", **Y,
         schritte=["Rückenlage, Füße hüftbreit aufgestellt, Arme neben dem Körper.",
                   "Füße in den Boden drücken und das Becken heben.",
                   "Knie zeigen nach vorn, Po aktiv.",
                   "Brust Richtung Kinn, Nacken bleibt frei."],
         tipp="Sekunden eintragen. Den Kopf in dieser Haltung nicht drehen."),
    dict(id="boot", name="Boot (Navasana)", **Y,
         schritte=["Sitzen, Knie gebeugt, Füße am Boden.",
                   "Oberkörper mit langem Rücken leicht zurücklehnen.",
                   "Füße anheben, Schienbeine parallel zum Boden.",
                   "Arme nach vorn strecken, optional die Beine strecken."],
         tipp="Sekunden eintragen. Kräftigt die Bauchmuskeln – Rücken lang, nicht rund."),
    dict(id="liegende-drehung", name="Liegende Drehung", **Y,
         schritte=["Rückenlage, Arme seitlich auf Schulterhöhe.",
                   "Ein Knie zur Brust ziehen.",
                   "Das Knie über den Körper zur anderen Seite sinken lassen.",
                   "Beide Schultern bleiben am Boden, Blick zur Gegenseite."],
         tipp="Sekunden pro Seite eintragen. Entspannt den unteren Rücken – gut zum Abschluss."),
    dict(id="happy-baby", name="Happy Baby", **Y,
         schritte=["Rückenlage, Knie zur Brust ziehen.",
                   "Außenkanten der Füße greifen, Fußsohlen zur Decke.",
                   "Knie sinken neben den Oberkörper.",
                   "Unterer Rücken bleibt am Boden, sanft hin und her schaukeln."],
         tipp="Sekunden eintragen. Öffnet die Hüfte und entspannt den unteren Rücken."),
    dict(id="sonnengruss", name="Sonnengruß A", gruppe="Yoga", orte=["studio", "zuhause"], gewicht=False,
         ausdauer=True, geraet="Yogamatte",
         schritte=["Berghaltung, einatmen und die Arme über den Kopf heben.",
                   "Ausatmen in die stehende Vorbeuge, einatmen und den Rücken halb aufrichten.",
                   "Ausatmen, in den Stütz zurück und kontrolliert absenken (Knie gern ablegen).",
                   "Einatmen in Kobra oder heraufschauenden Hund.",
                   "Ausatmen in den herabschauenden Hund, fünf Atemzüge halten.",
                   "Nach vorn kommen und mit dem Einatmen zurück in den Stand."],
         tipp="Minuten eintragen. 3–5 Runden wärmen den ganzen Körper auf – eine Bewegung pro Atemzug."),
    dict(id="entspannung", name="Endentspannung (Savasana)", gruppe="Yoga", orte=["studio", "zuhause"], gewicht=False,
         ausdauer=True, geraet="Yogamatte",
         schritte=["Rückenlage, Beine locker gestreckt, Füße fallen nach außen.",
                   "Arme neben dem Körper, Handflächen nach oben.",
                   "Augen schließen, den Körper schwer werden lassen.",
                   "Natürlich atmen und einfach nur wahrnehmen."],
         tipp="Minuten eintragen. 3–5 Minuten zum Abschluss – gehört zum Training dazu."),
    # Hyrox
    dict(id="hyrox-lauf", name="Laufen (1-km-Intervalle)", **H, gewicht=False, ausdauer=True, geraet="Laufband oder draußen",
         schritte=["Im Wettkampf läufst du 8 × 1 km, nach jedem Kilometer folgt eine Station.",
                   "Gleichmäßiges Tempo, das du auch nach den Stationen halten kannst.",
                   "Nach einer Station die ersten 200 m bewusst locker anlaufen.",
                   "Aufrecht, kurze Schritte, ruhig atmen."],
         tipp="Minuten eintragen. Das Laufen ist der größte Teil eines Hyrox – trainiere es nach Kraftübungen (Compromised Running)."),
    dict(id="sled-pull", name="Schlitten ziehen (Seil)", **H, gewicht=True, zeit=True, geraet="Schlitten",
         schritte=["Seil greifen, leicht in die Knie, Gewicht nach hinten.",
                   "Seil Hand über Hand kräftig heranziehen.",
                   "Rücken gerade, Kraft aus Beinen und Hüfte.",
                   "Ist das Seil eingeholt, ein paar Schritte zurückgehen und weiter."],
         tipp="Wiederholungen als Sekunden eintragen. Hyrox-Distanz: 50 m."),
    dict(id="burpee-weitsprung", name="Burpee-Weitsprünge", **H, gewicht=False, geraet="Körpergewicht",
         orte_override=["studio", "zuhause"],
         schritte=["Hände auf den Boden, Beine zurück, Brust zum Boden.",
                   "Füße zurück zu den Händen bringen.",
                   "Mit beiden Beinen gleichzeitig nach vorn springen.",
                   "Weich landen und direkt die nächste Wiederholung."],
         tipp="Hyrox-Distanz: 80 m. Gleichmäßiger Rhythmus ist schneller als Sprints mit Pausen."),
    dict(id="sandbag-lunges", name="Sandbag-Ausfallschritte", **H, gewicht=True, geraet="Sandbag",
         schritte=["Sandbag auf den Schultern hinter dem Nacken ablegen.",
                   "Großer Schritt nach vorn, hinteres Knie berührt leicht den Boden.",
                   "Aus dem vorderen Bein hochdrücken und das hintere Bein nach vorn bringen.",
                   "Oberkörper aufrecht, Bauch fest."],
         tipp="Hyrox-Distanz: 100 m. Gewicht des Sandbags ins kg-Feld eintragen."),
]

AUCH = {
    "kindhaltung": "Yoga", "katze-kuh": "Yoga", "taube": "Yoga",
    "skierg": "Hyrox", "sled-push": "Hyrox", "rudergeraet": "Hyrox",
    "farmers-walk": "Hyrox", "wall-balls": "Hyrox", "laufband": "Hyrox",
}


def main():
    daten = json.loads(DATEN.read_text(encoding="utf-8"))
    for g in ("Yoga", "Hyrox"):
        if g not in daten["gruppen"]:
            daten["gruppen"].append(g)
    vorhanden = {u["id"] for u in daten["uebungen"]}
    for u in NEU:
        u = dict(u)
        orte = u.pop("orte_override", None)
        if orte:
            u["orte"] = orte
        if u["id"] not in vorhanden:
            daten["uebungen"].append(u)
    for u in daten["uebungen"]:
        if u["id"] in AUCH:
            u["auch"] = [AUCH[u["id"]]]
    import importlib.util
    spec = importlib.util.spec_from_file_location("uv", APP / "build" / "uebungsvideos.py")
    uv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uv)
    uv.speichern(daten)
    print(len(daten["uebungen"]), "Übungen")


if __name__ == "__main__":
    main()
