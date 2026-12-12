/* =========================================================================
   Coach-Cockpit — Ansichten: Übersicht, Finanzen, Pakete, Bibliothek
   ========================================================================= */
'use strict';

const Cockpit = {
  jahr: new Date().getFullYear(),
  finanzTab: 'buchungen',
  buchungFilter: 'alle',
  klientenTab: 'fortschritt',
  bibTab: 'vorlagen',
  bibSuche: '',
  bibGruppe: ''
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

/* =========================================================================
   Übersicht (Cockpit)
   ========================================================================= */
async function cockpitZeichnen(inhalt) {
  const [buchungen, rechnungen, pakete, klienten] = await Promise.all([
    Kasse.alle('buchungen'), Kasse.alle('rechnungen'), Kasse.alle('pakete'), Klienten.alle()]);
  const heute = heuteText();
  const monat = monatVon(heute), jahr = Number(jahrVon(heute));

  // Kennzahlen
  let einMonat = 0, ausMonat = 0;
  buchungen.filter((b) => monatVon(b.datum) === monat).forEach((b) => {
    const w = buchungWerte(b);
    if (['ust-erstattung', 'ust-zahlung'].includes(w.k.steuer)) return;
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

  // Steuer-Rücklage (rechnet automatisch mit jeder Einnahme mit)
  if (Firma.daten.ruecklageProzent) inhalt.append(await ruecklageKarte(buchungen, jahr));

  // Schnellaktionen
  const schnell = el('div', 'cockpit-aktionen');
  schnell.append(
    knopf('Rechnung schreiben', null, () => rechnungBlatt(), 'beleg'),
    knopf('Einnahme', 'knopf--zweit', () => buchungBlatt({ art: 'einnahme' }), 'plus'),
    knopf('Ausgabe', 'knopf--zweit', () => buchungBlatt({ art: 'ausgabe' }), 'minus'),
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
      .reduce((s, b) => { const w = buchungWerte(b); return w.k.steuer === 'ust-erstattung' ? s : s + w.netto; }, 0);
    reihe.push({ label: MONATE_KURZ[d.getMonth()].slice(0, 1), wert: Math.round(summe / 100) });
  }
  kD.append(saeulendiagramm(reihe, { einheit: '€', label: 'Einnahmen netto je Monat' }));
  inhalt.append(kD);

  // Offene Rechnungen
  if (offen.length) {
    const kR = karte('Offene Rechnungen', 'beleg', offen.length);
    offen.sort((a, b) => (a.faellig || '').localeCompare(b.faellig || '')).slice(0, 5).forEach((r) => {
      const marke = istUeberfaellig(r) ? 'überfällig seit ' + datumDe(r.faellig) : 'fällig ' + datumDe(r.faellig);
      kR.append(zeileKnopf(`${r.nummer} · ${r.kunde.name || 'Ohne Namen'}`, marke, euro(rechnungSummen(r).brutto), () => rechnungDetail(r.id),
        null));
    });
    inhalt.append(kR);
  }

  // Pakete fast aufgebraucht oder bald abgelaufen
  const aktiv = pakete.filter((p) => !p.abgeschlossen && paketRest(p) > 0);
  const achtung = aktiv.filter((p) => paketRest(p) <= 2 || (p.gueltigBis && tageZwischen(heute, p.gueltigBis) <= 30));
  if (achtung.length) {
    const kP = karte('Pakete & Gutscheine im Blick', 'paket', achtung.length);
    achtung.forEach((p) => kP.append(zeileKnopf(`${p.kunde || 'Ohne Namen'} · ${paketArt(p.art).name}`,
      p.gueltigBis ? `gültig bis ${datumDe(p.gueltigBis)}` : null, `${paketRest(p)} übrig`, () => paketBlatt(p.id))));
    inhalt.append(kP);
  }

  // Termine
  inhalt.append(termineKarte());

  // Klienten
  const bedarf = klienten.filter((e) => handlungsbedarf(e.bericht).length && !istErledigt(e)).length;
  const kK = karte('Klienten', 'klienten');
  kK.append(el('p', 'leise', klienten.length
    ? `${klienten.length} ${klienten.length === 1 ? 'Klient' : 'Klienten'} in der App · ${bedarf ? bedarf + ' mit Handlungsbedarf' : 'niemand mit Handlungsbedarf'}`
    : 'Noch keine Fortschrittsdateien geöffnet.'));
  const zuKlienten = knopf('Zu den Klienten', 'knopf--zweit', () => ansichtWechseln('klienten'), 'weiter');
  zuKlienten.style.marginTop = '10px';
  kK.append(zuKlienten);
  inhalt.append(kK);

  // Datensicherung
  const letzte = await Kasse.metaHolen('letzteSicherung', null);
  if (buchungen.length + rechnungen.length > 0 && (!letzte || tageZwischen(letzte.slice(0, 10), heute) > 14)) {
    const h = el('div', 'hinweis');
    h.append(el('div', 'hinweis__titel', 'Datensicherung'));
    h.append(el('p', null, letzte ? `Letzte Sicherung am ${datumDe(letzte.slice(0, 10))}. Deine Finanzdaten liegen nur auf diesem Gerät – sichere sie regelmäßig.`
      : 'Deine Finanzdaten liegen nur auf diesem Gerät. Erstelle jetzt eine Sicherung und speichere sie in deiner Cloud oder per Mail.'));
    const k = knopf('Jetzt sichern', 'knopf--zweit', sicherungHerunterladen, 'download');
    k.style.marginTop = '10px';
    h.append(k);
    inhalt.append(h);
  }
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
  if (!b.kategorie) b.kategorie = b.art === 'einnahme' ? 'training' : 'material';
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
        b.art = id; b.kategorie = id === 'einnahme' ? 'training' : 'material'; b.satz = kategorie(b.art, b.kategorie).satz; bauen();
      }));
      if (b.rechnungId) form.append(el('p', 'leise', 'Diese Einnahme stammt aus einer bezahlten Rechnung.'));

      const dat = eingabe('date', b.datum); dat.onchange = () => { b.datum = dat.value; };
      form.append(feld('Datum der Zahlung', dat, 'Bei der EÜR zählt der Tag, an dem das Geld geflossen ist.'));

      form.append(feld('Kategorie', auswahl(KATEGORIEN[b.art].map((x) => [x.id, x.name]), b.kategorie, (v) => {
        b.kategorie = v; b.satz = kategorie(b.art, v).satz; bauen();
      }), k.hilfe));

      const text = eingabe('text', b.text, { platzhalter: b.art === 'einnahme' ? 'z. B. 10er-Karte Max Muster' : 'z. B. Widerstandsbänder' });
      text.oninput = () => { b.text = text.value; };
      form.append(feld('Beschreibung', text));

      const gp = eingabe('text', b.gegenpartei, { platzhalter: b.art === 'einnahme' ? 'Kunde' : 'Lieferant / Shop' });
      const dl = el('datalist'); dl.id = 'dl-' + neueId();
      partner.forEach((p) => { const o = el('option'); o.value = p; dl.append(o); });
      gp.setAttribute('list', dl.id);
      gp.oninput = () => { b.gegenpartei = gp.value; };
      form.append(feld(b.art === 'einnahme' ? 'Kunde' : 'Lieferant', gp), dl);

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
        form.append(feld('Betrag brutto in €', betrag));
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
      const zuruecklegen = b.art === 'einnahme' && !kategorie(b.art, b.kategorie).steuer ? ruecklageFuer(b.brutto) : 0;
      toast(zuruecklegen ? `Gespeichert · ${Firma.daten.ruecklageProzent} % zurücklegen: ${euro(zuruecklegen)}` : 'Gespeichert');
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}

/* --- Rechnungen --------------------------------------------------------- */
function rechnungenListe(inhalt, rechnungen) {
  const n = knopf('Neue Rechnung', null, () => rechnungBlatt(), 'plus');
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

const SCHNELL_POSITIONEN = [
  ['Personal Training (60 Min.)', 6900],
  ['Kennenlern-Training (60 Min.)', 4900],
  ['10er-Karte Personal Training', 69000],
  ['STARK in 12 – 12-Wochen-Programm (24 Einheiten)', 165600],
  ['STARK in 12 – Rate', 55200],
  ['Ernährungscoaching – 12 Wochen', 69000],
  ['Ernährungscoaching – Rate (1 von 3)', 23900],
  ['Ernährungscoaching – Zusatz für Trainingskunden', 49000]
];

async function rechnungBlatt(id) {
  const vorhanden = id ? await Kasse.holen('rechnungen', id) : null;
  const heute = heuteText();
  const r = vorhanden ? JSON.parse(JSON.stringify(vorhanden)) : {
    id: neueId(), nummer: '', datum: heute, leistungVon: heute, leistungBis: '', status: 'offen', preisArt: 'brutto',
    kunde: { name: '', adresse: '', email: '' }, positionen: [{ text: '', menge: 1, preis: 0, satz: 19 }],
    zahlungsziel: Firma.daten.zahlungsziel || 14, notiz: ''
  };
  const alle = await Kasse.alle('rechnungen');
  const kunden = {};
  alle.forEach((x) => { if (x.kunde && x.kunde.name) kunden[x.kunde.name] = x.kunde; });

  blattOeffnen(vorhanden ? `Rechnung ${r.nummer} bearbeiten` : 'Neue Rechnung', (inhalt, schliessen, blatt) => {
    const form = el('div');
    inhalt.append(form);
    const summeBox = el('div', 'rechnung-summe');

    const summeRechnen = () => {
      const s = rechnungSummen(r);
      summeBox.replaceChildren();
      summeBox.append(el('div', null, `Netto ${euro(s.netto)}`));
      if (!Firma.daten.kleinunternehmer) summeBox.append(el('div', null, `USt ${euro(s.ust)}`));
      summeBox.append(el('b', null, `Gesamt ${euro(s.brutto)}`));
    };

    const bauen = () => {
      form.replaceChildren();
      form.append(abschnitt('Kunde'));
      const name = eingabe('text', r.kunde.name, { platzhalter: 'Name oder Firma' });
      const dl = el('datalist'); dl.id = 'dl-' + neueId();
      Object.keys(kunden).forEach((n) => { const o = el('option'); o.value = n; dl.append(o); });
      name.setAttribute('list', dl.id);
      const adresse = textfeld(r.kunde.adresse, 'Straße Nr.\nPLZ Ort');
      const email = eingabe('email', r.kunde.email, { platzhalter: 'optional' });
      name.oninput = () => {
        r.kunde.name = name.value;
        const bekannt = kunden[name.value];
        if (bekannt && !adresse.value) { adresse.value = bekannt.adresse || ''; email.value = bekannt.email || ''; r.kunde.adresse = adresse.value; r.kunde.email = email.value; }
      };
      adresse.oninput = () => { r.kunde.adresse = adresse.value; };
      email.oninput = () => { r.kunde.email = email.value; };
      form.append(feld('Name', name), dl, feld('Anschrift', adresse), feld('E-Mail', email));

      form.append(abschnitt('Rechnung'));
      const dat = eingabe('date', r.datum); dat.onchange = () => { r.datum = dat.value; };
      const von = eingabe('date', r.leistungVon); von.onchange = () => { r.leistungVon = von.value; };
      const bis = eingabe('date', r.leistungBis); bis.onchange = () => { r.leistungBis = bis.value; };
      const zr = el('div', 'reihe'); zr.append(feld('Leistung von', von), feld('bis (optional)', bis));
      form.append(feld('Rechnungsdatum', dat), zr);

      form.append(abschnitt('Positionen'));
      form.append(segment([['brutto', 'Preise inkl. USt'], ['netto', 'Preise netto']], r.preisArt, (id) => { r.preisArt = id; bauen(); }));
      if (r.preisArt === 'netto') form.append(el('p', 'leise', 'Für Firmenkunden üblich: Die Umsatzsteuer kommt obendrauf.'));
      r.positionen.forEach((p, i) => {
        const box = el('div', 'position');
        const t = eingabe('text', p.text, { platzhalter: 'Leistung' }); t.oninput = () => { p.text = t.value; };
        const m = eingabe('text', zahl(p.menge, p.menge % 1 ? 2 : 0), { modus: 'decimal' }); m.oninput = () => { p.menge = leseZahl(m.value) || 0; summeRechnen(); };
        const pr = eingabe('text', p.preis ? euro(p.preis, false) : '', { platzhalter: '0,00', modus: 'decimal' }); pr.oninput = () => { p.preis = leseEuro(pr.value) || 0; summeRechnen(); };
        const zeile = el('div', 'position__werte');
        zeile.append(feld('Menge', m), feld(r.preisArt === 'netto' ? 'Einzelpreis netto €' : 'Einzelpreis brutto €', pr));
        if (!Firma.daten.kleinunternehmer) zeile.append(feld('USt', auswahl([[19, '19 %'], [7, '7 %'], [0, '0 %']], p.satz, (v) => { p.satz = Number(v); summeRechnen(); })));
        box.append(feld(`Position ${i + 1}`, t), zeile);
        if (r.positionen.length > 1) box.append(linkKnopf('Position entfernen', () => { r.positionen.splice(i, 1); bauen(); }));
        form.append(box);
      });
      const schnell = el('div', 'chips');
      SCHNELL_POSITIONEN.forEach(([text, brutto]) => {
        const c = el('button', 'chip', '+ ' + text.split(' – ')[0].replace(' (60 Min.)', '')); c.type = 'button';
        c.onclick = () => {
          const leer = r.positionen.length === 1 && !r.positionen[0].text && !r.positionen[0].preis;
          const preis = r.preisArt === 'netto' ? Math.round(brutto * 100 / 119) : brutto;
          const pos = { text, menge: 1, preis, satz: 19 };
          if (leer) r.positionen[0] = pos; else r.positionen.push(pos);
          bauen();
        };
        schnell.append(c);
      });
      form.append(schnell);
      form.append(knopf('Leere Position hinzufügen', 'knopf--zweit', () => { r.positionen.push({ text: '', menge: 1, preis: 0, satz: 19 }); bauen(); }, 'plus'));
      summeRechnen();
      form.append(summeBox);

      form.append(abschnitt('Zahlung'));
      const ziel = eingabe('number', r.zahlungsziel, { modus: 'numeric' }); ziel.oninput = () => { r.zahlungsziel = Number(ziel.value) || 0; };
      form.append(feld('Zahlungsziel in Tagen', ziel));
      const notiz = textfeld(r.notiz, 'optional, z. B. „Vielen Dank für dein Vertrauen!“'); notiz.oninput = () => { r.notiz = notiz.value; };
      form.append(feld('Hinweis auf der Rechnung', notiz));
      if (!Firma.daten.iban) form.append(el('p', 'leise', '⚠️ Noch keine Bankverbindung hinterlegt: Einstellungen → Firmendaten.'));
    };
    bauen();

    blattFuss(blatt, knopf(vorhanden ? 'Speichern' : 'Rechnung erstellen', null, async () => {
      if (!r.kunde.name.trim()) { toast('Bitte den Kunden eintragen'); return; }
      r.positionen = r.positionen.filter((p) => p.text.trim() || p.preis);
      if (!r.positionen.length || !rechnungSummen(r).brutto) { toast('Bitte mindestens eine Position mit Preis'); return; }
      if (!r.nummer) r.nummer = await naechsteRechnungsnummer(jahrVon(r.datum));
      r.faellig = tageVerschieben(r.datum, r.zahlungsziel || 0);
      r.erstellt = r.erstellt || new Date().toISOString();
      r.geaendert = new Date().toISOString();
      await Kasse.speichern('rechnungen', r);
      schliessen();
      toast(`Rechnung ${r.nummer} gespeichert`);
      rechnungDetail(r.id);
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}

async function rechnungDetail(id) {
  const r = await Kasse.holen('rechnungen', id);
  if (!r) return;
  const s = rechnungSummen(r);
  blattOeffnen(`Rechnung ${r.nummer}`, (inhalt, schliessen) => {
    const k = karte();
    k.append(el('div', 'zeile__titel', r.kunde.name));
    if (r.kunde.adresse) k.append(el('div', 'leise vorformatiert', r.kunde.adresse));
    const werte = el('div', 'werte');
    werte.style.marginTop = '12px';
    werte.append(wertKachel('Gesamt', euro(s.brutto)), wertKachel('Status', istUeberfaellig(r) ? 'Überfällig' : STATUS_NAMEN[r.status], null,
      r.status === 'bezahlt' ? `am ${datumDe(r.bezahltAm)}` : r.status === 'offen' ? `fällig ${datumDe(r.faellig)}` : null));
    k.append(werte);
    r.positionen.forEach((p) => k.append(el('div', 'leise', `${zahl(p.menge, p.menge % 1 ? 2 : 0)} × ${p.text} · ${euro(p.preis)}${r.preisArt === 'netto' ? ' netto' : ''}`)));
    inhalt.append(k);

    inhalt.append(knopf('Als PDF speichern / drucken', null, () => rechnungDrucken(r), 'drucker'));
    if (r.status === 'offen') {
      inhalt.append(knopf('Als bezahlt markieren', 'knopf--zweit', () => bezahltBlatt(r, schliessen), 'haken'));
      inhalt.append(knopf('Bearbeiten', 'knopf--zweit', () => { schliessen(); rechnungBlatt(r.id); }, 'liste'));
      inhalt.append(knopf('Zahlungserinnerung senden', 'knopf--zweit', () => teilen(
        `Hallo ${r.kunde.name.split(' ')[0]},\n\nkurze Erinnerung: Die Rechnung ${r.nummer} vom ${datumDe(r.datum)} über ${euro(s.brutto)} ist seit ${datumDe(r.faellig)} fällig. ` +
        `Bitte überweise den Betrag an ${Firma.daten.inhaber}${Firma.daten.iban ? `, IBAN ${Firma.daten.iban}` : ''}, Verwendungszweck ${r.nummer}.\n\nDanke dir!\nMark`, 'Zahlungserinnerung'), 'senden'));
      inhalt.append(knopf('Stornieren', 'knopf--gefahr', async () => {
        if (!confirm(`Rechnung ${r.nummer} stornieren? Sie bleibt mit Vermerk „storniert“ erhalten – die Nummer wird nicht neu vergeben.`)) return;
        r.status = 'storniert'; r.storniertAm = heuteText();
        await Kasse.speichern('rechnungen', r); schliessen(); toast('Rechnung storniert');
      }, 'muell'));
    }
    if (r.status === 'bezahlt') {
      inhalt.append(knopf('Paket oder Gutschein anlegen', 'knopf--zweit', () => {
        const text = r.positionen.map((p) => p.text).join(' ');
        const art = /10er/i.test(text) ? '10er' : /STARK/i.test(text) ? 'stark12' : /Gutschein/i.test(text) ? 'gutschein' : 'sonstiges';
        paketBlatt(null, { kunde: r.kunde.name, art, rechnungId: r.id, kaufdatum: r.bezahltAm || r.datum });
      }, 'paket'));
      inhalt.append(knopf('Zahlung zurücknehmen', 'knopf--zweit', async () => {
        if (!confirm('Rechnung wieder auf „offen“ setzen? Die zugehörige Einnahme wird gelöscht.')) return;
        if (r.buchungId) await Kasse.loeschen('buchungen', r.buchungId);
        r.status = 'offen'; delete r.buchungId; delete r.bezahltAm;
        await Kasse.speichern('rechnungen', r); schliessen(); toast('Wieder offen');
      }, 'tauschen'));
    }
    if (r.status === 'storniert') inhalt.append(el('p', 'leise', `Storniert am ${datumDe(r.storniertAm)}. Storno-Rechnungen und Gutschriften bitte mit der Steuerberatung abstimmen.`));
  }, { beimSchliessen: zeichnen });
}

function bezahltBlatt(r, vorherSchliessen) {
  blattOeffnen('Zahlung erfassen', (inhalt, schliessen, blatt) => {
    let datum = heuteText();
    const text = r.positionen.map((p) => p.text).join(' ');
    let kat = /firmen|workshop|gesundheitstag/i.test(text) ? 'firmen' : /ernährung/i.test(text) ? 'ernaehrung' : /gutschein/i.test(text) ? 'gutschein' : 'training';
    const d = eingabe('date', datum); d.onchange = () => { datum = d.value; };
    inhalt.append(feld('Bezahlt am', d, 'Datum des Zahlungseingangs – danach richtet sich die Umsatzsteuer.'));
    inhalt.append(feld('Kategorie', auswahl(KATEGORIEN.einnahme.filter((k) => !k.steuer).map((k) => [k.id, k.name]), kat, (v) => { kat = v; })));
    inhalt.append(el('p', 'leise', `Es wird eine Einnahme über ${euro(rechnungSummen(r).brutto)} gebucht.`));
    blattFuss(blatt, knopf('Bezahlt', null, async () => {
      const s = rechnungSummen(r);
      const saetze = Object.keys(s.proSatz).map(Number);
      // Je Steuersatz eine Buchung, damit die Umsatzsteuer stimmt.
      const ids = [];
      for (const satz of saetze) {
        const teil = s.proSatz[satz];
        const b = { id: neueId(), art: 'einnahme', datum, kategorie: kat, text: `Rechnung ${r.nummer}`, gegenpartei: r.kunde.name,
          brutto: teil.netto + teil.ust, satz, rechnungId: r.id, erstellt: new Date().toISOString() };
        await Kasse.speichern('buchungen', b); ids.push(b.id);
      }
      r.status = 'bezahlt'; r.bezahltAm = datum; r.buchungId = ids[0]; r.buchungIds = ids;
      await Kasse.speichern('rechnungen', r);
      schliessen(); vorherSchliessen();
      toast(Firma.daten.ruecklageProzent ? `Bezahlt gebucht · ${Firma.daten.ruecklageProzent} % zurücklegen: ${euro(ruecklageFuer(s.brutto))}` : 'Als bezahlt gebucht');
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
  const logo = el('img'); logo.src = '../icons/logo-pin.png'; logo.alt = '';
  const mt = el('div'); mt.append(el('b', null, 'MARK VON DAAK'), el('span', null, 'PERSONAL TRAINING'));
  marke.append(logo, mt);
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
  [['Rechnungsnummer', r.nummer], ['Rechnungsdatum', datumDe(r.datum)],
   ['Leistungszeitraum', r.leistungBis && r.leistungBis !== r.leistungVon ? `${datumDe(r.leistungVon)} – ${datumDe(r.leistungBis)}` : datumDe(r.leistungVon || r.datum)]]
    .forEach(([a, b]) => { const z = el('div'); z.append(el('span', null, a), el('b', null, b)); meta.append(z); });
  seite.append(meta);
  seite.append(el('h1', null, r.status === 'storniert' ? `Rechnung ${r.nummer} – STORNIERT` : 'Rechnung'));

  const tab = el('table', 'druck__tabelle');
  const klein = f.kleinunternehmer;
  const kopfZeile = el('tr');
  ['Pos.', 'Leistung', 'Menge', r.preisArt === 'netto' ? 'Einzelpreis netto' : 'Einzelpreis', ...(klein ? [] : ['USt']), 'Betrag'].forEach((t) => kopfZeile.append(el('th', null, t)));
  tab.append(kopfZeile);
  r.positionen.forEach((p, i) => {
    const z = el('tr');
    [String(i + 1), p.text, zahl(p.menge, p.menge % 1 ? 2 : 0), euro(p.preis), ...(klein ? [] : [`${p.satz} %`]), euro(Math.round(p.preis * p.menge))]
      .forEach((t) => z.append(el('td', null, t)));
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
  if (r.status === 'bezahlt') text.append(el('p', null, `Betrag dankend erhalten am ${datumDe(r.bezahltAm)}.`));
  else text.append(el('p', null, `Bitte überweise den Gesamtbetrag bis zum ${datumDe(r.faellig)} unter Angabe der Rechnungsnummer ${r.nummer}.`));
  if (r.notiz) text.append(el('p', null, r.notiz));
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
  seite.append(el('p', 'druck__klein', `Erstellt am ${datumDe(heuteText())} mit dem Coach-Cockpit. Vorbereitende Übersicht, keine amtliche Anlage EÜR.`));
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
   Pakete & Gutscheine (im Bereich Klienten)
   ========================================================================= */
async function paketeZeichnen(inhalt) {
  const pakete = await Kasse.alle('pakete');
  const n = knopf('Paket oder Gutschein anlegen', null, () => paketBlatt(null), 'plus');
  n.style.marginBottom = '12px';
  inhalt.append(n);
  const aktiv = pakete.filter((p) => !p.abgeschlossen && paketRest(p) > 0).sort((a, b) => paketRest(a) - paketRest(b));
  const fertig = pakete.filter((p) => p.abgeschlossen || paketRest(p) === 0);
  if (!pakete.length) {
    inhalt.append(leerzustand('Noch keine Pakete', '10er-Karten, STARK in 12 und verkaufte Gutscheine hier anlegen – dann siehst du jederzeit, wie viele Einheiten noch offen sind.'));
    return;
  }
  const zeilen = (liste, titel) => {
    if (!liste.length) return;
    inhalt.append(abschnitt(titel));
    const k = karte();
    liste.forEach((p) => {
      const meta = [paketArt(p.art).name, p.nummer, p.gueltigBis && `gültig bis ${datumDe(p.gueltigBis)}`].filter(Boolean).join(' · ');
      k.append(zeileKnopf(p.kunde || 'Ohne Namen', meta, `${paketRest(p)}/${p.einheiten}`, () => paketBlatt(p.id), String(paketRest(p)),
        paketRest(p) <= 2 && paketRest(p) > 0 ? 'bedarf--1' : null));
    });
    inhalt.append(k);
  };
  zeilen(aktiv, 'Aktiv');
  zeilen(fertig, 'Aufgebraucht oder abgeschlossen');
}

async function paketBlatt(id, vorlage = {}) {
  const vorhanden = id ? await Kasse.holen('pakete', id) : null;
  const art0 = paketArt(vorlage.art || '10er');
  const kauf = vorlage.kaufdatum || heuteText();
  const p = vorhanden || { id: neueId(), kunde: '', art: art0.id, einheiten: art0.einheiten, kaufdatum: kauf, gueltigBis: '', nummer: '', notiz: '', genutzt: [], ...vorlage };
  if (!vorhanden && !p.gueltigBis) { const d = datumAusText(p.kaufdatum); d.setMonth(d.getMonth() + art0.monate); p.gueltigBis = textAusDatum(d); }
  if (!vorhanden && p.art === 'gutschein') { const d = datumAusText(p.kaufdatum); p.gueltigBis = `${d.getFullYear() + 3}-12-31`; }

  blattOeffnen(vorhanden ? (p.kunde || 'Paket') : 'Neues Paket', (inhalt, schliessen, blatt) => {
    if (vorhanden) {
      const k = karte();
      const werte = el('div', 'werte');
      werte.append(wertKachel('Übrig', `${paketRest(p)} von ${p.einheiten}`), wertKachel('Gültig bis', datumDe(p.gueltigBis) || '–'));
      k.append(werte);
      const nutzen = knopf(p.art === 'gutschein' ? 'Gutschein einlösen' : 'Einheit abhaken (heute)', null, async () => {
        if (!paketRest(p)) { toast('Keine Einheiten mehr offen'); return; }
        p.genutzt = [...(p.genutzt || []), heuteText()];
        await Kasse.speichern('pakete', p); schliessen(); toast(`${paketRest(p)} übrig`);
      }, 'haken');
      nutzen.style.marginTop = '12px';
      k.append(nutzen);
      if ((p.genutzt || []).length) {
        k.append(el('div', 'leise', 'Genutzt: ' + p.genutzt.map(datumDe).join(', ')));
        k.append(linkKnopf('Letzte Einheit zurücknehmen', async () => { p.genutzt.pop(); await Kasse.speichern('pakete', p); schliessen(); toast('Zurückgenommen'); }));
      }
      inhalt.append(k);
      inhalt.append(abschnitt('Daten'));
    }
    const name = eingabe('text', p.kunde, { platzhalter: 'Name' }); name.oninput = () => { p.kunde = name.value; };
    inhalt.append(feld(p.art === 'gutschein' ? 'Für (beschenkte Person) / Käufer' : 'Kunde', name));
    const einh = eingabe('number', p.einheiten, { modus: 'numeric' }); einh.oninput = () => { p.einheiten = Number(einh.value) || 0; };
    inhalt.append(feld('Art', auswahl(PAKET_ARTEN.map((a) => [a.id, a.name]), p.art, (v) => {
      p.art = v; const a = paketArt(v);
      if (!vorhanden) { p.einheiten = a.einheiten; einh.value = a.einheiten; }
    })));
    inhalt.append(feld('Einheiten gesamt', einh));
    const nr = eingabe('text', p.nummer, { platzhalter: 'z. B. MVD-2026-AB3CD' }); nr.oninput = () => { p.nummer = nr.value; };
    inhalt.append(feld('Gutschein- oder Vertragsnummer (optional)', nr));
    const r2 = el('div', 'reihe');
    const kd = eingabe('date', p.kaufdatum); kd.onchange = () => { p.kaufdatum = kd.value; };
    const gb = eingabe('date', p.gueltigBis); gb.onchange = () => { p.gueltigBis = gb.value; };
    r2.append(feld('Gekauft am', kd), feld('Gültig bis', gb));
    inhalt.append(r2);
    const no = textfeld(p.notiz, 'optional'); no.oninput = () => { p.notiz = no.value; };
    inhalt.append(feld('Notiz', no));
    if (vorhanden) inhalt.append(knopf(p.abgeschlossen ? 'Wieder aktivieren' : 'Abschließen', 'knopf--zweit', async () => {
      p.abgeschlossen = !p.abgeschlossen; await Kasse.speichern('pakete', p); schliessen();
    }), knopf('Löschen', 'knopf--gefahr', async () => {
      if (!confirm('Paket löschen?')) return; await Kasse.loeschen('pakete', p.id); schliessen(); toast('Gelöscht');
    }, 'muell'));

    blattFuss(blatt, knopf('Speichern', null, async () => {
      if (!p.kunde.trim()) { toast('Bitte einen Namen eintragen'); return; }
      await Kasse.speichern('pakete', p); schliessen(); toast('Gespeichert');
    }, 'haken'));
  }, { beimSchliessen: zeichnen });
}

/* =========================================================================
   Bibliothek
   ========================================================================= */
const VORLAGEN = [
  ['Gutschein erstellen', 'Gutschein-Generator als PDF', '/gutschein/'],
  ['Trainingsplan erstellen', 'Trainingsplan-Generator im Website-Design', '/trainingsplan/'],
  ['Vertragsunterlagen', 'Trainingsvertrag, AGB, Widerrufsbelehrung, Einwilligungen (ohne IBAN)', 'bibliothek/Vertragsunterlagen-Vorlage.pdf'],
  ['Gesundheits-Check', 'Fragebogen, Testanleitungen, Zielvereinbarung', 'bibliothek/Gesundheits-Check.pdf'],
  ['Anamnesebogen', 'Gesundheit, Alltag, Essverhalten, Ziele – zum Ausgeben an Kunden', 'bibliothek/Anamnesebogen.pdf'],
  ['Trainingsplan Blanko', 'Zum Ausfüllen per Hand', 'bibliothek/Trainingsplan-Blanko.pdf'],
  ['Trainingsplan Kunde (leer)', 'Im Website-Design zum Ausfüllen', 'bibliothek/Trainingsplan-Kunde-Vorlage.pdf'],
  ['Firmenfitness-Infoblatt', 'Zum Weiterleiten an Personalabteilungen', '/firmenfitness/infoblatt.pdf']
];

const SEMINAR = [
  ['Seminar-Folien', 'Heißhunger verstehen – 23 Folien mit Sprechernotizen', 'https://claude.ai/artifact/DPKVFM8VUcmPELLXHhUeL3'],
  ['Seminar-Leitfaden', 'Ablauf für 60 Minuten mit Texten und Zeiten', 'bibliothek/Seminar-Leitfaden.pdf'],
  ['Arbeitsblatt zum Mitmachen', 'Für die Teilnehmer – Link vorab per Mail schicken', '/kopf-schlaegt-kalorien-seminar/arbeitsblatt.pdf'],
  ['Mail-Texte', 'Bestätigung, Erinnerungen, Zusammenfassung', 'bibliothek/Seminar-Mail-Texte.pdf'],
  ['Anmeldeseite', 'markvondaak-coaching.de/seminar', '/seminar']
];

const LINKS = [
  ['Website', 'markvondaak-coaching.de', 'https://markvondaak-coaching.de/'],
  ['Buchungsseite (Kunden)', 'zeeg.me/info715151', 'https://zeeg.me/info715151'],
  ['Termine verwalten', 'Zeeg', 'https://app.zeeg.me/'],
  ['Google Unternehmensprofil', 'Beiträge, Fotos, Bewertungen', 'https://business.google.com/'],
  ['Bewertungslink', 'zum Verschicken an Kunden', 'https://g.page/r/CfBGx8EM42uhEBM/review'],
  ['Instagram', '@markvondaak.coaching', 'https://www.instagram.com/markvondaak.coaching/'],
  ['ELSTER', 'Umsatzsteuer-Voranmeldung und Steuererklärung', 'https://www.elster.de/eportal/start'],
  ['E-Mail (IONOS)', 'info@markvondaak-coaching.de', 'https://mail.ionos.de/'],
  ['Netlify', 'Website-Hosting', 'https://app.netlify.com/'],
  ['Kunden-App SMART Coaching', 'Link für neue Klienten', '/coaching/'],
  ['Buch bei Amazon', 'Kopf schlägt Kalorien', 'https://www.amazon.de/dp/B0HPP1HD66']
];

const WISSEN = [
  ['Umsatzsteuer-Voranmeldung', [
    'Abgabe und Zahlung bis zum 10. des Folgemonats bzw. nach Quartalsende, mit Dauerfristverlängerung einen Monat später.',
    'Vierteljährlich, wenn die Zahllast im Vorjahr höchstens 9.000 € betrug, sonst monatlich. Bei einer Zahllast bis 2.000 € kann das Finanzamt von Voranmeldungen befreien.',
    'Bei der Ist-Versteuerung zählt das Datum des Zahlungseingangs.'
  ]],
  ['Rechnungen', [
    'Pflichtangaben: Name und Anschrift von dir und dem Kunden, Steuernummer oder USt-IdNr., Datum, fortlaufende Rechnungsnummer, Leistung, Leistungszeitpunkt, Entgelt netto, Steuersatz und Steuerbetrag.',
    'Rechnungen bis 250 € brutto (Kleinbetragsrechnung) brauchen weniger Angaben – das Cockpit erstellt trotzdem immer vollständige Rechnungen.',
    'E-Rechnung: Empfangen müssen alle Unternehmen seit 2025. Rechnungen an Firmen (z. B. Firmenfitness) müssen spätestens ab 2028 als E-Rechnung (XRechnung/ZUGFeRD) verschickt werden. An Privatkunden bleibt PDF erlaubt.'
  ]],
  ['Betriebsausgaben', [
    'Geringwertige Wirtschaftsgüter bis 800 € netto sofort absetzbar, darüber Abschreibung über die Nutzungsdauer. Computer und Software dürfen über ein Jahr abgeschrieben werden.',
    'Fahrten mit dem Privat-Pkw zu Kunden: 0,30 € je gefahrenem Kilometer. Fahrtenliste mit Datum, Ziel und Anlass führen.',
    'Bewirtung von Geschäftspartnern: 70 % absetzbar, Bewirtungsbeleg mit Anlass und Teilnehmern.',
    'Sportkleidung ist meist Privatsache – nur typische Berufskleidung (z. B. mit Logo) ist absetzbar.'
  ]],
  ['Aufbewahren', [
    'Buchungsbelege (Rechnungen, Quittungen, Kontoauszüge) 8 Jahre, Bücher, Aufzeichnungen und Jahresabschlüsse 10 Jahre.',
    'Elektronisch erhaltene Rechnungen elektronisch aufbewahren.',
    'Die Daten im Cockpit liegen nur auf diesem Gerät: regelmäßig sichern (Einstellungen → Datensicherung).'
  ]],
  ['Kleinunternehmer', [
    'Möglich, wenn der Umsatz im Vorjahr höchstens 25.000 € betrug und im laufenden Jahr 100.000 € nicht übersteigt. Dann keine Umsatzsteuer, aber auch kein Vorsteuerabzug.',
    'Ein Wechsel ist für mehrere Jahre bindend – vorher mit der Steuerberatung rechnen.'
  ]]
];

/* Eigene Dateien: PDFs, die nur auf diesem Gerät liegen (z. B. Konzepte mit Preisen).
   Sie liegen im Speicher „belege“ mit dokument: true und sind so in der Sicherung enthalten. */
async function eigeneDateienKarte() {
  const k = karte('Eigene Dateien', 'liste');
  k.append(el('p', 'leise', 'Nur auf diesem Gerät gespeichert – nicht im Internet. Gut für Konzepte mit Preisen.'));
  const dateien = (await Kasse.alle('belege')).filter((b) => b.dokument).sort((a, b) => a.name.localeCompare(b.name, 'de'));
  dateien.forEach((d) => k.append(zeileKnopf(d.name.replace(/\.pdf$/i, ''), 'Senden, drucken, ansehen', null, () => dateiBlatt(d))));
  const datei = el('input'); datei.type = 'file'; datei.accept = 'application/pdf,image/*'; datei.multiple = true; datei.className = 'versteckt';
  datei.onchange = async () => {
    for (const d of datei.files) await Kasse.speichern('belege', { id: neueId(), name: d.name, typ: d.type, blob: d, dokument: true });
    toast(datei.files.length === 1 ? 'Datei gespeichert' : `${datei.files.length} Dateien gespeichert`);
    zeichnen();
  };
  const r = el('div', 'reihe'); r.style.marginTop = '10px';
  r.append(datei, knopf('PDF hinzufügen', 'knopf--zweit', () => datei.click(), 'plus'));
  k.append(r);
  return k;
}

function dateiBlatt(d) {
  pdfBlatt(d.name.replace(/\.pdf$/i, ''), 'Nur auf diesem Gerät gespeichert.', { blob: d.blob, dateiname: d.name },
    (schliessen) => knopf('Vom Gerät löschen', 'knopf--gefahr', async () => {
      if (!confirm('Datei von diesem Gerät löschen?')) return;
      await Kasse.loeschen('belege', d.id); schliessen(); toast('Gelöscht'); zeichnen();
    }, 'muell'));
}

/* ---------- PDF ansehen, drucken, senden, herunterladen ---------- */
const istPdf = (url) => /\.pdf$/i.test(url);
const istHandy = () => matchMedia('(pointer: coarse)').matches;

function vorlageOeffnen(titel, meta, url) {
  if (!istPdf(url)) { oeffnenNeu(url); return; }
  pdfBlatt(titel, meta, { url: new URL(url, location.href).href, dateiname: decodeURIComponent(url.split('/').pop()) });
}

// quelle: { blob } (eigene Datei) oder { url } (Vorlage online), dazu dateiname.
// Das PDF wird beim Öffnen des Blatts schon geladen, damit Teilen und Drucken
// direkt auf den Klick reagieren (Safari erlaubt das Teilen nur unmittelbar nach dem Tippen).
function pdfBlatt(titel, meta, quelle, extraKnopf) {
  let datei = quelle.blob ? new File([quelle.blob], quelle.dateiname, { type: 'application/pdf' }) : null;
  let fehler = false;
  if (!datei) {
    fetch(quelle.url).then((r) => { if (!r.ok) throw new Error(r.status); return r.blob(); })
      .then((b) => { datei = new File([b], quelle.dateiname, { type: 'application/pdf' }); })
      .catch(() => { fehler = true; });
  }
  const bereit = () => {
    if (datei) return true;
    toast(fehler ? 'PDF konnte nicht geladen werden – bist du online?' : 'PDF lädt noch, bitte gleich nochmal tippen');
    return false;
  };
  const objektUrl = () => URL.createObjectURL(datei);

  blattOeffnen(titel, (inhalt, schliessen) => {
    if (meta) inhalt.append(el('p', 'leise', meta));
    const raster = el('div', 'pdf-knoepfe');
    raster.append(
      knopf('Senden', null, () => {
        if (!bereit()) return;
        if (navigator.canShare && navigator.canShare({ files: [datei] })) {
          navigator.share({ files: [datei], title: titel }).catch((e) => { if (e.name !== 'AbortError') toast('Teilen nicht möglich'); });
        } else if (quelle.url) {
          location.href = `mailto:?subject=${encodeURIComponent(titel)}&body=${encodeURIComponent(`Hallo,\n\nhier ist ${titel} als PDF:\n${quelle.url}\n\nViele Grüße\nMark von Daak`)}`;
        } else {
          herunterladen(); toast('Gespeichert – jetzt als Anhang versenden');
        }
      }, 'senden'),
      knopf('Drucken', 'knopf--zweit', () => {
        if (!bereit()) return;
        if (istHandy()) { oeffnenNeu(objektUrl()); toast('Im PDF über Teilen → Drucken'); return; }
        const rahmen = el('iframe'); rahmen.style.cssText = 'position:fixed;width:0;height:0;border:0;right:0;bottom:0';
        rahmen.src = objektUrl();
        rahmen.onload = () => {
          try { rahmen.contentWindow.focus(); rahmen.contentWindow.print(); } catch (e) { oeffnenNeu(rahmen.src); }
          setTimeout(() => rahmen.remove(), 60000);
        };
        document.body.append(rahmen);
      }, 'drucker'),
      knopf('Ansehen', 'knopf--zweit', () => { if (quelle.url) oeffnenNeu(quelle.url); else if (bereit()) oeffnenNeu(objektUrl()); }, 'beleg'),
      knopf('Herunterladen', 'knopf--zweit', () => { if (bereit()) herunterladen(); }, 'download'));
    inhalt.append(raster);
    inhalt.append(el('p', 'fusstext', 'Senden öffnet auf dem Handy das Teilen-Menü (WhatsApp, Mail, AirDrop …). Am Computer wird eine Mail mit dem Link vorbereitet.'));
    if (extraKnopf) { const r = el('div'); r.style.marginTop = '16px'; r.append(extraKnopf(schliessen)); inhalt.append(r); }
  });

  function herunterladen() {
    const a = el('a'); a.href = objektUrl(); a.download = quelle.dateiname;
    document.body.append(a); a.click(); a.remove();
  }
}

async function bibliothekZeichnen(inhalt) {
  inhalt.append(segment([['vorlagen', 'Vorlagen'], ['uebungen', 'Übungen'], ['rezepte', 'Rezepte'], ['links', 'Links'], ['wissen', 'Wissen']],
    Cockpit.bibTab, (id) => { Cockpit.bibTab = id; zeichnen(); }));
  const abstand = el('div'); abstand.style.height = '12px'; inhalt.append(abstand);

  if (Cockpit.bibTab === 'vorlagen') {
    const k = karte('Vorlagen & Werkzeuge', 'beleg');
    VORLAGEN.forEach(([t, m, url]) => k.append(zeileKnopf(t, m, null, () => vorlageOeffnen(t, m, url))));
    inhalt.append(k);
    const sem = karte('Kopf-schlägt-Kalorien-Seminar', 'buch');
    SEMINAR.forEach(([t, m, url]) => sem.append(zeileKnopf(t, m, null, () => vorlageOeffnen(t, m, url))));
    inhalt.append(sem);
    inhalt.append(await eigeneDateienKarte());
    inhalt.append(el('p', 'fusstext', 'Die Werkzeuge (Gutschein, Trainingsplan) laufen im Browser – Kundendaten werden dabei nicht hochgeladen. Online, also unter markvondaak-coaching.de, sind alle Links erreichbar.'));
  }

  if (Cockpit.bibTab === 'uebungen') {
    if (!Coach.liste.length) { inhalt.append(leerzustand('Nicht geladen', 'Die Übungsbibliothek konnte nicht geladen werden.')); return; }
    const suche = el('div', 'suche');
    suche.innerHTML = ikon('suche');
    const s = eingabe('search', Cockpit.bibSuche, { platzhalter: `${Coach.liste.length} Übungen durchsuchen` });
    suche.append(s);
    inhalt.append(suche);
    inhalt.append(auswahl([['', 'Alle Bereiche'], ...Coach.gruppen.map((g) => [g, g])], Cockpit.bibGruppe, (v) => { Cockpit.bibGruppe = v; liste(); }));
    const box = el('div'); box.style.marginTop = '12px';
    inhalt.append(box);
    const liste = () => {
      box.replaceChildren();
      const q = Cockpit.bibSuche.toLowerCase();
      const treffer = Coach.liste.filter((u) => (!Cockpit.bibGruppe || inGruppe(u, Cockpit.bibGruppe)) &&
        (!q || [u.name, u.gruppe, u.geraet].join(' ').toLowerCase().includes(q)));
      const k = karte(null);
      treffer.slice(0, 200).forEach((u) => {
        const z = zeileKnopf(u.name, [u.gruppe, u.geraet, (u.orte || []).map((o) => o === 'studio' ? 'Studio' : 'Zuhause').join('/')].filter(Boolean).join(' · '), null, () => uebungDetail(u));
        z.prepend(uebungMini(u));
        k.append(z);
      });
      if (!treffer.length) k.append(el('p', 'leise', 'Keine Treffer.'));
      box.append(k);
    };
    s.oninput = () => { Cockpit.bibSuche = s.value; liste(); };
    liste();
  }

  if (Cockpit.bibTab === 'rezepte') {
    let daten;
    try { daten = await fetch('../daten/rezepte.json').then((r) => r.json()); } catch (e) { inhalt.append(leerzustand('Nicht geladen', 'Die Rezepte konnten nicht geladen werden.')); return; }
    const k = karte(`${daten.rezepte.length} Meal-Prep-Rezepte`, 'ernaehrung');
    daten.rezepte.forEach((r) => k.append(zeileKnopf(r.name, `${r.kat} · ${r.kcal} kcal · ${r.e} g Eiweiß je Portion`, null, () => rezeptDetail(r))));
    inhalt.append(k);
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

function uebungDetail(u) {
  blattOeffnen(u.name, (inhalt) => {
    inhalt.append(el('p', 'leise', [u.gruppe, u.geraet, (u.orte || []).map((o) => o === 'studio' ? 'Studio' : 'Zuhause').join(' / ')].filter(Boolean).join(' · ')));
    inhalt.append(uebungBilder(u));
    if (u.schritte && u.schritte.length) {
      const k = karte('Ausführung');
      u.schritte.forEach((t, i) => { const z = el('div', 'schritt'); z.append(el('div', 'schritt__nr', String(i + 1)), el('div', 'schritt__text', t)); k.append(z); });
      inhalt.append(k);
    }
    if (u.tipp) { const h = el('div', 'hinweis'); h.append(el('div', 'hinweis__titel', 'Coaching-Tipp'), el('p', null, u.tipp)); inhalt.append(h); }
    inhalt.append(knopf('Übungsvideo suchen', 'knopf--zweit', () => oeffnenNeu('https://www.youtube.com/results?search_query=' + encodeURIComponent(u.name + ' Ausführung')), 'weiter'));
  });
}

function rezeptDetail(r) {
  blattOeffnen(r.name, (inhalt) => {
    const werte = el('div', 'werte');
    werte.append(wertKachel('Kalorien', zahl(r.kcal), 'kcal'), wertKachel('Eiweiß', zahl(r.e), 'g'), wertKachel('Kohlenhydrate', zahl(r.kh), 'g'), wertKachel('Fett', zahl(r.f), 'g'));
    inhalt.append(el('p', 'leise', `${r.portionen} Portionen · ${r.zeit} Min. · ${r.haltbar} Tage haltbar · Werte je Portion`), werte);
    const z = karte('Zutaten');
    (r.zutaten || []).forEach((x) => z.append(el('div', 'leise', `${zahl(x.m, x.m % 1 ? 1 : 0)} ${x.e} ${x.n}`)));
    inhalt.append(z);
    const s = karte('Zubereitung');
    (r.schritte || []).forEach((t, i) => { const e = el('div', 'schritt'); e.append(el('div', 'schritt__nr', String(i + 1)), el('div', 'schritt__text', t)); s.append(e); });
    inhalt.append(s);
    inhalt.append(knopf('Rezept an Klienten senden', 'knopf--zweit', () => teilen(
      `${r.name} (${r.portionen} Portionen)\n\nZutaten:\n${(r.zutaten || []).map((x) => `- ${zahl(x.m, x.m % 1 ? 1 : 0)} ${x.e} ${x.n}`).join('\n')}\n\nZubereitung:\n${(r.schritte || []).map((t, i) => `${i + 1}. ${t}`).join('\n')}\n\nJe Portion: ${r.kcal} kcal, ${r.e} g Eiweiß`, r.name), 'senden'));
  });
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
  inhalt.append(el('p', 'leise', 'Finanzen, Rechnungen, Belege und Pakete liegen nur in diesem Browser. Sichere sie regelmäßig und bewahre die Datei sicher auf – sie enthält Kundendaten.'));
}

async function sicherungHerunterladen() {
  const daten = await sicherungErstellen();
  dateiLaden(new File([JSON.stringify(daten)], `cockpit-sicherung-${heuteText()}.json`, { type: 'application/json' }));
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
    inhalt.append(feld('Besteuerung', klein, 'Deine Website-Preise enthalten Umsatzsteuer – dann gilt Regelbesteuerung.'));
    inhalt.append(feld('Umsatzsteuer-Voranmeldung', auswahl([['quartal', 'vierteljährlich'], ['monat', 'monatlich']], f.ustZeitraum, (v) => { f.ustZeitraum = v; }), 'Steht im Schreiben des Finanzamts.'));
    inhalt.append(abschnitt('Bankverbindung'));
    text('bank', 'Bank'); text('iban', 'IBAN'); text('bic', 'BIC');
    inhalt.append(abschnitt('Rechnungen & Fahrten'));
    const ziel = eingabe('number', f.zahlungsziel, { modus: 'numeric' }); ziel.oninput = () => { f.zahlungsziel = Number(ziel.value) || 0; };
    inhalt.append(feld('Standard-Zahlungsziel (Tage)', ziel));
    text('nummernPraefix', 'Kürzel der Rechnungsnummer', 'RE', 'Ergibt z. B. RE-2026-001. Die Nummern laufen pro Jahr fortlaufend.');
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
