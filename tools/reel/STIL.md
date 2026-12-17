# Reel-Stil (Instagram-Reels, TikTok, Shorts)

Abgeleitet aus zwei Vorbild-Reels, die Mark am 02.12.2026 geschickt hat
(Bild für Bild und Tonspur ausgewertet). Gilt für **alle künftigen Reels**
von Mark. Bauen mit `tools/reel/reel.py` (Muster `beispiel.yaml`).

## Was die Vorbilder ausmacht

| Merkmal | Vorbild (gemessen) | Umsetzung in `reel.py` |
|---|---|---|
| Format | 9:16, 720 × 1280, 25 fps, HEVC | 1080 × 1920, 30 fps, H.264 (Instagram rechnet selbst herunter) |
| Länge | 14 s bzw. 17,8 s | 14–18 s, davon ~4 s Endkarte |
| Bild | **eine durchgehende Aufnahme, kein Schnitt**: eine Übung (Curls, Schulterdrücken), Gym in Dunkelgrau/Schwarz, weiße Decke | eigene Aufnahme, möglichst ein Clip; Fotos gehen zur Not (langsame Fahrt) |
| Kamera | Stativ/ruhige Hand, leicht von unten oder schräg seitlich, Person füllt das Bild | beim Filmen beachten (siehe unten) |
| Farbe | kräftiger Kontrast, satte Schwärzen, warme Haut | leichter „Look“ (Kontrast +8 %, Sättigung +6 %, etwas wärmer), abschaltbar mit `look: false` |
| Text | 3–4 kurze Sätze, je ~3,5 s, **ganzer Satz auf einmal**, harter Wechsel | gleichmäßig verteilt oder feste Zeiten |
| Schrift | weiße, runde Grotesk (halbfett), mittig, 2–4 Zeilen, ~72 % Bildbreite, weicher dunkler Schatten, **kein Kasten** | Poppins SemiBold 54 px, max. 800 px breit, Schatten weich |
| Textposition | Mitte des Blocks bei ~75 % der Höhe (unteres Drittel, über der Instagram-Leiste) | `TEXT_MITTE_Y = 0.755` |
| Textbeginn | Video 1 nach 0,5 s; Video 2 erst nach **3 s** (erst Bewegung als Hook) | `text_start: 0.5` oder `3.0` |
| Wasserzeichen | kleines Instagram-Zeichen + Handle (schmale Versalien) oben rechts bei ~26 % Höhe; leuchtet einmal bunt auf; **wechselt nach ~⅔ auf die linke Seite** (~55 % Höhe) – erschwert Abschneiden/Übernehmen | Bebas Neue, Wechsel bei 62 % der Zeit bis zur Endkarte |
| Endkarte | letzte ~4 s: Bild läuft weiter, auf ~30 % abgedunkelt, letzter Satz bleibt gedimmt stehen, großes Instagram-Zeichen in der Mitte (weiß → Farbverlauf → weiß), Handle darunter | genau so (`endkarte: 4.0`) |
| Ton | durchgehende, treibende Musik (laut, Mittel −15 dB, Spitze 0 dB), **kein Sprecher**; Musik bricht zur Endkarte ab, kurze Stille, kurzer Nachhall | Musik in der App wählen (empfohlen) oder `musik:`; endet zur Endkarte mit 0,25 s Ausblendung |

## Texte schreiben (Dramaturgie)

Die Sätze bilden einen kleinen Gedankengang, kein Werbetext:

1. **These, die etwas widerlegt:** „Disziplin heißt nicht, jeden Tag
   motiviert zu sein.“
2. **Umdeutung:** „Sie beginnt an den Tagen, an denen du keine Lust hast.“
3. **Zuspitzung:** „Wer nur trainiert, wenn es sich gut anfühlt, baut keine
   Disziplin auf.“
4. *(optional)* **Folge/Pointe:** „Dann hängst du von deiner Motivation ab.“

Regeln: je Satz höchstens ~15 Wörter (2–3 Zeilen), du-Form, deutsche
Anführungszeichen, keine Hashtags/Emojis im Bild, keine Heil- oder
Ergebnisversprechen. Ein einzelner langer Satz (Vorbild 2: „Wer lernt, die
Monotonie zu meistern, …“) geht auch – dann `text_start: 3.0`.

## Beim Filmen

- Hochkant, 4K oder 1080p, 25–30 fps, **15–18 s am Stück** filmen.
- Eine ruhige, saubere Übung, Gesicht und Oberkörper gut im Bild; die Mitte
  des unteren Drittels nicht zu hell (dort steht der Text).
- Dunkler Hintergrund / wenig Unruhe; seitliches oder schräges Licht.
- Kopf nicht ganz oben anschneiden: oben rechts sitzt das Wasserzeichen.

## Schnitt-Ablauf (so wird jedes Reel geschnitten)

1. **Rohaufnahme ablegen** – Mark schickt den Clip (Upload); nicht ins
   Repository committen (`tools/reel/out/` und Uploads bleiben lokal).
2. **Sichten:** `python3 tools/reel/reel.py --sichten <clip.mp4> [--takt 0.5]`
   → Kontaktbogen-PNGs mit Zeitstempel (alle 0,5 s ein Bild), erkannte
   Schnitte, Lautstärke. Kontaktbögen ansehen (Read-Tool).
3. **Abschnitt wählen:** die besten **14–18 s am Stück** – saubere
   Wiederholungen, Gesicht sichtbar, kein Wackeln, kein Ein-/Aussteigen in
   die Übung am Anfang (Vorbild 2 startet mitten im Ansetzen, Vorbild 1
   mitten im Curl). Daraus `von:`/`bis:` in der YAML. Mehrere Clips nur,
   wenn keine Aufnahme lang genug ist (dann in Bewegung schneiden).
4. **Texte setzen:** 3–4 Sätze nach der Dramaturgie oben; Zeiten
   gleichmäßig lassen oder an Wiederholungen ausrichten (`von:`/`bis:` je
   Satz), letzte ~4 s sind Endkarte. Hook-Variante: `text_start: 3.0`.
   Bei hellem, buntem Hintergrund (Essen, draußen) `schatten: stark`.
   Kein Gedankenstrich am Zeilenanfang: geschütztes Leerzeichen davor
   (`Gemüse\u00a0– alles`); Sätze so kürzen, dass sie auf 2 Zeilen passen.
   Tonspur der Clips mit Sprache vorher verschriften (faster-whisper,
   Modell `small`, Audio als 16-kHz-WAV), damit die Sätze zum Gesagten
   passen. Story-Exporte mit eingebrannten Stickern nicht verwenden.
   Fotos (Handy) werden nach ihrer EXIF-Drehung aufgerichtet. Soll ein
   Motiv (z. B. der fertige Teller) **ganz** im Bild sein: beim Foto-Clip
   `motiv: [x0, y0, x1, y1]` (Anteile im aufrechten Foto), optional
   `motiv_breite` (0.86) und `motiv_y` (0.42 = über dem Text). Lücken füllt
   das weichgezeichnete Foto.
5. **Prüfen:** `--vorschau` → ein Bild je Satz + Endkarte; Text darf
   Gesicht nicht verdecken, Wasserzeichen nicht auf dem Kopf liegen.
6. **Bauen** ohne `--vorschau`, MP4 mit SendUserFile schicken, dazu
   Vorschlag für Caption + 3–5 Hashtags im Chat (nicht im Bild).
7. Die YAML des Reels unter `tools/reel/reels/<datum>-<thema>.yaml`
   committen (ohne Videodatei), damit es sich später neu bauen lässt.

## Rechtliches

- **Nur eigene Aufnahmen** verwenden – die Vorbild-Videos, ihr Handle und
  ihre Musik nicht übernehmen.
- Musik am besten in der Instagram-/TikTok-App aus der Bibliothek wählen
  (dort lizenziert). Eine eigene Datei über `musik:` muss für die Nutzung
  (bei Werbung: kommerziell) lizenziert sein.
- Das Instagram-Zeichen darf laut Meta-Markenrichtlinien genutzt werden, um
  auf das eigene Profil hinzuweisen; nicht verzerren oder umgestalten.
- Schriften Poppins und Bebas Neue liegen unter der SIL Open Font License
  in `tools/reel/fonts/`.

## Varianten (aus drei weiteren Vorbildern vom 02.12.2026)

Alle drei Vorbilder nutzen **dieselbe Wasserzeichen- und Endkarten-Vorlage**
wie der Grundstil (kleines Instagram-Zeichen oben rechts → Wechsel nach
links, Endkarte mit großem Zeichen). Die bleibt also in jeder Variante.
Fertige Muster: `tools/reel/vorlagen/*.yaml`.

| Variante | Vorbild (ausgewertet) | Merkmale | YAML-Schalter |
|---|---|---|---|
| **Grundstil** | Discipline-/Monotonie-Reels | eine Aufnahme, Sätze unten, warm | (Standard) |
| **Wucht** | Gymshark „Winter Arc“, 23,6 s | Hook **gesprochen** (0–7 s) + Wort für Wort in großen schmalen Versalien („CONGRATULATIONS.“ / „YOU’RE HALFWAY *THROUGH*“ / „YOUR NEXT *CHALLENGE*“ / „IS TO *LOCK IN.*“), kleine Zeile + große Schlüsselzeile, meist linksbündig oben (~20 % Höhe); danach **schnelle Schnitte im Beat** (0,2–1,2 s, ~50 Schnitte); kühler Petrol-Look mit warmen Lichtern | `textart: wucht`, `look: kalt`, Texte `"klein|*GROSS*"`, `y`, `ausrichtung`, viele kurze Clips mit `von`/`bis` |
| **Kino** | @gym.zenoz (Cbum), 65,6 s | **Kinobalken** oben/unten (Bildfeld 3:4), Amber-Look mit tiefen Schatten und Vignette, schräger, gesperrter **Markenschriftzug** in hellem Gold unten mittig, anfangs lange Einstellungen, dann Schnitte alle ~3,5 s im Takt, **Schwarzblenden** zwischen Abschnitten; keine Sätze, nur Musik | `look: warm`, `balken: true`, `marke: "Mark von Daak"`, Clip-Schalter `blende: schwarz` |
| **Doku-SW** | Cbum Olympia-Edit, 50,3 s | **Schwarzweiß**, harter Kontrast, Korn; Geschichte Backstage → Bühne; Einstieg mit **O-Ton** (Stadionansage), dann Musik; Schnitte alle 2–5 s; Schwarzblende vor dem großen Moment | `look: sw`, `blende: schwarz`, `ton_original: true` für den O-Ton |

Hinweise:
- Die Vorbilder sind fremde Edits mit fremden Aufnahmen und kommerzieller
  Musik (u. a. Jay-Z, Egzod) – nur die **Machart** wird übernommen.
- Wucht lebt von der eigenen Stimme: Mark spricht den Hook ein (Handy reicht),
  `ton_original: true` beim ersten Clip, Text Wort für Wort darauf takten
  (Wortzeiten aus der Verschriftung, `wort_takt:` je Satz).
- Für Montagen viele kurze Clips aus mehreren Aufnahmen; Schnitte auf die
  Schläge der Musik legen (Musik vorher wählen, Schlagzeiten notieren).

## Variante Alltag (Vorbild @joshuamaier_, 04.12.2026)

„Erst essen, dann trainieren“ – 14,5 s, ohne Sätze, lebt von Bildern und Takt.

| Zeit | Inhalt | Schnitt |
|---|---|---|
| 0–4,3 s | Essen in Makro-Nahaufnahmen: Pfanne aufs Feld, Ölspray, Ei aufschlagen, Eier brutzeln, fertiger Teller | 6 Schnitte, je 0,5–0,8 s |
| 4,3–10,4 s | Training im dunklen Gym (Latzug, Rudern, Rücken von hinten) | 3–4 Einstellungen, je 1,5–2,3 s |
| 10,4–14,5 s | Endkarte (gleiche Vorlage wie immer) | – |

- **Look sehr dunkel** (Ø-Helligkeit ~12 %), Low-Key, entsättigt, Lichter
  bleiben hell → `look: dunkel`.
- **Kein Satztext.** Nur eine winzige, weit gesperrte Serifen-Zeile in
  Versalien genau in der Bildmitte („DONT BE LAZY“), halbtransparent, die
  ganze Zeit sichtbar → `tagline: "…"` (2–4 Wörter, Haltung statt
  Erklärung, z. B. „Kein Tag ohne“, „Erst essen. Dann ziehen.“).
- Wasserzeichen-Wechsel nach links bei ~62 % – wie im Grundstil.
- **Ton:** ruhiger Beat mit Vocal-Sample („You are beautiful“) ab Sekunde 0,
  bricht zur Endkarte ab, ~0,4 s Stille, dann ein Akzent-Sound, wenn das
  große Zeichen bunt wird. Musik aus der App wählen.
- Passt für Marks Koch-/Meal-Prep-Clips + kurze Trainingsclips. Beim Filmen:
  Handy nah ran (Makro), jede Handlung als eigener 2–3-s-Clip, Gym-Clips von
  hinten/seitlich bei wenig Licht.

## Reels für Kunden/Studios (z. B. v8 fitness Heinenkamp, 10.12.2026)

- Handle des Studios statt `@markvondaak.coaching` (vom Studio-Impressum bzw.
  der Website übernehmen, nicht raten); `marke:` = Standort-Zeile.
- `endkarte_logo:` Kundenlogo (Fassung für dunklen Grund, unter
  `tools/reel/kunden/<kunde>/`) ersetzt das große Instagram-Zeichen; darunter
  kleines Zeichen + Handle und `endkarte_zeilen:` (z. B. Adresse).
- Schwache Handy-/Story-Clips (unter 1080 px): `bildqualitaet: hoch`
  (vidstab-Stabilisierung, Entrauschen, Nachschärfen nach dem Hochrechnen).
- „Professionell“ = Kino-Look + große Versalien (`textart: wucht`, kurze
  Paare „Jedes Gerät.|*Ein Ziel.*“, `y: 0.30` unter dem Wasserzeichen),
  Schwarzblende in der Mitte, Endkarte 4,5 s mit Logo.
- Satz-Texte (`textart: satz`) können mit `y:` verschoben werden.

## Gesprochene Clips / Unboxing (IMG_1786, 15.12.2026)

- Frontkamera-Aufnahmen sind gespiegelt (Schrift auf Packungen verkehrt):
  im Kontaktbogen prüfen und je Clip `spiegeln: true` setzen.
- Lange Sprechclips: verschriften, Kernsätze als Jump-Cuts aus derselben
  Datei (`von:`/`bis:` an Satzgrenzen aus den Wortzeiten), Ziel 25–30 s.
  Ausgelassen werden Füllsätze, Wiederholungen, Unverständliches und
  Wirkaussagen zu Supplements.
- Ton: `ton_original: true`, `ton_original_lautstaerke: 1.0`,
  `ton_normalisieren: true` (loudnorm −15 LUFS); an jedem Schnitt kurze
  Blende gegen Knacken (automatisch).
- Texte als Wucht-Paare mit den Stichworten des Gesagten, `y: 0.40` (unter
  dem Gesicht, über dem Produkt). Markennamen wie auf der Packung schreiben.
- Großes Unboxing (IMG_1807, 17.12.2026): Hook „Neue Lieferung|*von Prozis*“
  → „Was ist|*drin?*“ mit schnellen Schnitten beim Öffnen („Zack“, „Oha“) →
  Produkte durchnummeriert „01 · Produkt|*Stichwort*|Detail“ (`y: 0.64`,
  Produkte in der Hand bleiben frei) → „Ich bin|*mega gespannt*“ → Endkarte
  3 s. Viele Jump-Cuts aus zwei Dateien; Bildzahl je Clip wird im Skript
  exakt auf die Zeitachse gerundet (sonst läuft das Bild dem Ton davon).
