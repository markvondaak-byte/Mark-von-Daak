/* =========================================================================
   FitLine-Cockpit (Wellness 4 You Wolfsburg) — Daten, Kategorien, Rechnungen
   Gleicher Aufbau wie das Coach-Cockpit, aber eigene Datenbank: Personal
   Training und FitLine bleiben getrennt. Alles liegt in IndexedDB auf diesem
   Gerät, kein Server.
   Geldbeträge werden durchgehend in Cent (ganze Zahlen) gespeichert.

   Hinweis: Das Cockpit ist ein Hilfsmittel für die eigene Übersicht und die
   Vorbereitung von EÜR und Umsatzsteuer-Voranmeldung. Es ist keine
   GoBD-zertifizierte Buchhaltungssoftware und ersetzt keine Steuerberatung.
   ========================================================================= */
'use strict';

/* --- Speicher ----------------------------------------------------------- */
const Kasse = {
  db: null,
  STORES: ['buchungen', 'rechnungen', 'belege', 'meta'],

  oeffnen() {
    if (this.db) return Promise.resolve(this.db);
    return new Promise((ok, fehler) => {
      const anfrage = indexedDB.open('fitline-cockpit', 1);
      anfrage.onupgradeneeded = () => {
        const db = anfrage.result;
        ['buchungen', 'rechnungen', 'belege'].forEach((s) => {
          if (!db.objectStoreNames.contains(s)) db.createObjectStore(s, { keyPath: 'id' });
        });
        if (!db.objectStoreNames.contains('meta')) db.createObjectStore('meta', { keyPath: 'schluessel' });
      };
      anfrage.onsuccess = () => { this.db = anfrage.result; ok(this.db); };
      anfrage.onerror = () => fehler(anfrage.error);
    });
  },

  async _tx(store, modus, arbeit) {
    const db = await this.oeffnen();
    return new Promise((ok, fehler) => {
      const tx = db.transaction(store, modus);
      const ergebnis = arbeit(tx.objectStore(store));
      tx.oncomplete = () => ok(ergebnis && 'result' in ergebnis ? ergebnis.result : undefined);
      tx.onerror = () => fehler(tx.error);
    });
  },

  alle(store) { return this._tx(store, 'readonly', (s) => s.getAll()).then((l) => l || []); },
  holen(store, id) { return this._tx(store, 'readonly', (s) => s.get(id)); },
  speichern(store, eintrag) { return this._tx(store, 'readwrite', (s) => s.put(eintrag)); },
  loeschen(store, id) { return this._tx(store, 'readwrite', (s) => s.delete(id)); },
  leeren(store) { return this._tx(store, 'readwrite', (s) => s.clear()); },

  async metaHolen(schluessel, standard) {
    const e = await this.holen('meta', schluessel);
    return e ? e.wert : standard;
  },
  metaSetzen(schluessel, wert) { return this.speichern('meta', { schluessel, wert }); }
};

/* --- Einstellungen (Firmendaten für Rechnungen) ------------------------- */
const STANDARD_FIRMA = {
  name: 'Wellness 4 You Wolfsburg',
  inhaber: 'Mark von Daak',
  strasse: 'Rabenbergstraße 16',
  plzOrt: '38444 Wolfsburg',
  telefon: '0179 4340426',
  email: 'markvondaak@icloud.com',
  web: '',
  steuernummer: '',
  ustId: 'DE319920422',
  bank: '',
  iban: '',                    // bewusst leer: wird unter Einstellungen eingetragen und bleibt auf dem Gerät
  bic: '',
  kleinunternehmer: false,
  ustZeitraum: 'quartal',      // 'monat' | 'quartal'
  zahlungsziel: 7,
  kmSatz: 30,                  // Cent je km
  nummernPraefix: 'FL',        // eigener Nummernkreis, getrennt vom Personal Training (RE-…)
  ruecklageProzent: 30,        // Steuer-Rücklage in % der Brutto-Einnahmen
  standardRabatt: 20,          // Rabatt für Kunden und Teampartner in %
  nachbestellTage: 30          // nach so vielen Tagen ohne Bestellung im Cockpit erinnern
};

const Firma = {
  daten: { ...STANDARD_FIRMA },
  async laden() { this.daten = { ...STANDARD_FIRMA, ...(await Kasse.metaHolen('firma', {})) }; return this.daten; },
  async speichern(neu) { this.daten = { ...this.daten, ...neu }; await Kasse.metaSetzen('firma', this.daten); }
};

/* --- Kategorien --------------------------------------------------------- */
// satz: üblicher USt-Satz; steuer: 'normal' | 'ust-erstattung' | 'ust-zahlung' | 'anlage' | 'bewirtung' | 'fahrt'
const KATEGORIEN = {
  einnahme: [
    { id: 'verkauf7', name: 'Produktverkauf Nahrungsergänzung (7 %)', satz: 7, hilfe: 'FitLine-Produkte, die als Lebensmittel/Nahrungsergänzung deklariert sind (Pulver, Kapseln, Riegel).' },
    { id: 'verkauf19', name: 'Produktverkauf Kosmetik & Zubehör (19 %)', satz: 19, hilfe: 'Kosmetik, Fanshop-Artikel, Zubehör und Fertiggetränke in Dosen.' },
    { id: 'tickets', name: 'Veranstaltungstickets (z. B. Business Academy)', satz: 19 },
    { id: 'provision', name: 'Provisionen & Boni von PM-International', satz: 19, hilfe: 'Gutschriften von PM. Der Steuersatz steht auf der Gutschrift – bei Regelbesteuerung meist 19 %.' },
    { id: 'entnahme', name: 'Eigenverbrauch & Geschenke (Entnahme)', satz: 7, hilfe: 'Ware, die du selbst nutzt oder privat verschenkst, zählt als unentgeltliche Wertabgabe: mit dem Einkaufspreis ansetzen, dazu der Steuersatz der Ware (meist 7 %).' },
    { id: 'sonstige-einnahme', name: 'Sonstige Einnahmen', satz: 19 },
    { id: 'ust-erstattung', name: 'Vom Finanzamt erstattete Umsatzsteuer', satz: 0, steuer: 'ust-erstattung' }
  ],
  ausgabe: [
    { id: 'wareneinkauf', name: 'Wareneinkauf PM-International', satz: 7, hilfe: 'Bestellung bei FitLine/PM. Enthält die Bestellung 7 % und 19 %, für jeden Steuersatz eine eigene Buchung anlegen.' },
    { id: 'versand', name: 'Versand & Porto', satz: 19 },
    { id: 'muster', name: 'Proben, Muster & Werbematerial', satz: 19, hilfe: 'Produktproben zum Testen, Kataloge, Flyer, Aufkleber.' },
    { id: 'geschenke', name: 'Geschenke an Geschäftspartner (bis 50 €)', satz: 19, hilfe: 'Geschäftliche Geschenke bis 50 € netto je Person und Jahr sind abziehbar. Empfänger notieren. Private Geschenke gehören zu „Eigenverbrauch & Geschenke“ bei den Einnahmen.' },
    { id: 'events', name: 'Events, Seminare & Business Academy', satz: 19 },
    { id: 'fahrt', name: 'Fahrten mit dem Privat-Pkw', satz: 0, steuer: 'fahrt', hilfe: 'Betriebliche Fahrten (Auslieferung, Termine, Events): gefahrene Kilometer × Kilometersatz (Standard 0,30 €). Ohne Vorsteuer.' },
    { id: 'reise', name: 'Reisekosten (Bahn, Übernachtung)', satz: 19 },
    { id: 'telefon', name: 'Telefon & Internet', satz: 19 },
    { id: 'software', name: 'Software & Apps', satz: 19 },
    { id: 'werbung', name: 'Werbung & Social Media', satz: 19 },
    { id: 'fortbildung', name: 'Fortbildung & Fachliteratur', satz: 19 },
    { id: 'gwg', name: 'Geringwertige Wirtschaftsgüter (bis 800 € netto)', satz: 19, hilfe: 'Selbstständig nutzbare Geräte bis 800 € netto dürfen sofort voll abgesetzt werden.' },
    { id: 'anlage', name: 'Anschaffung über 800 € netto', satz: 19, steuer: 'anlage', hilfe: 'Wird über die Nutzungsdauer abgeschrieben und zählt hier NICHT direkt als Ausgabe. Die Vorsteuer ist trotzdem sofort abziehbar.' },
    { id: 'gebuehren', name: 'Bank- & PayPal-Gebühren', satz: 0 },
    { id: 'beratung', name: 'Steuer- & Rechtsberatung', satz: 19 },
    { id: 'buero', name: 'Bürobedarf', satz: 19 },
    { id: 'bewirtung', name: 'Bewirtung (70 % abziehbar)', satz: 19, steuer: 'bewirtung', hilfe: 'Geschäftliche Bewirtung: 70 % der Nettokosten sind Betriebsausgabe, die Vorsteuer voll. Beleg mit Anlass und Teilnehmern aufbewahren.' },
    { id: 'sonstige', name: 'Sonstige Betriebsausgaben', satz: 19 },
    { id: 'ust-zahlung', name: 'An das Finanzamt gezahlte Umsatzsteuer', satz: 0, steuer: 'ust-zahlung' }
  ]
};
/** Einnahme-Kategorie eines Produktverkaufs nach Steuersatz. */
const verkaufsKategorie = (satz) => (Number(satz) === 19 ? 'verkauf19' : 'verkauf7');
const kategorie = (art, id) => (KATEGORIEN[art] || []).find((k) => k.id === id) || { id, name: id, satz: 19 };

/* --- Geld --------------------------------------------------------------- */
const euro = (cent, mitZeichen = true) => {
  const t = ((cent || 0) / 100).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return mitZeichen ? `${t} €` : t;
};
const euroKurz = (cent) => Math.round((cent || 0) / 100).toLocaleString('de-DE') + ' €';
/** "1.656,00" | "69" | "69,5" → Cent. */
const leseEuro = (text) => {
  if (text == null) return null;
  let s = String(text).trim().replace(/\s|€/g, '');
  if (s === '') return null;
  if (s.includes(',')) s = s.replace(/\./g, '').replace(',', '.');
  const n = Number(s);
  return Number.isFinite(n) ? Math.round(n * 100) : null;
};
/** Teilt einen Bruttobetrag in Netto und Steuer. */
const aufteilen = (brutto, satz) => {
  const netto = satz ? Math.round(brutto * 100 / (100 + satz)) : brutto;
  return { netto, ust: brutto - netto };
};

/** Normalisiert eine Buchung für Auswertungen. */
function buchungWerte(b) {
  const k = kategorie(b.art, b.kategorie);
  const satz = Firma.daten.kleinunternehmer ? 0 : (b.satz || 0);
  const { netto, ust } = aufteilen(b.brutto, satz);
  return { k, satz, netto, ust, brutto: b.brutto };
}

/* --- Zeiträume ---------------------------------------------------------- */
const monatVon = (datum) => datum.slice(0, 7);
const jahrVon = (datum) => datum.slice(0, 4);
const quartalVon = (datum) => Math.floor((Number(datum.slice(5, 7)) - 1) / 3) + 1;
const MONATE_KURZ = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];
const monatName = (ym) => `${MONATE[Number(ym.slice(5, 7)) - 1]} ${ym.slice(0, 4)}`;

/** USt-Voranmeldungszeiträume eines Jahres: [{id, name, von, bis, faellig}] */
function ustZeitraeume(jahr) {
  const liste = [];
  const p = (n) => String(n).padStart(2, '0');
  const letzter = (j, m) => new Date(j, m, 0).getDate();
  if (Firma.daten.ustZeitraum === 'monat') {
    for (let m = 1; m <= 12; m++) {
      const fm = m === 12 ? 1 : m + 1, fj = m === 12 ? jahr + 1 : jahr;
      liste.push({ id: `${jahr}-${p(m)}`, name: `${MONATE[m - 1]} ${jahr}`, von: `${jahr}-${p(m)}-01`, bis: `${jahr}-${p(m)}-${letzter(jahr, m)}`, faellig: `${fj}-${p(fm)}-10` });
    }
  } else {
    for (let q = 1; q <= 4; q++) {
      const m1 = (q - 1) * 3 + 1, m3 = q * 3;
      const fm = q === 4 ? 1 : m3 + 1, fj = q === 4 ? jahr + 1 : jahr;
      liste.push({ id: `${jahr}-Q${q}`, name: `${q}. Quartal ${jahr}`, von: `${jahr}-${p(m1)}-01`, bis: `${jahr}-${p(m3)}-${letzter(jahr, m3)}`, faellig: `${fj}-${p(fm)}-10` });
    }
  }
  return liste;
}

/** Umsatzsteuer-Voranmeldung für einen Zeitraum (Ist-Versteuerung: nach Zahlungsdatum). */
function ustAuswertung(buchungen, von, bis) {
  const r = { netto19: 0, ust19: 0, netto7: 0, ust7: 0, steuerfrei: 0, vorsteuer: 0 };
  buchungen.filter((b) => b.datum >= von && b.datum <= bis).forEach((b) => {
    const w = buchungWerte(b);
    const s = w.k.steuer;
    if (s === 'ust-erstattung' || s === 'ust-zahlung' || s === 'fahrt') return;
    if (b.art === 'einnahme') {
      if (w.satz === 19) { r.netto19 += w.netto; r.ust19 += w.ust; }
      else if (w.satz === 7) { r.netto7 += w.netto; r.ust7 += w.ust; }
      else r.steuerfrei += w.netto;
    } else {
      r.vorsteuer += w.ust;
    }
  });
  // Kz 81/86 in vollen Euro (Cent fallen weg), Steuer daraus 19 % bzw. 7 %.
  r.kz81 = Math.floor(r.netto19 / 100);
  r.kz86 = Math.floor(r.netto7 / 100);
  r.steuer81 = Math.round(r.kz81 * 19);   // in Cent
  r.steuer86 = Math.round(r.kz86 * 7);
  r.zahllast = r.steuer81 + r.steuer86 - r.vorsteuer;
  return r;
}

/** Einnahmen-Überschuss-Rechnung eines Jahres. */
function euerAuswertung(buchungen, jahr) {
  const liste = buchungen.filter((b) => jahrVon(b.datum) === String(jahr));
  const e = { nettoPflichtig: 0, steuerfrei: 0, ustEingenommen: 0, ustErstattet: 0, proKategorie: {} };
  const a = { proKategorie: {}, vorsteuer: 0, ustGezahlt: 0, anlagen: [], bewirtungNicht: 0, fahrtKm: 0 };
  liste.forEach((b) => {
    const w = buchungWerte(b);
    const s = w.k.steuer;
    if (b.art === 'einnahme') {
      if (s === 'ust-erstattung') { e.ustErstattet += w.brutto; return; }
      if (w.satz) { e.nettoPflichtig += w.netto; e.ustEingenommen += w.ust; } else e.steuerfrei += w.netto;
      e.proKategorie[w.k.id] = (e.proKategorie[w.k.id] || 0) + w.netto;
    } else {
      if (s === 'ust-zahlung') { a.ustGezahlt += w.brutto; return; }
      a.vorsteuer += w.ust;
      if (s === 'anlage') { a.anlagen.push({ text: b.text, datum: b.datum, netto: w.netto }); return; }
      let betrag = w.netto;
      if (s === 'bewirtung') { const abziehbar = Math.round(w.netto * 0.7); a.bewirtungNicht += w.netto - abziehbar; betrag = abziehbar; }
      if (s === 'fahrt') a.fahrtKm += b.km || 0;
      a.proKategorie[w.k.id] = (a.proKategorie[w.k.id] || 0) + betrag;
    }
  });
  const ausgabenKat = Object.values(a.proKategorie).reduce((x, y) => x + y, 0);
  const einnahmenSumme = e.nettoPflichtig + e.steuerfrei + e.ustEingenommen + e.ustErstattet;
  const ausgabenSumme = ausgabenKat + a.vorsteuer + a.ustGezahlt;
  return { e, a, einnahmenSumme, ausgabenSumme, gewinn: einnahmenSumme - ausgabenSumme, anzahl: liste.length };
}

/* --- Steuer-Rücklage ---------------------------------------------------- */
/** Rücklage für eine Einnahme in Cent (Prozentsatz der Brutto-Einnahme). */
const ruecklageFuer = (bruttoCent) => Math.round((bruttoCent || 0) * (Firma.daten.ruecklageProzent || 0) / 100);

/** Stand der Steuer-Rücklage eines Jahres. ueberweisungen: [{id, datum, betrag}] */
function ruecklageStand(buchungen, ueberweisungen, jahr) {
  const j = String(jahr);
  let einnahmen = 0, ust = 0, vorsteuer = 0, ustGezahlt = 0;
  buchungen.filter((b) => jahrVon(b.datum) === j).forEach((b) => {
    const w = buchungWerte(b);
    if (w.k.steuer === 'ust-erstattung') return;
    if (w.k.steuer === 'ust-zahlung') { ustGezahlt += w.brutto; return; }
    if (b.art === 'einnahme') { einnahmen += w.brutto; ust += w.ust; } else vorsteuer += w.ust;
  });
  const soll = ruecklageFuer(einnahmen);
  const zurueckgelegt = ueberweisungen.filter((u) => jahrVon(u.datum) === j).reduce((s, u) => s + u.betrag, 0);
  return { einnahmen, soll, zurueckgelegt, offen: Math.max(0, soll - zurueckgelegt), ustSaldo: ust - vorsteuer, ustGezahlt,
    puffer: soll - Math.max(0, ust - vorsteuer) };
}

/* --- Rechnungen --------------------------------------------------------- */
function rechnungSummen(r) {
  const klein = Firma.daten.kleinunternehmer;
  const proSatz = {};
  let netto = 0, ust = 0, brutto = 0;
  (r.positionen || []).forEach((p) => {
    const menge = p.menge || 0;
    const satz = klein ? 0 : (p.satz || 0);
    let pn, pb;
    if (r.preisArt === 'netto') { pn = Math.round(p.preis * menge); pb = Math.round(pn * (100 + satz) / 100); }
    else { pb = Math.round(p.preis * menge); pn = satz ? Math.round(pb * 100 / (100 + satz)) : pb; }
    proSatz[satz] = proSatz[satz] || { netto: 0, ust: 0 };
    proSatz[satz].netto += pn; proSatz[satz].ust += pb - pn;
    netto += pn; ust += pb - pn; brutto += pb;
  });
  return { netto, ust, brutto, proSatz };
}

async function naechsteRechnungsnummer(jahr) {
  const zaehler = await Kasse.metaHolen('rechnungszaehler', {});
  const n = (zaehler[jahr] || 0) + 1;
  zaehler[jahr] = n;
  await Kasse.metaSetzen('rechnungszaehler', zaehler);
  return `${Firma.daten.nummernPraefix || 'RE'}-${jahr}-${String(n).padStart(3, '0')}`;
}

const STATUS_NAMEN = { offen: 'Offen', bezahlt: 'Bezahlt', storniert: 'Storniert' };
const istUeberfaellig = (r) => r.status === 'offen' && r.faellig && r.faellig < heuteText();

/* --- Katalog ------------------------------------------------------------ */
const Katalog = {
  stand: '', artikel: [],
  async laden() {
    try {
      const d = await fetch('katalog.json').then((r) => r.json());
      this.stand = d.stand; this.artikel = d.artikel || [];
    } catch (e) { console.warn('Katalog nicht geladen', e); }
  },
  /** Suche über Name, Artikelnummer und Kurznamen (z. B. „acti lemon“, „pc“, „resto“). */
  suchen(text, max = 30) {
    const q = String(text || '').toLowerCase().trim();
    if (!q) return [];
    const teile = q.split(/\s+/);
    const passt = (a) => {
      const heu = [a.t, a.nr, a.k, ...(a.a || [])].join(' ').toLowerCase().replace(/-/g, ' ');
      return teile.every((t) => heu.includes(t));
    };
    const exakt = this.artikel.filter((a) => (a.a || []).includes(q.replace(/\s+/g, '-')) || a.k === q.replace(/\s+/g, '-'));
    return [...new Set([...exakt, ...this.artikel.filter(passt)])].slice(0, max);
  }
};

/** Endpreis aus Listenpreis und Rabatt (Cent, kaufmännisch gerundet). */
const rabattPreis = (liste, rabatt) => Math.round((liste || 0) * (100 - (rabatt || 0)) / 100);

/* --- Export ------------------------------------------------------------- */
function csvFeld(v) {
  const s = v == null ? '' : String(v);
  return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

async function buchungenAlsCsv(jahr) {
  const [buchungen, rechnungen] = await Promise.all([Kasse.alle('buchungen'), Kasse.alle('rechnungen')]);
  const rnr = Object.fromEntries(rechnungen.map((r) => [r.id, r.nummer]));
  const kopf = ['Datum', 'Art', 'Kategorie', 'Beschreibung', 'Kunde/Lieferant', 'Brutto', 'USt-Satz', 'Netto', 'USt/Vorsteuer', 'Kilometer', 'Rechnungsnummer', 'Beleg'];
  const zeilen = buchungen.filter((b) => !jahr || jahrVon(b.datum) === String(jahr))
    .sort((a, b) => a.datum.localeCompare(b.datum))
    .map((b) => {
      const w = buchungWerte(b);
      return [b.datum.split('-').reverse().join('.'), b.art === 'einnahme' ? 'Einnahme' : 'Ausgabe', w.k.name, b.text, b.gegenpartei,
        euro(w.brutto, false), `${w.satz} %`, euro(w.netto, false), euro(w.ust, false), b.km || '', rnr[b.rechnungId] || b.belegNr || '', b.belegId ? 'ja' : 'nein'];
    });
  return '﻿' + [kopf, ...zeilen].map((z) => z.map(csvFeld).join(';')).join('\r\n');
}

async function sicherungErstellen() {
  const daten = { format: 'fitline-cockpit', version: 1, erstellt: new Date().toISOString() };
  for (const s of ['buchungen', 'rechnungen', 'meta']) daten[s] = await Kasse.alle(s);
  daten.belege = await Promise.all((await Kasse.alle('belege')).map(async (b) => ({ ...b, blob: undefined, daten: await blobZuDataUrl(b.blob) })));
  return daten;
}

async function sicherungEinlesen(daten) {
  if (!daten || daten.format !== 'fitline-cockpit') throw new Error('Keine FitLine-Cockpit-Sicherung');
  for (const s of ['buchungen', 'rechnungen', 'meta', 'belege']) await Kasse.leeren(s);
  for (const s of ['buchungen', 'rechnungen', 'meta']) for (const e of daten[s] || []) await Kasse.speichern(s, e);
  for (const b of daten.belege || []) {
    const blob = await (await fetch(b.daten)).blob();
    await Kasse.speichern('belege', { id: b.id, name: b.name, typ: b.typ, blob });
  }
  await Firma.laden();
}
