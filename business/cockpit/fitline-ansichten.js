/* =========================================================================
   FitLine-Cockpit — Ansichten: Übersicht, Kunden, Finanzen, Bibliothek
   Gleicher Aufbau wie das Coach-Cockpit (coaching/coach/), angepasst an den
   FitLine-Verkauf von Wellness 4 You Wolfsburg.
   ========================================================================= */
'use strict';

const Cockpit = {
  jahr: new Date().getFullYear(),
  finanzTab: 'buchungen',
  buchungFilter: 'alle',
  kundenTab: 'kunden',
  kundenSuche: '',
  bibTab: 'produkte',
  bibSuche: ''
};

/* --- kleine Helfer ------------------------------------------------------ */
function auswahl(optionen, wert, beiAenderung) {
  const s = el('select', 'eingabe');
  optionen.forEach(([id, name]) => {
    const o = el('option', null, name); o.value = id;
    if (String(id) === String(wert)) o.selected = true;
    s.append(o);
  });
  if (beiAenderung) s.addEventListener('change', () => beiAenderung(s.value));
  return s;
}

function textfeld(wert, platzhalter) {
  const t = el('textarea', 'eingabe');
  t.value = wert || '';
  if (platzhalter) t.placeholder = platzhalter;
  return t;
}

function zeileKnopf(titel, meta, rechts, beiKlick, ikonText, ikonKlasse) {
  const z = el('button', 'zeile'); z.type = 'button';
  if (ikonText != null) z.append(el('div', 'zeile__ikon' + (ikonKlasse ? ' ' + ikonKlasse : ''), ikonText));
  const t = el('div', 'zeile__text');
  t.append(el('div', 'zeile__titel', titel));
  if (meta) (Array.isArray(meta) ? meta : [meta]).forEach((m) => m && t.append(el('div', 'zeile__meta', m)));
  z.append(t);
  if (rechts != null) z.append(typeof rechts === 'string' ? el('div', 'zeile__rechts', rechts) : rechts);
  const pf = el('span', 'zeile__pfeil'); pf.innerHTML = ikon('weiter'); z.append(pf);
  if (beiKlick) z.onclick = beiKlick;
  return z;
}

function oeffnenNeu(url) { window.open(url, '_blank', 'noopener'); }

const datumDe = (d) => d ? d.split('-').reverse().join('.') : '';


/* --- Auswertung der Rechnungen nach Kunden und Produkten ----------------- */
const gueltig = (r) => r.status !== 'storniert';
const kundenSchluessel = (name) => String(name || '').trim().toLowerCase();

/** Kunden aus den Rechnungen: Umsatz, Anzahl, letzte Bestellung, offene Beträge. */
function kundenAuswertung(rechnungen) {
  const kunden = {};
  rechnungen.filter(gueltig).forEach((r) => {
    const key = kundenSchluessel(r.kunde.name);
    if (!key) return;
    const k = kunden[key] = kunden[key] || { name: r.kunde.name, adresse: '', email: '', telefon: '', gruppe: 'kunde', umsatz: 0, offen: 0, anzahl: 0, letzte: '', rechnungen: [] };
    const s = rechnungSummen(r);
    k.umsatz += s.brutto; k.anzahl++;
    if (r.status === 'offen') k.offen += s.brutto;
    if (r.datum > k.letzte) { k.letzte = r.datum; k.name = r.kunde.name; }
    ['adresse', 'email', 'telefon'].forEach((f) => { if (r.kunde[f]) k[f] = r.kunde[f]; });
    if (r.kunde.gruppe) k.gruppe = r.kunde.gruppe;
    k.rechnungen.push(r);
  });
  return Object.values(kunden);
}

/** Verkaufte Produkte in einem Zeitraum (nach Rechnungsdatum). */
function produktAuswertung(rechnungen, von, bis) {
  const p = {};
  rechnungen.filter(gueltig).filter((r) => r.datum >= von && r.datum <= bis).forEach((r) => {
    r.positionen.forEach((pos) => {
      const key = pos.artikelnr || pos.text;
      const x = p[key] = p[key] || { text: pos.text, artikelnr: pos.artikelnr || '', menge: 0, umsatz: 0, rabatt: 0 };
      x.menge += pos.menge || 0;
      x.umsatz += Math.round((pos.preis || 0) * (pos.menge || 0));
      if (pos.listenpreis) x.rabatt += Math.round((pos.listenpreis - pos.preis) * (pos.menge || 0));
    });
  });
  return Object.values(p).sort((a, b) => b.umsatz - a.umsatz);
}

const nachbestellFaellig = (k) => k.letzte && tageZwischen(k.letzte, heuteText()) >= (Firma.daten.nachbestellTage || 30);

/* =========================================================================
   Übersicht (Cockpit)
   ========================================================================= */
async function cockpitZeichnen(inhalt) {
  const [buchungen, rechnungen] = await Promise.all([Kasse.alle('buchungen'), Kasse.alle('rechnungen')]);
  const heute = heuteText();
  const monat = monatVon(heute), jahr = Number(jahrVon(heute));

  let einMonat = 0, ausMonat = 0;
  buchungen.filter((b) => monatVon(b.datum) === monat).forEach((b) => {
    const w = buchungWerte(b);
    if (['ust-erstattung', 'ust-zahlung'].includes(w.k.steuer) || w.k.id === 'entnahme') return;
    if (b.art === 'einnahme') einMonat += w.netto; else ausMonat += w.netto;
  });
  const euer = euerAuswertung(buchungen, jahr);
  const offen = rechnungen.filter((r) => r.status === 'offen');
  const offenSumme = offen.reduce((s, r) => s + rechnungSummen(r).brutto, 0);
  const ueberfaellig = offen.filter(istUeberfaellig);

  const k1 = karte(`${MONATE[Number(monat.slice(5)) - 1]} ${jahr}`, 'euro');
  const werte = el('div', 'werte');
  werte.append(
    wertKachel('Einnahmen netto', euro(einMonat)),
    wertKachel('Ausgaben netto', euro(ausMonat)),
    wertKachel(`Gewinn ${jahr} bisher`, euro(euer.gewinn), null, 'nach EÜR, vor Steuern'),
    wertKachel('Offene Rechnungen', euro(offenSumme), null,
      offen.length ? `${offen.length} offen${ueberfaellig.length ? ` · ${ueberfaellig.length} überfällig` : ''}` : 'alles bezahlt', !ueberfaellig.length));
  k1.append(werte);
  inhalt.append(k1);

  if (Firma.daten.ruecklageProzent) inhalt.append(await ruecklageKarte(buchungen, jahr));

  const schnell = el('div', 'cockpit-aktionen');
  schnell.append(
    knopf('Verkauf erfassen', null, () => rechnungBlatt(null, { bezahlt: true }), 'beleg'),
    knopf('Einnahme', 'knopf--zweit', () => buchungBlatt({ art: 'einnahme' }), 'plus'),
    knopf('Einkauf', 'knopf--zweit', () => buchungBlatt({ art: 'ausgabe', kategorie: 'wareneinkauf' }), 'paket'),
    knopf('Eigenbedarf', 'knopf--zweit', () => buchungBlatt({ art: 'einnahme', kategorie: 'entnahme' }), 'stern'),
    knopf('Ausgabe', 'knopf--zweit', () => buchungBlatt({ art: 'ausgabe', kategorie: 'versand' }), 'minus'),
    knopf('Fahrt', 'knopf--zweit', () => buchungBlatt({ art: 'ausgabe', kategorie: 'fahrt' }), 'auto'));
  inhalt.append(schnell);

  // Umsatzsteuer
  const kU = karte('Umsatzsteuer', 'finanzamt');
  if (Firma.daten.kleinunternehmer) {
    const umsatzJahr = euer.e.nettoPflichtig + euer.e.steuerfrei;
    kU.append(el('p', 'leise', `Kleinunternehmer: keine Umsatzsteuer. Umsatz ${jahr} bisher ${euro(umsatzJahr)} – Grenze im laufenden Jahr 100.000 €, im Vorjahr 25.000 €.`));
  } else {
    const z = ustZeitraeume(jahr).find((x) => heute >= x.von && heute <= x.bis);
    const vorher = ustZeitraeume(jahr).concat(ustZeitraeume(jahr - 1)).filter((x) => x.bis < heute && x.faellig >= heute)[0];
    if (vorher) {
      const r = ustAuswertung(buchungen, vorher.von, vorher.bis);
      kU.append(zeileKnopf(`Voranmeldung ${vorher.name}`, `fällig bis ${datumDe(vorher.faellig)}`, euro(r.zahllast), () => ustBlatt(vorher)));
    }
    if (z) {
      const r = ustAuswertung(buchungen, z.von, z.bis);
      kU.append(zeileKnopf(`${z.name} (läuft)`, 'bisher angefallen', euro(r.zahllast), () => ustBlatt(z)));
    }
  }
  inhalt.append(kU);

  // Umsatz der letzten 12 Monate
  const kD = karte('Einnahmen netto, letzte 12 Monate', 'fortschritt');
  const reihe = [];
  for (let i = 11; i >= 0; i--) {
    const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - i);
    const ym = textAusDatum(d).slice(0, 7);
    const summe = buchungen.filter((b) => b.art === 'einnahme' && monatVon(b.datum) === ym)
      .reduce((s, b) => { const w = buchungWerte(b); return w.k.steuer === 'ust-erstattung' || w.k.id === 'entnahme' ? s : s + w.netto; }, 0);
    reihe.push({ label: MONATE_KURZ[d.getMonth()].slice(0, 1), wert: Math.round(summe / 100) });
  }
  kD.append(saeulendiagramm(reihe, { einheit: '€', label: 'Einnahmen netto je Monat' }));
  inhalt.append(kD);

  // Offene Rechnungen
  if (offen.length) {
    const kR = karte('Offene Rechnungen', 'beleg', offen.length);
    offen.sort((a, b) => (a.faellig || '').localeCompare(b.faellig || '')).slice(0, 5).forEach((r) => {
      const marke = istUeberfaellig(r) ? 'überfällig seit ' + datumDe(r.faellig) : 'fällig ' + datumDe(r.faellig);
      kR.append(zeileKnopf(`${r.nummer} · ${r.kunde.name || 'Ohne Namen'}`, marke, euro(rechnungSummen(r).brutto), () => rechnungDetail(r.id)));
    });
    inhalt.append(kR);
  }

  // Bestseller des Monats
  const top = produktAuswertung(rechnungen, `${monat}-01`, `${monat}-31`).slice(0, 5);
  if (top.length) {
    const kT = karte('Bestseller diesen Monat', 'pokal');
    top.forEach((p) => kT.append(zeileKnopf(p.text, `${zahl(p.menge)} verkauft`, euro(p.umsatz), () => { Cockpit.kundenTab = 'produkte'; ansichtWechseln('kunden'); })));
    inhalt.append(kT);
  }

  // Kunden zum Nachfassen (Nachbestellung)
  const faellig = kundenAuswertung(rechnungen).filter(nachbestellFaellig).sort((a, b) => a.letzte.localeCompare(b.letzte));
  const kK = karte('Kunden zum Nachfassen', 'klienten', faellig.length || null);
  if (faellig.length) {
    kK.append(el('p', 'leise', `Letzte Bestellung vor mehr als ${Firma.daten.nachbestellTage || 30} Tagen – Zeit für eine kurze Nachricht.`));
    faellig.slice(0, 6).forEach((k) => kK.append(zeileKnopf(k.name, `letzte Bestellung ${datumDe(k.letzte)} · vor ${tageZwischen(k.letzte, heute)} Tagen`, euro(k.umsatz), () => kundeBlatt(k.name))));
    if (faellig.length > 6) kK.append(linkKnopf(`Alle ${faellig.length} anzeigen`, () => { Cockpit.kundenTab = 'kunden'; ansichtWechseln('kunden'); }));
  } else {
    kK.append(el('p', 'leise', rechnungen.length ? 'Niemand ist mit einer Nachbestellung überfällig.' : 'Sobald du Verkäufe erfasst, erinnert dich das Cockpit hier an Nachbestellungen.'));
  }
  inhalt.append(kK);

  // Datensicherung
  const letzte = await Kasse.metaHolen('letzteSicherung', null);
  if (buchungen.length + rechnungen.length > 0 && (!letzte || tageZwischen(letzte.slice(0, 10), heute) > 14)) {
    const h = el('div', 'hinweis');
    h.append(el('div', 'hinweis__titel', 'Datensicherung'));
    h.append(el('p', null, letzte ? `Letzte Sicherung am ${datumDe(letzte.slice(0, 10))}. Deine Daten liegen nur auf diesem Gerät – sichere sie regelmäßig.`
      : 'Deine Daten liegen nur auf diesem Gerät. Erstelle jetzt eine Sicherung und speichere sie in deiner Cloud oder per Mail.'));
    const k = knopf('Jetzt sichern', 'knopf--zweit', sicherungHerunterladen, 'download');
    k.style.marginTop = '10px';
    h.append(k);
    inhalt.append(h);
  }
}

/* =========================================================================
   Kunden: Kundenliste, verkaufte Produkte, Eigenverbrauch & Geschenke
   ========================================================================= */
async function kundenBereich(inhalt) {
  inhalt.append(segment([['kunden', 'Kunden'], ['produkte', 'Produkte'], ['entnahmen', 'Eigenbedarf']], Cockpit.kundenTab,
    (id) => { Cockpit.kundenTab = id; zeichnen(); }));
  const abstand = el('div'); abstand.style.height = '12px'; inhalt.append(abstand);
  const [rechnungen, buchungen] = await Promise.all([Kasse.alle('rechnungen'), Kasse.alle('buchungen')]);
  if (Cockpit.kundenTab === 'produkte') return produkteListe(inhalt, rechnungen);
  if (Cockpit.kundenTab === 'entnahmen') return entnahmenListe(inhalt, buchungen);
  return kundenListe(inhalt, rechnungen);
}

function kundenListe(inhalt, rechnungen) {
  const n = knopf('Verkauf erfassen', null, () => rechnungBlatt(null, { bezahlt: true }), 'plus');
  n.style.marginBottom = '12px';
  inhalt.append(n);
  const kunden = kundenAuswertung(rechnungen);
  if (!kunden.length) { inhalt.append(leerzustand('Noch keine Kunden', 'Kunden entstehen automatisch aus deinen Rechnungen und Verkäufen.')); return; }
  const suche = el('div', 'suche');
  suche.innerHTML = ikon('suche');
  const s = eingabe('search', Cockpit.kundenSuche, { platzhalter: `${kunden.length} Kunden durchsuchen` });
  suche.append(s);
  inhalt.append(suche);
  const box = el('div'); box.style.marginTop = '12px';
  inhalt.append(box);
  const liste = () => {
    box.replaceChildren();
    const q = Cockpit.kundenSuche.toLowerCase();
    const treffer = kunden.filter((k) => !q || k.name.toLowerCase().includes(q)).sort((a, b) => b.letzte.localeCompare(a.letzte));
    const k = karte(null);
    treffer.forEach((x) => {
      const meta = [`${x.anzahl} ${x.anzahl === 1 ? 'Bestellung' : 'Bestellungen'}`, `zuletzt ${datumDe(x.letzte)}`,
        x.gruppe === 'teampartner' ? 'Teampartner' : null, x.offen ? `${euro(x.offen)} offen` : null].filter(Boolean).join(' · ');
      k.append(zeileKnopf(x.name, meta, euro(x.umsatz), () => kundeBlatt(x.name), x.name.slice(0, 1).toUpperCase(),
        nachbestellFaellig(x) ? 'bedarf--1' : null));
    });
    if (!treffer.length) k.append(el('p', 'leise', 'Keine Treffer.'));
    box.append(k);
  };
  s.oninput = () => { Cockpit.kundenSuche = s.value; liste(); };
  liste();
  inhalt.append(el('p', 'fusstext', `Markiert: letzte Bestellung vor mehr als ${Firma.daten.nachbestellTage || 30} Tagen.`));
}

async function kundeBlatt(name) {
  const rechnungen = await Kasse.alle('rechnungen');
  const k = kundenAuswertung(rechnungen).find((x) => kundenSchluessel(x.name) === kundenSchluessel(name));
  if (!k) return;
  blattOeffnen(k.name, (inhalt, schliessen) => {
    const werte = el('div', 'werte');
    werte.append(wertKachel('Umsatz gesamt', euro(k.umsatz)), wertKachel('Bestellungen', String(k.anzahl), null, `zuletzt ${datumDe(k.letzte)}`));
    inhalt.append(werte);
    if (k.adresse) inhalt.append(el('div', 'leise vorformatiert', k.adresse));
    const reihe = el('div', 'reihe'); reihe.style.margin = '12px 0';
    reihe.append(knopf('Neuer Verkauf', null, () => { schliessen(); rechnungBlatt(null, { bezahlt: true, kunde: { name: k.name, adresse: k.adresse, email: k.email, gruppe: k.gruppe } }); }, 'plus'));
    if (k.email) reihe.append(knopf('E-Mail', 'knopf--zweit', () => oeffnenNeu(`mailto:${k.email}`), 'senden'));
    inhalt.append(reihe);
    inhalt.append(knopf('Nachbestell-Nachricht', 'knopf--zweit', () => teilen(
      `Hallo ${k.name.split(' ')[0]},\n\nwie kommst du mit deinen FitLine-Produkten zurecht? Wenn du nachbestellen möchtest, sag mir einfach Bescheid – ich kümmere mich darum.\n\nLiebe Grüße\nMark`, 'Nachbestellung'), 'senden'));
    inhalt.append(abschnitt('Bestellungen'));
    const kk = karte();
    k.rechnungen.sort((a, b) => b.datum.localeCompare(a.datum)).forEach((r) => {
      const pos = r.positionen.map((p) => `${zahl(p.menge)}× ${p.text.replace(/^FitLine /, '')}`).join(', ');
      kk.append(zeileKnopf(`${r.nummer} · ${datumDe(r.datum)}`, [pos, istUeberfaellig(r) ? 'Überfällig' : STATUS_NAMEN[r.status]], euro(rechnungSummen(r).brutto),
        () => { schliessen(); rechnungDetail(r.id); }));
    });
    inhalt.append(kk);
  }, { beimSchliessen: zeichnen });
}

function produkteListe(inhalt, rechnungen) {
  const von = `${Cockpit.jahr}-01-01`, bis = `${Cockpit.jahr}-12-31`;
  const jahre = new Set([new Date().getFullYear(), Cockpit.jahr]);
  rechnungen.forEach((r) => jahre.add(Number(jahrVon(r.datum))));
  const jahrWahl = auswahl([...jahre].sort((a, b) => b - a).map((j) => [j, String(j)]), Cockpit.jahr, (v) => { Cockpit.jahr = Number(v); zeichnen(); });
  jahrWahl.classList.add('cockpit-jahr'); jahrWahl.setAttribute('aria-label', 'Jahr');
  const kopf = el('div', 'cockpit-kopfzeile'); kopf.append(jahrWahl); inhalt.append(kopf);
  const liste = produktAuswertung(rechnungen, von, bis);
  if (!liste.length) { inhalt.append(leerzustand('Noch keine Verkäufe', `Für ${Cockpit.jahr} sind noch keine Produkte verkauft.`)); return; }
  const werte = el('div', 'werte werte--3');
  werte.append(wertKachel('Stück', zahl(liste.reduce((s, p) => s + p.menge, 0))), wertKachel('Umsatz', euroKurz(liste.reduce((s, p) => s + p.umsatz, 0))),
    wertKachel('Rabatt gegeben', euroKurz(liste.reduce((s, p) => s + p.rabatt, 0))));
  werte.style.marginBottom = '12px';
  inhalt.append(werte);
  const k = karte(`Verkaufte Produkte ${Cockpit.jahr}`, 'paket');
  liste.forEach((p) => k.append(zeileKnopf(p.text, [p.artikelnr && `Art.-Nr. ${p.artikelnr}`, `${zahl(p.menge)} Stück · Ø ${euro(Math.round(p.umsatz / (p.menge || 1)))}`].filter(Boolean).join(' · '), euro(p.umsatz))));
  inhalt.append(k);
  inhalt.append(el('p', 'fusstext', 'Beträge brutto nach Rabatt, ohne stornierte Rechnungen.'));
}

function entnahmenListe(inhalt, buchungen) {
  const n = knopf('Eigenverbrauch oder Geschenk erfassen', null, () => buchungBlatt({ art: 'einnahme', kategorie: 'entnahme' }), 'plus');
  n.style.marginBottom = '12px';
  inhalt.append(n);
  const liste = buchungen.filter((b) => b.kategorie === 'entnahme').sort((a, b) => b.datum.localeCompare(a.datum));
  const h = el('div', 'hinweis');
  h.append(el('div', 'hinweis__titel', 'Warum das wichtig ist'));
  h.append(el('p', null, 'Ware aus dem Betrieb, die du selbst nutzt oder privat verschenkst, musst du als Entnahme versteuern – mit dem Einkaufspreis und dem Steuersatz der Ware. Geschenke an Geschäftspartner bis 50 € sind dagegen eine Betriebsausgabe (Ausgabe → „Geschenke an Geschäftspartner“).'));
  inhalt.append(h);
  if (!liste.length) { inhalt.append(leerzustand('Noch nichts erfasst', 'Eigenverbrauch und private Geschenke hier eintragen.')); return; }
  const summe = liste.filter((b) => jahrVon(b.datum) === String(Cockpit.jahr)).reduce((s, b) => s + b.brutto, 0);
  inhalt.append(abschnitt(`${Cockpit.jahr}: ${euro(summe)} (Einkaufspreise)`));
  const k = karte();
  liste.forEach((b) => k.append(zeileKnopf(b.text, [datumMittel(b.datum), b.gegenpartei].filter(Boolean).join(' · '), euro(b.brutto), () => buchungBlatt(b), '★')));
  inhalt.append(k);
}

/* =========================================================================
   Finanzen
   ========================================================================= */
async function finanzenZeichnen(inhalt) {
  const buchungen = await Kasse.alle('buchungen');
  const rechnungen = await Kasse.alle('rechnungen');
  const jahre = new Set([new Date().getFullYear(), Cockpit.jahr]);
  buchungen.forEach((b) => jahre.add(Number(jahrVon(b.datum))));
  rechnungen.forEach((r) => jahre.add(Number(jahrVon(r.datum))));

  const kopf = el('div', 'cockpit-kopfzeile');
  kopf.append(segment([['buchungen', 'Buchungen'], ['rechnungen', 'Rechnungen'], ['euer', 'EÜR'], ['ust', 'USt']],
    Cockpit.finanzTab, (id) => { Cockpit.finanzTab = id; zeichnen(); }));
  const jahrWahl = auswahl([...jahre].sort((a, b) => b - a).map((j) => [j, String(j)]), Cockpit.jahr,
    (v) => { Cockpit.jahr = Number(v); zeichnen(); });
  jahrWahl.classList.add('cockpit-jahr');
  jahrWahl.setAttribute('aria-label', 'Jahr');
  kopf.append(jahrWahl);
  inhalt.append(kopf);

  if (Cockpit.finanzTab === 'buchungen') buchungenListe(inhalt, buchungen, rechnungen);
  if (Cockpit.finanzTab === 'rechnungen') rechnungenListe(inhalt, rechnungen);
  if (Cockpit.finanzTab === 'euer') euerAnsicht(inhalt, buchungen);
  if (Cockpit.finanzTab === 'ust') ustAnsicht(inhalt, buchungen);

  const f = el('p', 'fusstext');
  f.textContent = 'Das Cockpit hilft dir bei Übersicht, EÜR und Umsatzsteuer-Voranmeldung. Es ist keine GoBD-zertifizierte Buchhaltung und ersetzt keine Steuerberatung. Bewahre alle Originalbelege auf (Buchungsbelege 8 Jahre, Bücher und Aufzeichnungen 10 Jahre).';
  inhalt.append(f);
}

/* --- Buchungen ---------------------------------------------------------- */
function buchungenListe(inhalt, buchungen, rechnungen) {
  const reihe = el('div', 'reihe');
  reihe.append(knopf('Einnahme', null, () => buchungBlatt({ art: 'einnahme' }), 'plus'),
    knopf('Ausgabe', 'knopf--zweit', () => buchungBlatt({ art: 'ausgabe' }), 'minus'));
  reihe.style.marginBottom = '12px';
  inhalt.append(reihe);
  inhalt.append(segment([['alle', 'Alle'], ['einnahme', 'Einnahmen'], ['ausgabe', 'Ausgaben']], Cockpit.buchungFilter,
    (id) => { Cockpit.buchungFilter = id; zeichnen(); }));

  const liste = buchungen.filter((b) => jahrVon(b.datum) === String(Cockpit.jahr))
    .filter((b) => Cockpit.buchungFilter === 'alle' || b.art === Cockpit.buchungFilter)
    .sort((a, b) => b.datum.localeCompare(a.datum) || (b.erstellt || '').localeCompare(a.erstellt || ''));
  if (!liste.length) {
    inhalt.append(leerzustand('Noch keine Buchungen', `Für ${Cockpit.jahr} ist noch nichts erfasst. Bezahlte Rechnungen landen automatisch hier.`));
    return;
  }
  const rnr = Object.fromEntries(rechnungen.map((r) => [r.id, r.nummer]));
  const monate = {};
  liste.forEach((b) => { (monate[monatVon(b.datum)] = monate[monatVon(b.datum)] || []).push(b); });
  Object.keys(monate).sort().reverse().forEach((ym) => {
    const ein = monate[ym].filter((b) => b.art === 'einnahme').reduce((s, b) => s + b.brutto, 0);
    const aus = monate[ym].filter((b) => b.art === 'ausgabe').reduce((s, b) => s + b.brutto, 0);
    inhalt.append(abschnitt(`${monatName(ym)} · +${euroKurz(ein)} / −${euroKurz(aus)}`));
    const k = karte();
    monate[ym].forEach((b) => {
      const w = buchungWerte(b);
      const meta = [datumMittel(b.datum), w.k.name, b.gegenpartei, rnr[b.rechnungId], b.belegId ? '📎 Beleg' : null].filter(Boolean).join(' · ');
      k.append(zeileKnopf(b.text || w.k.name, meta, (b.art === 'einnahme' ? '+' : '−') + euro(b.brutto),
        () => buchungBlatt(b), b.art === 'einnahme' ? '+' : '−', b.art === 'einnahme' ? 'buchung--ein' : 'buchung--aus'));
    });
    inhalt.append(k);
  });
}

async function buchungBlatt(vorlage) {
  const neu = !vorlage.id;
  const b = { id: neueId(), art: 'ausgabe', datum: heuteText(), kategorie: '', text: '', gegenpartei: '', brutto: 0, satz: 19, ...vorlage };
  if (!b.kategorie) b.kategorie = b.art === 'einnahme' ? 'verkauf7' : 'wareneinkauf';
  if (neu && vorlage.satz == null) b.satz = kategorie(b.art, b.kategorie).satz;
  const alle = await Kasse.alle('buchungen');
  const partner = [...new Set(alle.map((x) => x.gegenpartei).filter(Boolean))];
  let beleg = b.belegId ? await Kasse.holen('belege', b.belegId) : null;
  let neuerBeleg = null, belegEntfernt = false;

  blattOeffnen(neu ? (b.art === 'einnahme' ? 'Neue Einnahme' : 'Neue Ausgabe') : 'Buchung bearbeiten', (inhalt, schliessen, blatt) => {
    const form = el('div');
    inhalt.append(form);

    const bauen = () => {
      form.replaceChildren();
      const k = kategorie(b.art, b.kategorie);
      form.append(segment([['einnahme', 'Einnahme'], ['ausgabe', 'Ausgabe']], b.art, (id) => {
        if (id === b.art) return;
        b.art = id; b.kategorie = id === 'einnahme' ? 'verkauf7' : 'wareneinkauf'; b.satz = kategorie(b.art, b.kategorie).satz; bauen();
      }));
      if (b.rechnungId) form.append(el('p', 'leise', 'Diese Einnahme stammt aus einer bezahlten Rechnung.'));

      const dat = eingabe('date', b.datum); dat.onchange = () => { b.datum = dat.value; };
      form.append(feld(b.kategorie === 'entnahme' ? 'Datum der Entnahme' : 'Datum der Zahlung', dat, b.kategorie === 'entnahme' ? null : 'Bei der EÜR zählt der Tag, an dem das Geld geflossen ist.'));

      form.append(feld('Kategorie', auswahl(KATEGORIEN[b.art].map((x) => [x.id, x.name]), b.kategorie, (v) => {
        b.kategorie = v; b.satz = kategorie(b.art, v).satz; bauen();
      }), k.hilfe));

      const text = eingabe('text', b.text, { platzhalter: b.art === 'einnahme' ? 'z. B. 2x Activize, Lisa Muster' : 'z. B. Bestellung FitLine Nov.' });
      text.oninput = () => { b.text = text.value; };
      form.append(feld('Beschreibung', text));

      const gp = eingabe('text', b.gegenpartei, { platzhalter: b.art === 'einnahme' ? 'Kunde' : 'z. B. PM-International' });
      const dl = el('datalist'); dl.id = 'dl-' + neueId();
      partner.forEach((p) => { const o = el('option'); o.value = p; dl.append(o); });
      gp.setAttribute('list', dl.id);
      gp.oninput = () => { b.gegenpartei = gp.value; };
      form.append(feld(b.kategorie === 'entnahme' ? 'Für wen (z. B. selbst, Mama, Geschenk an …)' : b.art === 'einnahme' ? 'Kunde' : 'Lieferant', gp), dl);

      const vorschau = el('div', 'feld__hilfe');
      const vorschauRechnen = () => {
        const w = buchungWerte(b);
        vorschau.textContent = w.satz ? `Netto ${euro(w.netto)} · ${b.art === 'einnahme' ? 'USt' : 'Vorsteuer'} ${euro(w.ust)} (${w.satz} %)` : 'ohne Umsatzsteuer';
      };

      if (k.steuer === 'fahrt') {
        const km = eingabe('number', b.km || '', { platzhalter: 'km', modus: 'decimal', schritt: '0.1' });
        const satzKm = Firma.daten.kmSatz || 30;
        const rechnen = () => { b.km = leseZahl(km.value) || 0; b.brutto = Math.round(b.km * satzKm); b.satz = 0; vorschau.textContent = `${zahl(b.km, 1)} km × ${euro(satzKm)} = ${euro(b.brutto)}`; };
        km.oninput = rechnen;
        form.append(feld('Gefahrene Kilometer (hin und zurück)', km), vorschau);
        rechnen();
      } else {
        const betrag = eingabe('text', b.brutto ? euro(b.brutto, false) : '', { platzhalter: '0,00', modus: 'decimal' });
        betrag.oninput = () => { b.brutto = leseEuro(betrag.value) || 0; vorschauRechnen(); };
        form.append(feld(b.kategorie === 'entnahme' ? 'Einkaufspreis brutto in €' : 'Betrag brutto in €', betrag));
        if (!Firma.daten.kleinunternehmer && !k.steuer) {
          form.append(feld('Umsatzsteuer-Satz', auswahl([[19, '19 %'], [7, '7 %'], [0, '0 % / ohne']], b.satz, (v) => { b.satz = Number(v); vorschauRechnen(); })));
        }
        form.append(vorschau);
        vorschauRechnen();
      }

      // Beleg
      const belegBox = el('div', 'feld');
      belegBox.append(el('div', 'feld__label', 'Beleg'));
      const aktuell = neuerBeleg || (!belegEntfernt && beleg);
      if (aktuell) {
        const r = el('div', 'reihe');
        r.append(knopf('Beleg ansehen', 'knopf--zweit knopf--klein', () => oeffnenNeu(URL.createObjectURL(aktuell.blob)), 'beleg'),
          knopf('Entfernen', 'knopf--gefahr knopf--klein', () => { if (neuerBeleg) neuerBeleg = null; else belegEntfernt = true; bauen(); }));
        belegBox.append(r);
      } else {
        const datei = el('input'); datei.type = 'file'; datei.accept = 'image/*,application/pdf'; datei.className = 'versteckt';
        datei.onchange = async () => {
          const d = datei.files[0]; if (!d) return;
          let blob = d;
          if (d.type.startsWith('image/') && d.size > 1500000) { try { blob = await fotoVerkleinern(d, 2200); } catch (e) { /* Original behalten */ } }
          neuerBeleg = { id: neueId(), name: d.name, typ: blob.type || d.type, blob };
          bauen();
        };
        belegBox.append(datei, knopf('Foto oder PDF hinzufügen', 'knopf--zweit', () => datei.click(), 'kamera'));
      }
      belegBox.append(el('div', 'feld__hilfe', 'Den Originalbeleg trotzdem aufbewahren.'));
      form.append(belegBox);

      if (!neu) form.append(knopf('Buchung löschen', 'knopf--gefahr', async () => {
        if (b.rechnungId) { toast('Erst die Rechnung wieder auf „offen“ setzen'); return; }
        if (!confirm('Diese Buchung wirklich löschen?')) return;
        await Kasse.loeschen('buchungen', b.id);
        if (b.belegId) await Kasse.loeschen('belege', b.belegId);
        schliessen(); toast('Buchung gelöscht');
      }, 'muell'));
    };
    bauen();

    blattFuss(blatt, knopf('Speichern', null, async () => {
      if (!b.datum) { toast('Bitte ein Datum wählen'); return; }
      if (!b.brutto) { toast(kategorie(b.art, b.kategorie).steuer === 'fahrt' ? 'Bitte Kilometer eintragen' : 'Bitte einen Betrag eintragen'); return; }
      if (neuerBeleg) { if (b.belegId) await Kasse.loeschen('belege', b.belegId); await Kasse.speichern('belege', neuerBeleg); b.belegId = neuerBeleg.id; }
      else if (belegEntfernt && b.belegId) { await Kasse.loeschen('belege', b.belegId); delete b.belegId; }
      if (!b.text) b.text = kategorie(b.art, b.kategorie).name;
      b.erstellt = b.erstellt || new Date().toISOString();
      b.geaendert = new Date().toISOString();
      await Kasse.speichern('buchungen', b);
      schliessen();
      const zuruecklegen = b.art === 'einnahme' && !kategorie(b.art, b.kategorie).steuer && b.kategorie !== 'entnahme' ? ruecklageFuer(b.brutto) : 0;
      toast(zuruecklegen ? `Gespeichert · ${Firma.daten.ruecklageProzent} % zurücklegen: ${euro(zuruecklegen)}` : 'Gespeichert');
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}


/* --- Rechnungen --------------------------------------------------------- */
function rechnungenListe(inhalt, rechnungen) {
  const n = knopf('Verkauf erfassen', null, () => rechnungBlatt(null, { bezahlt: true }), 'plus');
  n.style.marginBottom = '12px';
  inhalt.append(n);
  const liste = rechnungen.filter((r) => jahrVon(r.datum) === String(Cockpit.jahr)).sort((a, b) => b.nummer.localeCompare(a.nummer));
  if (!liste.length) { inhalt.append(leerzustand('Noch keine Rechnungen', `Für ${Cockpit.jahr} gibt es noch keine Rechnung.`)); return; }
  const summe = (status) => liste.filter((r) => r.status === status).reduce((s, r) => s + rechnungSummen(r).brutto, 0);
  const werte = el('div', 'werte');
  werte.append(wertKachel('Bezahlt', euro(summe('bezahlt'))), wertKachel('Offen', euro(summe('offen'))));
  werte.style.marginBottom = '12px';
  inhalt.append(werte);
  const k = karte();
  liste.forEach((r) => {
    const t = el('div', 'zeile__rechts', euro(rechnungSummen(r).brutto));
    const status = istUeberfaellig(r) ? 'Überfällig' : STATUS_NAMEN[r.status];
    k.append(zeileKnopf(`${r.nummer} · ${r.kunde.name || 'Ohne Namen'}`, `${datumDe(r.datum)} · ${status}`, t, () => rechnungDetail(r.id),
      r.status === 'bezahlt' ? '✓' : r.status === 'storniert' ? '×' : '€', `rechnung--${istUeberfaellig(r) ? 'ueber' : r.status}`));
  });
  inhalt.append(k);
}


/* --- Verkauf / Rechnung mit FitLine-Katalog ------------------------------ */
const ZAHLARTEN = [['PayPal', 'PayPal'], ['bar', 'Bar'], ['Überweisung', 'Überweisung']];
const GRUPPEN = [['kunde', 'Kunde'], ['teampartner', 'Teampartner']];
const rabattText = (r) => (r.kunde.gruppe === 'teampartner' ? 'Teampartner-Rabatt' : 'Kundenrabatt');

async function rechnungBlatt(id, vorlage = {}) {
  const vorhanden = id ? await Kasse.holen('rechnungen', id) : null;
  const heute = heuteText();
  const r = vorhanden ? JSON.parse(JSON.stringify(vorhanden)) : {
    id: neueId(), nummer: '', datum: heute, leistungVon: heute, leistungBis: '', status: 'offen', preisArt: 'brutto',
    kunde: { name: '', adresse: '', email: '', gruppe: 'kunde', ...(vorlage.kunde || {}) }, positionen: [],
    rabatt: Firma.daten.standardRabatt ?? 20, zahlungsziel: Firma.daten.zahlungsziel || 7, notiz: ''
  };
  let sofort = !vorhanden && !!vorlage.bezahlt;
  let zahlart = 'PayPal', bezahltAm = heute;
  const kunden = kundenAuswertung(await Kasse.alle('rechnungen'));

  blattOeffnen(vorhanden ? `Rechnung ${r.nummer} bearbeiten` : (sofort ? 'Verkauf erfassen' : 'Neue Rechnung'), (inhalt, schliessen, blatt) => {
    const form = el('div');
    inhalt.append(form);
    const summeBox = el('div', 'rechnung-summe');
    const summeRechnen = () => {
      const s = rechnungSummen(r);
      const ersparnis = r.positionen.reduce((x, p) => x + (p.listenpreis ? Math.round((p.listenpreis - p.preis) * p.menge) : 0), 0);
      summeBox.replaceChildren();
      if (ersparnis > 0) summeBox.append(el('div', null, `Rabatt ${euro(ersparnis)}`));
      if (!Firma.daten.kleinunternehmer) summeBox.append(el('div', null, `darin USt ${euro(s.ust)}`));
      summeBox.append(el('b', null, `Gesamt ${euro(s.brutto)}`));
    };

    const position = (a) => {
      const liste = a.p;
      return { text: a.t, artikelnr: a.nr || '', menge: 1, listenpreis: liste, rabatt: liste ? r.rabatt : 0,
        preis: liste ? rabattPreis(liste, r.rabatt) : 0, satz: a.u };
    };

    const bauen = () => {
      form.replaceChildren();
      /* Kunde */
      form.append(abschnitt('Kunde'));
      const name = eingabe('text', r.kunde.name, { platzhalter: 'Name' });
      const dl = el('datalist'); dl.id = 'dl-' + neueId();
      kunden.forEach((k) => { const o = el('option'); o.value = k.name; dl.append(o); });
      name.setAttribute('list', dl.id);
      name.oninput = () => {
        r.kunde.name = name.value;
        const bekannt = kunden.find((k) => kundenSchluessel(k.name) === kundenSchluessel(name.value));
        if (bekannt && !r.kunde.adresse && (bekannt.adresse || bekannt.gruppe !== r.kunde.gruppe)) {
          r.kunde.adresse = bekannt.adresse; r.kunde.email = bekannt.email; r.kunde.gruppe = bekannt.gruppe; bauen();
        }
      };
      form.append(feld('Name', name), dl);
      form.append(segment(GRUPPEN, r.kunde.gruppe || 'kunde', (id2) => { r.kunde.gruppe = id2; }));
      const adresse = textfeld(r.kunde.adresse, 'Straße Nr.\nPLZ Ort'); adresse.oninput = () => { r.kunde.adresse = adresse.value; };
      form.append(feld('Anschrift', adresse, 'Erst ab 250 € brutto Pflicht (Kleinbetragsrechnung).'));

      /* Produkte */
      form.append(abschnitt('Produkte'));
      const suchBox = el('div', 'suche'); suchBox.innerHTML = ikon('suche');
      const suche = eingabe('search', '', { platzhalter: 'Produkt suchen, z. B. acti lemon, pc, resto' });
      suchBox.append(suche);
      const treffer = el('div', 'katalog-treffer');
      suche.oninput = () => {
        treffer.replaceChildren();
        Katalog.suchen(suche.value, 8).forEach((a) => {
          const z = zeileKnopf(a.t, [a.nr && `Art.-Nr. ${a.nr}`, `${a.u} %`].filter(Boolean).join(' · '),
            a.p == null ? 'Preis eintragen' : `${euro(rabattPreis(a.p, r.rabatt))}`, () => {
              r.positionen.push(position(a)); bauen(); toast(`${a.t.replace(/^FitLine /, '')} hinzugefügt`);
            });
          treffer.append(z);
        });
        if (suche.value.trim() && !treffer.children.length) treffer.append(el('p', 'leise', 'Nichts gefunden – unten eine freie Position anlegen und Steuersatz wählen.'));
      };
      form.append(suchBox, treffer);

      const rab = eingabe('text', zahl(r.rabatt, r.rabatt % 1 ? 1 : 0), { modus: 'decimal' });
      rab.onchange = () => {
        r.rabatt = Math.max(0, Math.min(100, leseZahl(rab.value) || 0));
        r.positionen.forEach((p) => { if (p.listenpreis) { p.rabatt = r.rabatt; p.preis = rabattPreis(p.listenpreis, r.rabatt); } });
        bauen();
      };
      form.append(feld('Rabatt in % (auf Listenpreise)', rab, `Standard ${Firma.daten.standardRabatt ?? 20} %. Bei Aktionen einfach ändern – gilt für alle Produkte mit Listenpreis.`));

      if (!r.positionen.length) form.append(el('p', 'leise', 'Noch keine Produkte – oben suchen und antippen.'));
      r.positionen.forEach((p, i) => {
        const box = el('div', 'position');
        const t = eingabe('text', p.text, { platzhalter: 'Produkt / Leistung' }); t.oninput = () => { p.text = t.value; };
        const m = eingabe('text', zahl(p.menge, p.menge % 1 ? 2 : 0), { modus: 'decimal' }); m.oninput = () => { p.menge = leseZahl(m.value) || 0; summeRechnen(); };
        const info = el('div', 'feld__hilfe');
        const infoText = () => { info.textContent = p.listenpreis ? `Listenpreis ${euro(p.listenpreis)}${p.rabatt ? ` · ${zahl(p.rabatt, p.rabatt % 1 ? 1 : 0)} % Rabatt` : ''}` + (p.artikelnr ? ` · Art.-Nr. ${p.artikelnr}` : '') : (p.artikelnr ? `Art.-Nr. ${p.artikelnr}` : ''); };
        const pr = eingabe('text', p.preis ? euro(p.preis, false) : '', { platzhalter: '0,00', modus: 'decimal' });
        pr.oninput = () => {
          p.preis = leseEuro(pr.value) || 0;
          p.rabatt = p.listenpreis ? Math.max(0, Math.round((1 - p.preis / p.listenpreis) * 1000) / 10) : 0;
          infoText(); summeRechnen();
        };
        const zeile = el('div', 'position__werte');
        zeile.append(feld('Menge', m), feld('Endpreis je Stück €', pr));
        if (!Firma.daten.kleinunternehmer) zeile.append(feld('USt', auswahl([[7, '7 %'], [19, '19 %'], [0, '0 %']], p.satz, (v) => { p.satz = Number(v); summeRechnen(); })));
        infoText();
        box.append(feld(`Position ${i + 1}`, t), zeile, info);
        box.append(linkKnopf('Position entfernen', () => { r.positionen.splice(i, 1); bauen(); }));
        form.append(box);
      });
      form.append(knopf('Freie Position', 'knopf--zweit', () => { r.positionen.push({ text: '', menge: 1, preis: 0, satz: 7, rabatt: 0 }); bauen(); }, 'plus'));
      summeRechnen();
      form.append(summeBox);

      /* Datum und Zahlung */
      form.append(abschnitt('Datum & Zahlung'));
      const dat = eingabe('date', r.datum); dat.onchange = () => { r.datum = dat.value; };
      const lief = eingabe('date', r.leistungVon); lief.onchange = () => { r.leistungVon = lief.value; };
      const zr = el('div', 'reihe'); zr.append(feld('Rechnungsdatum', dat), feld('Lieferdatum', lief));
      form.append(zr);
      if (!vorhanden) {
        form.append(segment([['ja', 'Schon bezahlt'], ['nein', 'Noch offen']], sofort ? 'ja' : 'nein', (v) => { sofort = v === 'ja'; bauen(); }));
        if (sofort) {
          const bd = eingabe('date', bezahltAm); bd.onchange = () => { bezahltAm = bd.value; };
          const zw = el('div', 'reihe');
          zw.append(feld('Bezahlt per', auswahl(ZAHLARTEN, zahlart, (v) => { zahlart = v; })), feld('am', bd));
          form.append(zw, el('p', 'leise', 'Die Rechnung bekommt den Vermerk „Betrag dankend erhalten“ und wird sofort als Einnahme gebucht.'));
        }
      }
      if (vorhanden || !sofort) {
        const ziel = eingabe('number', r.zahlungsziel, { modus: 'numeric' }); ziel.oninput = () => { r.zahlungsziel = Number(ziel.value) || 0; };
        form.append(feld('Zahlungsziel in Tagen', ziel));
        if (!Firma.daten.iban) form.append(el('p', 'leise', '⚠️ Noch keine Bankverbindung hinterlegt: Einstellungen → Firmendaten.'));
      }
      const notiz = textfeld(r.notiz, 'optional'); notiz.oninput = () => { r.notiz = notiz.value; };
      form.append(feld('Hinweis auf der Rechnung', notiz));
    };
    if (vorlage.artikel && !r.positionen.length) r.positionen.push(position(vorlage.artikel));
    bauen();

    blattFuss(blatt, knopf('Speichern', null, async () => {
      if (!r.kunde.name.trim()) { toast('Bitte den Kunden eintragen'); return; }
      r.positionen = r.positionen.filter((p) => p.text.trim() || p.preis);
      if (!r.positionen.length || !rechnungSummen(r).brutto) { toast('Bitte mindestens ein Produkt mit Preis'); return; }
      if (r.positionen.some((p) => !p.preis)) { toast('Bei einer Position fehlt der Preis'); return; }
      if (rechnungSummen(r).brutto > 25000 && !r.kunde.adresse.trim() &&
        !confirm('Über 250 € muss die Anschrift des Kunden auf die Rechnung. Trotzdem ohne Anschrift speichern?')) return;
      if (!r.nummer) r.nummer = await naechsteRechnungsnummer(jahrVon(r.datum));
      r.faellig = tageVerschieben(r.datum, r.zahlungsziel || 0);
      r.erstellt = r.erstellt || new Date().toISOString();
      r.geaendert = new Date().toISOString();
      await Kasse.speichern('rechnungen', r);
      if (sofort) await bezahltBuchen(r, bezahltAm, zahlart);
      schliessen();
      toast(sofort && Firma.daten.ruecklageProzent ? `${r.nummer} gespeichert · ${Firma.daten.ruecklageProzent} % zurücklegen: ${euro(ruecklageFuer(rechnungSummen(r).brutto))}` : `Rechnung ${r.nummer} gespeichert`);
      rechnungDetail(r.id);
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}

/** Bucht eine Rechnung als bezahlt: je Steuersatz eine Einnahme, damit die Umsatzsteuer stimmt. */
async function bezahltBuchen(r, datum, zahlart) {
  const s = rechnungSummen(r);
  const ids = [];
  for (const satz of Object.keys(s.proSatz).map(Number)) {
    const teil = s.proSatz[satz];
    const b = { id: neueId(), art: 'einnahme', datum, kategorie: verkaufsKategorie(satz), text: `Rechnung ${r.nummer}`, gegenpartei: r.kunde.name,
      brutto: teil.netto + teil.ust, satz, rechnungId: r.id, erstellt: new Date().toISOString() };
    await Kasse.speichern('buchungen', b); ids.push(b.id);
  }
  r.status = 'bezahlt'; r.bezahltAm = datum; r.zahlart = zahlart; r.buchungId = ids[0]; r.buchungIds = ids;
  await Kasse.speichern('rechnungen', r);
}

async function rechnungDetail(id) {
  const r = await Kasse.holen('rechnungen', id);
  if (!r) return;
  const s = rechnungSummen(r);
  blattOeffnen(`Rechnung ${r.nummer}`, (inhalt, schliessen) => {
    const k = karte();
    k.append(el('div', 'zeile__titel', r.kunde.name + (r.kunde.gruppe === 'teampartner' ? ' · Teampartner' : '')));
    if (r.kunde.adresse) k.append(el('div', 'leise vorformatiert', r.kunde.adresse));
    const werte = el('div', 'werte');
    werte.style.marginTop = '12px';
    werte.append(wertKachel('Gesamt', euro(s.brutto)), wertKachel('Status', istUeberfaellig(r) ? 'Überfällig' : STATUS_NAMEN[r.status], null,
      r.status === 'bezahlt' ? `am ${datumDe(r.bezahltAm)}${r.zahlart ? ' · ' + r.zahlart : ''}` : r.status === 'offen' ? `fällig ${datumDe(r.faellig)}` : null));
    k.append(werte);
    r.positionen.forEach((p) => k.append(el('div', 'leise', `${zahl(p.menge, p.menge % 1 ? 2 : 0)} × ${p.text} · ${euro(p.preis)}${p.listenpreis && p.rabatt ? ` (−${zahl(p.rabatt, p.rabatt % 1 ? 1 : 0)} %)` : ''}`)));
    inhalt.append(k);

    inhalt.append(knopf('Als PDF speichern / drucken', null, () => rechnungDrucken(r), 'drucker'));
    if (r.status === 'offen') {
      inhalt.append(knopf('Als bezahlt markieren', 'knopf--zweit', () => bezahltBlatt(r, schliessen), 'haken'));
      inhalt.append(knopf('Bearbeiten', 'knopf--zweit', () => { schliessen(); rechnungBlatt(r.id); }, 'liste'));
      inhalt.append(knopf('Zahlungserinnerung senden', 'knopf--zweit', () => teilen(
        `Hallo ${r.kunde.name.split(' ')[0]},\n\nkurze Erinnerung: Die Rechnung ${r.nummer} vom ${datumDe(r.datum)} über ${euro(s.brutto)} ist seit ${datumDe(r.faellig)} fällig. ` +
        `Bitte überweise den Betrag an ${Firma.daten.inhaber}${Firma.daten.iban ? `, IBAN ${Firma.daten.iban}` : ''}, Verwendungszweck ${r.nummer} – oder per PayPal.\n\nDanke dir!\nMark`, 'Zahlungserinnerung'), 'senden'));
      inhalt.append(knopf('Stornieren', 'knopf--gefahr', async () => {
        if (!confirm(`Rechnung ${r.nummer} stornieren? Sie bleibt mit Vermerk „storniert“ erhalten – die Nummer wird nicht neu vergeben.`)) return;
        r.status = 'storniert'; r.storniertAm = heuteText();
        await Kasse.speichern('rechnungen', r); schliessen(); toast('Rechnung storniert');
      }, 'muell'));
    }
    if (r.status === 'bezahlt') {
      inhalt.append(knopf('Nochmal verkaufen', 'knopf--zweit', () => {
        schliessen();
        rechnungBlatt(null, { bezahlt: true, kunde: { name: r.kunde.name, adresse: r.kunde.adresse, email: r.kunde.email, gruppe: r.kunde.gruppe } });
      }, 'plus'));
      inhalt.append(knopf('Zahlung zurücknehmen', 'knopf--zweit', async () => {
        if (!confirm('Rechnung wieder auf „offen“ setzen? Die zugehörigen Einnahmen werden gelöscht.')) return;
        for (const bid of (r.buchungIds || [r.buchungId]).filter(Boolean)) await Kasse.loeschen('buchungen', bid);
        r.status = 'offen'; delete r.buchungId; delete r.buchungIds; delete r.bezahltAm; delete r.zahlart;
        await Kasse.speichern('rechnungen', r); schliessen(); toast('Wieder offen');
      }, 'tauschen'));
    }
    if (r.status === 'storniert') inhalt.append(el('p', 'leise', `Storniert am ${datumDe(r.storniertAm)}. War die Rechnung schon bezahlt, die Rückzahlung als Ausgabe buchen bzw. mit der Steuerberatung abstimmen.`));
  }, { beimSchliessen: zeichnen });
}

function bezahltBlatt(r, vorherSchliessen) {
  blattOeffnen('Zahlung erfassen', (inhalt, schliessen, blatt) => {
    let datum = heuteText(), zahlart = 'PayPal';
    const d = eingabe('date', datum); d.onchange = () => { datum = d.value; };
    inhalt.append(feld('Bezahlt am', d, 'Datum des Zahlungseingangs – danach richtet sich die Umsatzsteuer.'));
    inhalt.append(feld('Bezahlt per', auswahl(ZAHLARTEN, zahlart, (v) => { zahlart = v; })));
    inhalt.append(el('p', 'leise', `Es wird eine Einnahme über ${euro(rechnungSummen(r).brutto)} gebucht – getrennt nach 7 % und 19 %.`));
    blattFuss(blatt, knopf('Bezahlt', null, async () => {
      await bezahltBuchen(r, datum, zahlart);
      schliessen(); vorherSchliessen();
      toast(Firma.daten.ruecklageProzent ? `Bezahlt gebucht · ${Firma.daten.ruecklageProzent} % zurücklegen: ${euro(ruecklageFuer(rechnungSummen(r).brutto))}` : 'Als bezahlt gebucht');
    }, 'haken'));
  });
}

function rechnungDrucken(r) {
  const f = Firma.daten, s = rechnungSummen(r);
  const druck = el('div', 'druck');
  druck.id = 'druck';
  const seite = el('div', 'druck__seite');
  const kopf = el('div', 'druck__kopf');
  const marke = el('div', 'druck__marke');
  const mt = el('div'); mt.append(el('b', null, (f.name || '').toUpperCase()), el('span', null, `INHABER ${(f.inhaber || '').toUpperCase()}`));
  marke.append(mt);
  const absender = el('div', 'druck__absender');
  [f.name, f.strasse, f.plzOrt, f.telefon, f.email].filter(Boolean).forEach((z) => absender.append(el('div', null, z)));
  kopf.append(marke, absender);
  seite.append(kopf);

  seite.append(el('div', 'druck__ruecksende', `${f.name} · ${f.strasse} · ${f.plzOrt}`));
  const empf = el('div', 'druck__empfaenger');
  empf.append(el('div', null, r.kunde.name));
  (r.kunde.adresse || '').split('\n').forEach((z) => z.trim() && empf.append(el('div', null, z)));
  seite.append(empf);

  const meta = el('div', 'druck__meta');
  [['Rechnungsnummer', r.nummer], ['Rechnungsdatum', datumDe(r.datum)], ['Lieferdatum', datumDe(r.leistungVon || r.datum)]]
    .forEach(([a, b]) => { const z = el('div'); z.append(el('span', null, a), el('b', null, b)); meta.append(z); });
  seite.append(meta);
  seite.append(el('h1', null, r.status === 'storniert' ? `Rechnung ${r.nummer} – STORNIERT` : r.status === 'bezahlt' ? 'Rechnung / Quittung' : 'Rechnung'));

  const tab = el('table', 'druck__tabelle');
  const klein = f.kleinunternehmer;
  const kopfZeile = el('tr');
  ['Pos.', 'Artikel', 'Menge', 'Einzelpreis', ...(klein ? [] : ['USt']), 'Betrag'].forEach((t) => kopfZeile.append(el('th', null, t)));
  tab.append(kopfZeile);
  let ersparnis = 0;
  r.positionen.forEach((p, i) => {
    const z = el('tr');
    const text = el('td', null, p.text);
    const zusatz = [p.artikelnr && `Art.-Nr. ${p.artikelnr}`, p.listenpreis && p.rabatt ? `Listenpreis ${euro(p.listenpreis)}, abzgl. ${zahl(p.rabatt, p.rabatt % 1 ? 1 : 0)} % ${rabattText(r)}` : null].filter(Boolean).join(' · ');
    if (zusatz) text.append(el('div', 'druck__zusatz', zusatz));
    if (p.listenpreis) ersparnis += Math.round((p.listenpreis - p.preis) * p.menge);
    z.append(el('td', null, String(i + 1)), text);
    [zahl(p.menge, p.menge % 1 ? 2 : 0), euro(p.preis), ...(klein ? [] : [`${p.satz} %`]), euro(Math.round(p.preis * p.menge))].forEach((t) => z.append(el('td', null, t)));
    tab.append(z);
  });
  seite.append(tab);

  const summen = el('div', 'druck__summen');
  const zeile = (a, b, fett) => { const z = el('div', fett ? 'druck__gesamt' : null); z.append(el('span', null, a), el('span', null, b)); summen.append(z); };
  if (klein) zeile('Gesamtbetrag', euro(s.brutto), true);
  else {
    zeile('Summe netto', euro(s.netto));
    Object.keys(s.proSatz).filter((x) => Number(x)).forEach((satz) => zeile(`zzgl. ${satz} % Umsatzsteuer auf ${euro(s.proSatz[satz].netto)}`, euro(s.proSatz[satz].ust)));
    zeile('Gesamtbetrag', euro(s.brutto), true);
  }
  seite.append(summen);

  const text = el('div', 'druck__text');
  if (klein) text.append(el('p', null, 'Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.'));
  if (ersparnis > 0 && r.status !== 'storniert') text.append(el('p', null, `Du sparst mit dieser Bestellung ${euro(ersparnis)}.`));
  if (r.status === 'bezahlt') text.append(el('p', null, `Betrag dankend erhalten am ${datumDe(r.bezahltAm)}${r.zahlart ? ` per ${r.zahlart}` : ''}.`));
  else if (r.status === 'offen') text.append(el('p', null, `Bitte überweise den Gesamtbetrag bis zum ${datumDe(r.faellig)} unter Angabe der Rechnungsnummer ${r.nummer}.`));
  if (r.notiz) text.append(el('p', null, r.notiz));
  text.append(el('p', null, 'Vielen Dank für deine Bestellung!'));
  seite.append(text);

  const fuss = el('div', 'druck__fuss');
  const sp1 = el('div'); [f.name, `Inhaber: ${f.inhaber}`, f.strasse, f.plzOrt].forEach((z) => sp1.append(el('div', null, z)));
  const sp2 = el('div'); [f.telefon && `Tel. ${f.telefon}`, f.email, f.web].filter(Boolean).forEach((z) => sp2.append(el('div', null, z)));
  const sp3 = el('div'); [f.steuernummer && `Steuernummer: ${f.steuernummer}`, f.ustId && `USt-IdNr.: ${f.ustId}`].filter(Boolean).forEach((z) => sp3.append(el('div', null, z)));
  const sp4 = el('div'); [f.bank, f.iban && `IBAN: ${f.iban}`, f.bic && `BIC: ${f.bic}`].filter(Boolean).forEach((z) => sp4.append(el('div', null, z)));
  fuss.append(sp1, sp2, sp3, sp4);
  seite.append(fuss);
  druck.append(seite);
  drucken(druck, `Rechnung ${r.nummer} ${r.kunde.name}`);
}

/* =========================================================================
   Bibliothek
   ========================================================================= */
const LINKS = [
  ['FitLine-Shop', 'Produkte und Preise (Deutschland)', 'https://www.fitline.com/de/de-de/products'],
  ['PM-International', 'Unternehmensseite', 'https://www.pm-international.com/de/'],
  ['PayPal', 'Zahlungseingänge prüfen', 'https://www.paypal.com/de/signin'],
  ['ELSTER', 'Umsatzsteuer-Voranmeldung und Steuererklärung', 'https://www.elster.de/eportal/start'],
  ['Coach-Cockpit', 'Personal Training (eigene Finanzen)', 'https://markvondaak-coaching.de/coaching/coach/']
];

const WISSEN = [
  ['Rechnungen für FitLine-Verkäufe', [
    'Bis 250 € brutto reicht eine Kleinbetragsrechnung: Name und Anschrift des Kunden sind dann nicht Pflicht – der Name schadet aber nicht.',
    'Über 250 €: vollständige Anschrift des Kunden, Lieferdatum, Entgelt je Steuersatz und Steuerbetrag.',
    'Privatkunden müssen keine Rechnung bekommen – für deine Buchhaltung zählt aber jeder Verkauf. Das Cockpit erfasst darum jeden Verkauf als Rechnung bzw. Quittung.',
    'Eigener Nummernkreis FL-JJJJ-NNN, getrennt vom Personal Training (RE-…). Beides zusammen ist ein Unternehmen – die Nummern dürfen sich nur nicht doppeln.'
  ]],
  ['Steuersätze', [
    'Nahrungsergänzung (Pulver, Kapseln, Riegel): 7 %. Kosmetik, Fanshop, Zubehör und Fertiggetränke in Dosen: 19 %. Veranstaltungstickets: 19 %.',
    'Der Katalog im Cockpit enthält den Steuersatz, den FitLine selbst angibt.',
    'Rabatte senken den Preis und damit auch die Umsatzsteuer – gerechnet wird immer mit dem tatsächlich gezahlten Betrag.'
  ]],
  ['Eigenverbrauch, Geschenke, Provisionen', [
    'Ware für dich selbst oder als privates Geschenk: Entnahme zum Einkaufspreis mit dem Steuersatz der Ware (Kunden → Eigenverbrauch).',
    'Geschenke an Geschäftspartner bis 50 € netto je Person und Jahr: Betriebsausgabe, Empfänger notieren.',
    'Provisionen und Boni von PM-International sind Betriebseinnahmen. Den Steuersatz übernimmst du aus der Gutschrift.',
    'Wareneinkauf bei PM: Vorsteuer abziehbar – Bestellungen mit 7 % und 19 % getrennt buchen.'
  ]],
  ['Umsatzsteuer-Voranmeldung', [
    'Abgabe und Zahlung bis zum 10. des Folgemonats bzw. nach Quartalsende, mit Dauerfristverlängerung einen Monat später.',
    'Bei der Ist-Versteuerung zählt das Datum des Zahlungseingangs.',
    'Personal Training und FitLine gehören in dieselbe Voranmeldung: die Werte beider Cockpits zusammenzählen.'
  ]],
  ['Aufbewahren', [
    'Rechnungen, Quittungen, Kontoauszüge und PayPal-Belege 8 Jahre, Bücher und Aufzeichnungen 10 Jahre.',
    'Die Daten im Cockpit liegen nur auf diesem Gerät: regelmäßig sichern (Einstellungen → Datensicherung).'
  ]]
];

async function bibliothekZeichnen(inhalt) {
  inhalt.append(segment([['produkte', 'Produkte'], ['links', 'Links'], ['wissen', 'Wissen']], Cockpit.bibTab, (id) => { Cockpit.bibTab = id; zeichnen(); }));
  const abstand = el('div'); abstand.style.height = '12px'; inhalt.append(abstand);

  if (Cockpit.bibTab === 'produkte') {
    if (!Katalog.artikel.length) { inhalt.append(leerzustand('Nicht geladen', 'Der Produktkatalog konnte nicht geladen werden.')); return; }
    const suche = el('div', 'suche');
    suche.innerHTML = ikon('suche');
    const s = eingabe('search', Cockpit.bibSuche, { platzhalter: `${Katalog.artikel.length} Produkte durchsuchen` });
    suche.append(s);
    inhalt.append(suche);
    const box = el('div'); box.style.marginTop = '12px';
    inhalt.append(box);
    const rab = Firma.daten.standardRabatt ?? 20;
    const liste = () => {
      box.replaceChildren();
      const treffer = Cockpit.bibSuche.trim() ? Katalog.suchen(Cockpit.bibSuche, 200) : Katalog.artikel;
      const k = karte(null);
      treffer.slice(0, 200).forEach((a) => {
        const rechts = a.p == null ? 'Preis frei' : `${euro(a.p)}`;
        k.append(zeileKnopf(a.t, [a.nr && `Art.-Nr. ${a.nr}`, `${a.u} % USt`, a.p != null && rab ? `mit ${rab} %: ${euro(rabattPreis(a.p, rab))}` : null].filter(Boolean).join(' · '), rechts,
          () => rechnungBlatt(null, { bezahlt: true, artikel: a })));
      });
      if (!treffer.length) k.append(el('p', 'leise', 'Keine Treffer.'));
      box.append(k);
    };
    s.oninput = () => { Cockpit.bibSuche = s.value; liste(); };
    liste();
    inhalt.append(el('p', 'fusstext', `Endkundenpreise laut FitLine-Shop, Stand ${datumDe(Katalog.stand)}. Antippen startet einen neuen Verkauf.`));
  }

  if (Cockpit.bibTab === 'links') {
    const k = karte('Wichtige Links', 'weiter');
    LINKS.forEach(([t, m, url]) => k.append(zeileKnopf(t, m, null, () => oeffnenNeu(url))));
    inhalt.append(k);
  }

  if (Cockpit.bibTab === 'wissen') {
    WISSEN.forEach(([titel, punkte]) => {
      const k = karte(titel, 'finanzamt');
      const ul = el('ul', 'wissen');
      punkte.forEach((p) => ul.append(el('li', null, p)));
      k.append(ul);
      inhalt.append(k);
    });
    inhalt.append(el('p', 'fusstext', 'Stand Dezember 2026, ohne Gewähr. Steuerregeln ändern sich – im Zweifel die Steuerberatung oder das Finanzamt fragen.'));
  }
}

/** Zeigt ein Druckelement allein an und öffnet den Druckdialog. */
function drucken(element, titel) {
  document.getElementById('druck')?.remove();
  document.body.append(element);
  document.body.classList.add('druckmodus');
  const alterTitel = document.title;
  document.title = titel;
  const aufraeumen = () => { document.body.classList.remove('druckmodus'); element.remove(); document.title = alterTitel; window.removeEventListener('afterprint', aufraeumen); };
  window.addEventListener('afterprint', aufraeumen);
  const bild = element.querySelector('img');
  const los = () => setTimeout(() => window.print(), 50);
  if (bild && !bild.complete) { bild.onload = los; bild.onerror = los; } else los();
}


/* --- EÜR ---------------------------------------------------------------- */
function euerAnsicht(inhalt, buchungen) {
  const r = euerAuswertung(buchungen, Cockpit.jahr);
  const werte = el('div', 'werte werte--3');
  werte.append(wertKachel('Einnahmen', euroKurz(r.einnahmenSumme)), wertKachel('Ausgaben', euroKurz(r.ausgabenSumme)), wertKachel('Gewinn', euroKurz(r.gewinn)));
  werte.style.marginBottom = '12px';
  inhalt.append(werte);

  const tabelle = (titel, zeilen, summeText, summe) => {
    const k = karte(titel);
    const t = el('div', 'euer');
    zeilen.filter(([, w]) => w).forEach(([a, w, leise]) => { const z = el('div', leise ? 'euer__zeile euer__zeile--leise' : 'euer__zeile'); z.append(el('span', null, a), el('span', null, euro(w))); t.append(z); });
    if (!zeilen.some(([, w]) => w)) t.append(el('p', 'leise', 'Keine Buchungen.'));
    const s = el('div', 'euer__zeile euer__summe'); s.append(el('span', null, summeText), el('span', null, euro(summe))); t.append(s);
    k.append(t);
    return k;
  };

  inhalt.append(tabelle('Betriebseinnahmen', [
    ['Umsatzsteuerpflichtige Einnahmen (netto)', r.e.nettoPflichtig],
    ...KATEGORIEN.einnahme.filter((k) => !k.steuer).map((k) => [`davon ${k.name}`, r.e.proKategorie[k.id], true]),
    ['Umsatzsteuerfreie / nicht steuerbare Einnahmen', r.e.steuerfrei],
    ['Vereinnahmte Umsatzsteuer', r.e.ustEingenommen],
    ['Vom Finanzamt erstattete Umsatzsteuer', r.e.ustErstattet]
  ], 'Summe Betriebseinnahmen', r.einnahmenSumme));

  inhalt.append(tabelle('Betriebsausgaben', [
    ...KATEGORIEN.ausgabe.filter((k) => !['anlage', 'ust-zahlung'].includes(k.steuer)).map((k) => [k.steuer === 'fahrt' && r.a.fahrtKm ? `${k.name} (${zahl(r.a.fahrtKm, 0)} km)` : k.name, r.a.proKategorie[k.id]]),
    ['Gezahlte Vorsteuer', r.a.vorsteuer],
    ['An das Finanzamt gezahlte Umsatzsteuer', r.a.ustGezahlt]
  ], 'Summe Betriebsausgaben', r.ausgabenSumme));

  if (r.a.anlagen.length || r.a.bewirtungNicht) {
    const h = el('div', 'hinweis');
    h.append(el('div', 'hinweis__titel', 'Gesondert mit der Steuerberatung klären'));
    r.a.anlagen.forEach((a) => h.append(el('p', null, `Anschaffung ${datumDe(a.datum)}: ${a.text} – ${euro(a.netto)} netto (Abschreibung, nicht als Ausgabe gezählt).`)));
    if (r.a.bewirtungNicht) h.append(el('p', null, `Nicht abziehbarer Bewirtungsanteil (30 %): ${euro(r.a.bewirtungNicht)}.`));
    inhalt.append(h);
  }

  const k = karte('Export', 'download');
  k.append(el('p', 'leise', 'Für Steuerberatung oder ELSTER: alle Buchungen des Jahres als Tabelle (CSV, öffnet in Excel und Numbers) und die EÜR-Übersicht als PDF.'));
  const reihe = el('div', 'reihe'); reihe.style.marginTop = '10px';
  reihe.append(knopf('Buchungen (CSV)', 'knopf--zweit', async () => {
    const csv = await buchungenAlsCsv(Cockpit.jahr);
    dateiLaden(new File([csv], `Buchungen-${Cockpit.jahr}.csv`, { type: 'text/csv' }));
  }, 'download'), knopf('EÜR als PDF', 'knopf--zweit', () => euerDrucken(r), 'drucker'));
  k.append(reihe);
  inhalt.append(k);
}

function euerDrucken(r) {
  const druck = el('div', 'druck'); druck.id = 'druck';
  const seite = el('div', 'druck__seite');
  seite.append(el('h1', null, `Einnahmen-Überschuss-Rechnung ${Cockpit.jahr}`));
  seite.append(el('p', null, `${Firma.daten.name} · ${Firma.daten.strasse}, ${Firma.daten.plzOrt}${Firma.daten.steuernummer ? ' · Steuernummer ' + Firma.daten.steuernummer : ''}`));
  const block = (titel, zeilen, summeText, summe) => {
    seite.append(el('h2', null, titel));
    const t = el('table', 'druck__tabelle druck__tabelle--euer');
    zeilen.filter(([, w]) => w).forEach(([a, w]) => { const z = el('tr'); z.append(el('td', null, a), el('td', null, euro(w))); t.append(z); });
    const z = el('tr', 'druck__summenzeile'); z.append(el('td', null, summeText), el('td', null, euro(summe))); t.append(z);
    seite.append(t);
  };
  block('Betriebseinnahmen', [['Umsatzsteuerpflichtige Einnahmen (netto)', r.e.nettoPflichtig], ['Umsatzsteuerfreie Einnahmen', r.e.steuerfrei],
    ['Vereinnahmte Umsatzsteuer', r.e.ustEingenommen], ['Vom Finanzamt erstattete Umsatzsteuer', r.e.ustErstattet]], 'Summe Betriebseinnahmen', r.einnahmenSumme);
  block('Betriebsausgaben', [...KATEGORIEN.ausgabe.filter((k) => !['anlage', 'ust-zahlung'].includes(k.steuer)).map((k) => [k.name, r.a.proKategorie[k.id]]),
    ['Gezahlte Vorsteuer', r.a.vorsteuer], ['An das Finanzamt gezahlte Umsatzsteuer', r.a.ustGezahlt]], 'Summe Betriebsausgaben', r.ausgabenSumme);
  seite.append(el('h2', null, `Gewinn: ${euro(r.gewinn)}`));
  if (r.a.anlagen.length) seite.append(el('p', null, `Nicht enthalten: Anschaffungen über 800 € netto (${r.a.anlagen.map((a) => `${a.text} ${euro(a.netto)}`).join(', ')}) – Abschreibung gesondert ermitteln.`));
  seite.append(el('p', 'druck__klein', `Erstellt am ${datumDe(heuteText())} mit dem FitLine-Cockpit. Vorbereitende Übersicht, keine amtliche Anlage EÜR.`));
  druck.append(seite);
  drucken(druck, `EÜR ${Cockpit.jahr}`);
}

/* --- Umsatzsteuer ------------------------------------------------------- */
function ustAnsicht(inhalt, buchungen) {
  if (Firma.daten.kleinunternehmer) {
    inhalt.append(leerzustand('Kleinunternehmer', 'Du bist in den Einstellungen als Kleinunternehmer eingetragen – dann gibt es keine Umsatzsteuer-Voranmeldungen.'));
    return;
  }
  const k = karte(`Voranmeldungen ${Cockpit.jahr} (${Firma.daten.ustZeitraum === 'monat' ? 'monatlich' : 'vierteljährlich'})`, 'finanzamt');
  const heute = heuteText();
  ustZeitraeume(Cockpit.jahr).forEach((z) => {
    const r = ustAuswertung(buchungen, z.von, z.bis);
    const laeuft = heute >= z.von && heute <= z.bis;
    const zukunft = heute < z.von;
    k.append(zeileKnopf(z.name, zukunft ? 'noch nicht begonnen' : laeuft ? 'läuft noch' : `fällig bis ${datumDe(z.faellig)}`,
      zukunft ? '–' : euro(r.zahllast), zukunft ? null : () => ustBlatt(z)));
  });
  inhalt.append(k);
  const h = el('div', 'hinweis');
  h.append(el('div', 'hinweis__titel', 'So funktioniert’s'));
  h.append(el('p', null, 'Gerechnet wird nach vereinnahmten Entgelten (Ist-Versteuerung): Es zählt das Zahlungsdatum. Die Voranmeldung gibst du bis zum 10. des Folgemonats bei ELSTER ab – mit Dauerfristverlängerung einen Monat später.'));
  inhalt.append(h);
}

async function ustBlatt(z) {
  const buchungen = await Kasse.alle('buchungen');
  const r = ustAuswertung(buchungen, z.von, z.bis);
  blattOeffnen(`USt-Voranmeldung ${z.name}`, (inhalt, schliessen) => {
    inhalt.append(el('p', 'leise', `Zeitraum ${datumDe(z.von)} – ${datumDe(z.bis)} · Abgabe und Zahlung bis ${datumDe(z.faellig)}`));
    const k = karte('Werte für ELSTER');
    const t = el('div', 'euer');
    const zeile = (kz, text, wert, istGeld = true) => { const e = el('div', 'euer__zeile'); e.append(el('span', null, `${kz ? 'Kz ' + kz + ' · ' : ''}${text}`), el('span', null, istGeld ? euro(wert) : wert)); t.append(e); };
    zeile('81', 'Umsätze 19 % (volle Euro)', zahl(r.kz81) + ' €', false);
    zeile('', 'Steuer darauf', r.steuer81);
    if (r.kz86) { zeile('86', 'Umsätze 7 % (volle Euro)', zahl(r.kz86) + ' €', false); zeile('', 'Steuer darauf', r.steuer86); }
    zeile('66', 'Vorsteuer', r.vorsteuer);
    const s = el('div', 'euer__zeile euer__summe'); s.append(el('span', null, r.zahllast >= 0 ? 'Kz 83 · Zahllast' : 'Kz 83 · Erstattung'), el('span', null, euro(r.zahllast))); t.append(s);
    k.append(t);
    inhalt.append(k);
    if (r.steuerfrei) inhalt.append(el('p', 'leise', `Außerdem steuerfreie Einnahmen: ${euro(r.steuerfrei)} – die Kennzahl dafür hängt von der Art ab, bitte prüfen.`));
    inhalt.append(knopf('ELSTER öffnen', null, () => oeffnenNeu('https://www.elster.de/eportal/start'), 'weiter'));
    if (r.zahllast) inhalt.append(knopf(r.zahllast > 0 ? 'Zahlung ans Finanzamt buchen' : 'Erstattung vom Finanzamt buchen', 'knopf--zweit', () => {
      schliessen();
      buchungBlatt(r.zahllast > 0
        ? { art: 'ausgabe', kategorie: 'ust-zahlung', satz: 0, brutto: r.zahllast, text: `USt-Vorauszahlung ${z.name}`, gegenpartei: 'Finanzamt', datum: heuteText() }
        : { art: 'einnahme', kategorie: 'ust-erstattung', satz: 0, brutto: -r.zahllast, text: `USt-Erstattung ${z.name}`, gegenpartei: 'Finanzamt', datum: heuteText() });
    }, 'plus'));
    inhalt.append(el('p', 'fusstext', 'Bitte vor dem Absenden prüfen. Die Kennzahlen gelten für den üblichen Fall (Leistungen im Inland an Privat- und Firmenkunden); Sonderfälle mit der Steuerberatung klären.'));
  }, { beimSchliessen: zeichnen });
}


/* =========================================================================
   Einstellungen: Firmendaten und Datensicherung
   ========================================================================= */
function cockpitEinstellungen(inhalt) {
  inhalt.append(abschnitt('Cockpit'));
  inhalt.append(knopf('Firmendaten & Steuer', 'knopf--zweit', firmaBlatt, 'zahnrad'));
  inhalt.append(knopf('Datensicherung herunterladen', 'knopf--zweit', sicherungHerunterladen, 'download'));
  const datei = el('input'); datei.type = 'file'; datei.accept = 'application/json,.json'; datei.className = 'versteckt';
  datei.onchange = async () => {
    const d = datei.files[0]; datei.value = ''; if (!d) return;
    try {
      const daten = JSON.parse(await d.text());
      if (!confirm('Sicherung einlesen? Die aktuellen Cockpit-Daten auf diesem Gerät werden dabei ersetzt.')) return;
      await sicherungEinlesen(daten);
      toast('Sicherung eingelesen'); zeichnen();
    } catch (e) { alert('Diese Datei ist keine Cockpit-Sicherung.'); }
  };
  inhalt.append(datei, knopf('Sicherung einlesen', 'knopf--zweit', () => datei.click(), 'plus'));
  inhalt.append(el('p', 'leise', 'Finanzen, Rechnungen und Belege liegen nur in diesem Browser – getrennt vom Coach-Cockpit. Sichere sie regelmäßig und bewahre die Datei sicher auf – sie enthält Kundendaten.'));
}

async function sicherungHerunterladen() {
  const daten = await sicherungErstellen();
  dateiLaden(new File([JSON.stringify(daten)], `fitline-cockpit-sicherung-${heuteText()}.json`, { type: 'application/json' }));
  await Kasse.metaSetzen('letzteSicherung', new Date().toISOString());
  toast('Sicherung erstellt');
}

function firmaBlatt() {
  const f = { ...Firma.daten };
  blattOeffnen('Firmendaten & Steuer', (inhalt, schliessen, blatt) => {
    const text = (schluessel, label, platzhalter, hilfe) => {
      const e = eingabe('text', f[schluessel], { platzhalter });
      e.oninput = () => { f[schluessel] = e.value; };
      inhalt.append(feld(label, e, hilfe));
    };
    inhalt.append(el('p', 'leise', 'Diese Angaben stehen auf deinen Rechnungen. Sie bleiben auf diesem Gerät.'));
    inhalt.append(abschnitt('Absender'));
    text('name', 'Firmenname'); text('inhaber', 'Inhaber'); text('strasse', 'Straße'); text('plzOrt', 'PLZ und Ort');
    text('telefon', 'Telefon'); text('email', 'E-Mail'); text('web', 'Website');
    inhalt.append(abschnitt('Steuer'));
    text('steuernummer', 'Steuernummer', 'vom Finanzamt', 'Auf Rechnungen reicht Steuernummer oder USt-IdNr.');
    text('ustId', 'USt-IdNr.');
    const klein = auswahl([['nein', 'Regelbesteuerung (mit Umsatzsteuer)'], ['ja', 'Kleinunternehmer (§ 19 UStG)']], f.kleinunternehmer ? 'ja' : 'nein', (v) => { f.kleinunternehmer = v === 'ja'; });
    inhalt.append(feld('Besteuerung', klein, 'Gilt für dein ganzes Unternehmen – also gleich wie im Coach-Cockpit.'));
    inhalt.append(feld('Umsatzsteuer-Voranmeldung', auswahl([['quartal', 'vierteljährlich'], ['monat', 'monatlich']], f.ustZeitraum, (v) => { f.ustZeitraum = v; }), 'Steht im Schreiben des Finanzamts.'));
    inhalt.append(abschnitt('Bankverbindung'));
    text('bank', 'Bank'); text('iban', 'IBAN'); text('bic', 'BIC');
    inhalt.append(abschnitt('Rechnungen & Fahrten'));
    const ziel = eingabe('number', f.zahlungsziel, { modus: 'numeric' }); ziel.oninput = () => { f.zahlungsziel = Number(ziel.value) || 0; };
    inhalt.append(feld('Standard-Zahlungsziel (Tage)', ziel));
    text('nummernPraefix', 'Kürzel der Rechnungsnummer', 'FL', 'Ergibt z. B. FL-2026-001. Eigener Kreis, getrennt vom Personal Training (RE-…) – so doppelt sich keine Nummer.');
    inhalt.append(abschnitt('Rabatt & Nachbestellung'));
    const rab = eingabe('number', f.standardRabatt, { modus: 'decimal', schritt: '1' });
    rab.oninput = () => { f.standardRabatt = Math.max(0, Math.min(100, leseZahl(rab.value) || 0)); };
    inhalt.append(feld('Standard-Rabatt in % für Kunden und Teampartner', rab, 'Wird bei jedem Verkauf vorgeschlagen. Bei Sonderaktionen im Verkauf einfach ändern.'));
    const nb = eingabe('number', f.nachbestellTage, { modus: 'numeric' });
    nb.oninput = () => { f.nachbestellTage = Math.max(1, Number(nb.value) || 30); };
    inhalt.append(feld('Nachfassen nach … Tagen ohne Bestellung', nb));
    inhalt.append(abschnitt('Steuer-Rücklage'));
    const rp = eingabe('number', f.ruecklageProzent, { modus: 'decimal', schritt: '1' });
    rp.oninput = () => { f.ruecklageProzent = Math.max(0, Math.min(100, leseZahl(rp.value) || 0)); };
    inhalt.append(feld('Rücklage in % der Brutto-Einnahmen', rp, '19 % Umsatzsteuer sind 15,97 % vom Bruttobetrag. 20 % decken sie mit etwas Puffer – für die Einkommensteuer zusätzlich mehr einplanen, z. B. 30 bis 35 %. 0 schaltet die Rücklage aus.'));
    const km = eingabe('text', euro(f.kmSatz, false), { modus: 'decimal' }); km.oninput = () => { f.kmSatz = leseEuro(km.value) || 30; };
    inhalt.append(feld('Kilometersatz in €', km, 'Gesetzlich 0,30 € je gefahrenem Kilometer.'));
    blattFuss(blatt, knopf('Speichern', null, async () => { await Firma.speichern(f); schliessen(); toast('Gespeichert'); }, 'haken'));
  }, { beimSchliessen: zeichnen });
}


/* =========================================================================
   Steuer-Rücklage
   ========================================================================= */
async function ruecklageKarte(buchungen, jahr) {
  const ueberweisungen = await Kasse.metaHolen('ruecklagen', []);
  const r = ruecklageStand(buchungen, ueberweisungen, jahr);
  const k = karte(`Steuer-Rücklage ${jahr} · ${Firma.daten.ruecklageProzent} %`, 'paket');
  const werte = el('div', 'werte');
  werte.append(wertKachel('Jetzt zurücklegen', euro(r.offen), null, r.offen ? 'aufs Rücklagekonto' : 'alles erledigt', !r.offen),
    wertKachel('Schon zurückgelegt', euro(r.zurueckgelegt), null, `von ${euro(r.soll)}`));
  k.append(werte);
  const info = el('p', 'leise');
  info.style.marginTop = '10px';
  info.textContent = `${Firma.daten.ruecklageProzent} % von ${euro(r.einnahmen)} Einnahmen. Darin Umsatzsteuer abzüglich Vorsteuer: ${euro(Math.max(0, r.ustSaldo))}` +
    (r.ustGezahlt ? `, davon schon ans Finanzamt gezahlt: ${euro(r.ustGezahlt)}` : '') +
    `. Der Rest (${euro(Math.max(0, r.puffer))}) ist Puffer für die Einkommensteuer.`;
  k.append(info);
  const reihe = el('div', 'reihe'); reihe.style.marginTop = '10px';
  reihe.append(knopf('Überweisung erfasst', r.offen ? null : 'knopf--zweit', () => ruecklageBlatt(r.offen), 'haken'),
    knopf('Verlauf', 'knopf--zweit', ruecklageVerlauf, 'liste'));
  k.append(reihe);
  return k;
}

function ruecklageBlatt(vorschlag) {
  blattOeffnen('Rücklage überwiesen', (inhalt, schliessen, blatt) => {
    let datum = heuteText();
    const d = eingabe('date', datum); d.onchange = () => { datum = d.value; };
    const b = eingabe('text', vorschlag ? euro(vorschlag, false) : '', { platzhalter: '0,00', modus: 'decimal' });
    inhalt.append(feld('Betrag in €', b, 'Was du auf dein Rücklagekonto überwiesen hast (Dauerauftrag oder einmalig).'), feld('Datum', d));
    inhalt.append(el('p', 'leise', 'Das ist eine Umbuchung zwischen deinen eigenen Konten – sie zählt nicht als Ausgabe in der EÜR.'));
    blattFuss(blatt, knopf('Speichern', null, async () => {
      const betrag = leseEuro(b.value);
      if (!betrag) { toast('Bitte einen Betrag eintragen'); return; }
      const liste = await Kasse.metaHolen('ruecklagen', []);
      liste.push({ id: neueId(), datum, betrag });
      await Kasse.metaSetzen('ruecklagen', liste);
      schliessen(); toast(`${euro(betrag)} als zurückgelegt erfasst`);
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}

async function ruecklageVerlauf() {
  const liste = (await Kasse.metaHolen('ruecklagen', [])).sort((a, b) => b.datum.localeCompare(a.datum));
  blattOeffnen('Rücklage – Verlauf', (inhalt, schliessen) => {
    if (!liste.length) { inhalt.append(leerzustand('Noch nichts erfasst', 'Erfasse hier, was du auf dein Rücklagekonto überweist.')); return; }
    const k = karte();
    liste.forEach((u) => {
      const z = zeileKnopf(euro(u.betrag), datumDe(u.datum), null, async () => {
        if (!confirm(`Überweisung vom ${datumDe(u.datum)} über ${euro(u.betrag)} löschen?`)) return;
        await Kasse.metaSetzen('ruecklagen', (await Kasse.metaHolen('ruecklagen', [])).filter((x) => x.id !== u.id));
        schliessen(); toast('Gelöscht');
      });
      k.append(z);
    });
    inhalt.append(k);
    inhalt.append(el('p', 'fusstext', 'Antippen löscht einen Eintrag.'));
  }, { beimSchliessen: zeichnen });
}
