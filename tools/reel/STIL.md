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
