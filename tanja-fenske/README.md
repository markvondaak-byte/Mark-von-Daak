# Website Tanja Fenske – Lifecoaching für Körper, Geist und Seele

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
| `img/favicon.svg` | Bildmarke (drei Kreise: Körper, Geist, Seele) |

## Vor der Veröffentlichung ausfüllen

Suchen nach `[` bzw. `PLATZHALTER` zeigt alle Stellen:

- **index.html**
  - Telefonnummer (`[TELEFON]`, `tel:+490000000000`, `wa.me/490000000000`)
  - E-Mail (`[E-MAIL]`, `mailto:kontakt@example.de`)
  - Ort (`[ORT]`, zweimal)
  - Web3Forms-Schlüssel (`WEB3FORMS-SCHLUESSEL-VON-TANJA`) – kostenlos auf
    web3forms.com mit Tanjas E-Mail-Adresse anlegen; Anfragen landen dann
    direkt bei ihr
  - Porträtfoto als `img/portrait.webp` (Hochformat 4:5, ca. 960 × 1200 px),
    dann den Kommentar im Abschnitt „Über mich“ befolgen
  - „Über mich“: Absatz mit Werdegang und Ausbildungen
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
