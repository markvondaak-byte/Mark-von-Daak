# Website „Unlimited You by Tanja Fenske“ – Lifecoaching für Körper, Geist und Seele

Marke: **Unlimited You by Tanja Fenske**. Ansatz: **Tresologie** (drei Ebenen, liegende Acht).
Logo-Dateien und Generator: `marke/logo_bauen.py` → `marke/unlimited-you-*.svg/png`.
Vor dem Start: Markenrecherche „Unlimited You“ (DPMA/EUIPO, Klassen 41/44), Domain und Instagram-Name prüfen.

Eigenständige, statische Website (reines HTML/CSS, kein Build nötig).
Unabhängig von den übrigen Seiten in diesem Repository und **nicht** Teil von
`tools/build_site.py` / markvondaak-coaching.de.

| Datei | Inhalt |
|---|---|
| `index.html` | Startseite: Hero, Wiedererkennen, Ansatz (Körper/Geist/Seele), Themen, Ablauf, Angebote, Über mich, Hinweis Coaching ≠ Therapie, FAQ, Kontaktformular |
| `impressum.html`, `datenschutz.html` | Rechtstexte (Vorlagen mit gelb markierten Platzhaltern) |
| `danke.html`, `404.html` | Nach dem Formular / Fehlerseite |
| `recht.css` | Gestaltung der Unterseiten |
| `fonts/` | Fraunces + Inter, lokal eingebunden (OFL, kein Google Fonts) |
| `img/tanja-portrait.webp` | Porträt von Tanja, groß im Einstieg |
| `img/koerper-geist-seele.webp` | Markenbild „Körper · Geist · Seele“ mit Tanja, bei Über mich |
| `img/plakette.svg`, `favicon.png`, `icon-180.png`, `og.jpg` | Ausschnitte des Logos für Kopfzeile, Browser-Tab, Handy-Startbildschirm, Link-Vorschau |

## Vor der Veröffentlichung ausfüllen

Suchen nach `[` bzw. `PLATZHALTER` zeigt alle Stellen:

- **index.html**
  - „Über mich“: Absatz mit Werdegang und Ausbildungen
- **Bildrechte:** Tanja muss die Rechte am Foto (Fotograf) und am Markenbild
  „Körper · Geist · Seele“ haben (bei KI-Bildern: kommerzielle Nutzung im
  Tarif erlaubt?). Das Tresologie-Zeichen in `marke/` ist eigens neu
  gezeichnet und frei nutzbar.
- **Ansatz:** Erklärung „Tresologie = tres, drei; Triskele“ ist ein Vorschlag –
  von Tanja bestätigen oder durch ihre eigene Deutung ersetzen.
- **Angebote:** Formate, Dauer und Leistungen sind Vorschläge – an Tanjas
  echtes Angebot anpassen. Preise stehen bewusst nicht auf der Seite.
- **impressum.html / datenschutz.html:** Anschrift, Kontakt, USt-IdNr. oder
  Kleinunternehmerhinweis, Hoster, Videodienst, Bundesland.
- Nach Domainwahl: `<link rel="canonical">` und `og:url`/`og:image` ergänzen.

## Veröffentlichen

Ordner einfach bei einem statischen Hoster hochladen, z. B. bei Netlify per
Drag & Drop als **eigenes** Projekt (nicht das Projekt von markvondaak-coaching.de).
Lokal ansehen: `python3 -m http.server` in diesem Ordner, dann
http://localhost:8000.


## Hosting (Netlify)

- Projekt `unlimited-you-tanjafenske` im Netlify-Team `markvondaak-byte` (Konto von Mark),
  Adresse <https://unlimited-you-tanjafenske.netlify.app>. Per Upload veröffentlicht,
  nicht mit GitHub verbunden: nach Änderungen neu hochladen (nur die Website-Dateien,
  ohne `marke/`, `out/`, `README.md`).
- Besucher-Schutz (Team-Login) ist ausgeschaltet, die Seite ist öffentlich.
- **Bis zum Start für Suchmaschinen gesperrt** – zum Start entfernen:
  `<meta name="robots" content="noindex, nofollow">` in `index.html`,
  `X-Robots-Tag` in `netlify.toml`, `Disallow: /` in `robots.txt`.
- Eigene Domain: Tanja registriert sie auf ihren Namen; dann in Netlify unter
  Domain management verbinden.

- Kontaktformular: Web3Forms, Schlüssel `4f7aa407-…` auf tanjafenske@hotmail.de (getestet, Mails kommen an). Von Servern aus (z. B. Cloud-Tests) blockt Web3Forms – nur im echten Browser testen.

- Umsatzsteuer: Tanja ist derzeit Kleinunternehmerin (§ 19 UStG). Bekommt sie eine USt-IdNr. (DE + 9 Ziffern, vom BZSt), den Abschnitt „Umsatzsteuer“ im Impressum ersetzen.
