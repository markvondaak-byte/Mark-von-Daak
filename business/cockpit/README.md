# FitLine-Cockpit – Wellness 4 You Wolfsburg

Das Gegenstück zum Coach-Cockpit (`coaching/coach/`) für den FitLine-Vertrieb:
gleicher Aufbau, gleiche Bedienung, eigene Datenbank. Eine **PWA** ohne
Server: läuft im Browser, lässt sich auf dem Homescreen installieren und
funktioniert nach dem ersten Aufruf offline.

## Bereiche

| Bereich | Inhalt |
|---|---|
| **Cockpit** | Einnahmen und Ausgaben des Monats, Gewinn des Jahres (EÜR), offene Rechnungen, **Steuer-Rücklage** (30 %), Umsatzsteuer des laufenden und fälligen Zeitraums, Einnahmen der letzten 12 Monate, Schnellaktionen (Verkauf, Einnahme, Einkauf, Eigenbedarf, Ausgabe, Fahrt), offene Rechnungen, **Bestseller des Monats**, **Kunden zum Nachfassen** (keine Bestellung seit 30 Tagen), Erinnerung an die Datensicherung |
| **Kunden** | Kundenliste aus allen Verkäufen (Umsatz, letzte Bestellung, Teampartner, offene Beträge, Nachbestell-Nachricht), **verkaufte Produkte** je Jahr mit gegebenem Rabatt, **Eigenbedarf & private Geschenke** (Entnahmen) |
| **Finanzen** | **Buchungen** mit FitLine-Kategorien und Beleg-Foto, **Rechnungen** (Nummern FL-JJJJ-NNN, Druck/PDF mit Pflichtangaben, Listenpreis und Rabatt je Produkt, „Rechnung / Quittung“ bei Sofortzahlung, Storno, Zahlungserinnerung), **EÜR**, **USt-Voranmeldung** (Kz 81, 86, 66, 83, Ist-Versteuerung) |
| **Bibliothek** | **Produktkatalog** aller FitLine-Produkte mit Artikelnummer, Listenpreis, Preis mit Standard-Rabatt und Steuersatz · Links · Steuer-Spickzettel für FitLine |

## Verkauf erfassen

Produkt suchen (Kurznamen wie „acti lemon“, „pc“, „resto“, „heart duo“
funktionieren), antippen – Listenpreis, Steuersatz und Artikelnummer kommen
aus dem Katalog, der Standard-Rabatt (20 %) wird abgezogen. Bei Aktionen den
Rabatt im Verkauf ändern, oder den Endpreis direkt eintippen. „Schon bezahlt“
(bar, PayPal, Überweisung) bucht sofort die Einnahme, getrennt nach 7 % und
19 %. Bis 250 € brutto reicht der Name des Kunden.

## Kategorien

Einnahmen: Produktverkauf 7 % · Produktverkauf 19 % · Veranstaltungstickets ·
Provisionen & Boni von PM · Eigenverbrauch & Geschenke (Entnahme, zum
Einkaufspreis) · Sonstige · USt-Erstattung.
Ausgaben: Wareneinkauf PM · Versand · Proben & Werbematerial · Geschenke an
Geschäftspartner (bis 50 €) · Events & Business Academy · Fahrten · Reise ·
Telefon · Software · Werbung · Fortbildung · GWG · Anlagen · Gebühren ·
Beratung · Büro · Bewirtung · Sonstige · USt-Zahlung.

## Daten

IndexedDB `fitline-cockpit` (Stores `buchungen`, `rechnungen`, `belege`,
`meta`), Beträge in Cent – getrennt vom Coach-Cockpit. Firmendaten, IBAN,
Standard-Rabatt und Nachfass-Frist unter Einstellungen → Firmendaten & Steuer.
Sicherung als JSON unter Einstellungen.

## Pflege

- **Katalog:** `python3 rechnungen/kataloge/fitline_aktualisieren.py` schreibt
  neben `rechnungen/kataloge/fitline.yaml` auch `katalog.json` hier.
- **Gemeinsame Bausteine:** `app.css`, `gemeinsam.js`, `cockpit.css` und die
  Schriften sind Kopien aus `coaching/` – das Cockpit wird bewusst getrennt
  von markvondaak-coaching.de ausgeliefert. Abgleich:
  `python3 business/cockpit/build/sync.py`.
- Nach jeder Änderung `VERSION` in `sw.js` erhöhen.

## Veröffentlichen

Wie alles FitLine-Material wird das Cockpit **nicht** über
markvondaak-coaching.de ausgeliefert (`tools/build_site.py` verhindert das).
Es braucht eine eigene HTTPS-Adresse (für Offline-Betrieb und Homescreen) –
der Ordner `business/cockpit/` ist dafür vollständig eigenständig.

Das Cockpit ist ein Hilfsmittel für Übersicht, EÜR und Voranmeldung – keine
GoBD-zertifizierte Buchhaltung und kein Ersatz für Steuerberatung.
