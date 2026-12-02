/* =========================================================================
   FitLine-Cockpit — Start, Bereiche, Einstellungen
   Wellness 4 You Wolfsburg (Inhaber Mark von Daak). Gleicher Aufbau wie das
   Coach-Cockpit, eigene Datenbank „fitline-cockpit“ auf diesem Gerät.
   ========================================================================= */
'use strict';

/* --- Farbmodus ---------------------------------------------------------- */
const MODUS_SCHLUESSEL = 'fitline.modus';
const Modus = {
  gewaehlt() {
    try { return localStorage.getItem(MODUS_SCHLUESSEL) || 'system'; } catch (e) { return 'system'; }
  },
  anwenden() {
    const wahl = this.gewaehlt();
    const dunkel = wahl === 'dunkel' || (wahl === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.dataset.theme = dunkel ? 'dark' : 'light';
    const marke = document.querySelector('meta[name="theme-color"]');
    if (marke) marke.setAttribute('content', dunkel ? '#0B1218' : '#FFFFFF');
  },
  setzen(wahl) {
    try {
      if (wahl === 'system') localStorage.removeItem(MODUS_SCHLUESSEL);
      else localStorage.setItem(MODUS_SCHLUESSEL, wahl);
    } catch (e) { /* gilt dann nur für diese Sitzung */ }
    this.anwenden();
  }
};

/* --- Bereiche (Tabs) ---------------------------------------------------- */
const ANSICHTEN = {
  cockpit: { titel: 'FitLine-Cockpit', zeichnen: cockpitZeichnen },
  kunden: { titel: 'Kunden', zeichnen: kundenBereich },
  finanzen: { titel: 'Finanzen', zeichnen: finanzenZeichnen },
  bibliothek: { titel: 'Bibliothek', zeichnen: bibliothekZeichnen }
};
let aktuelleAnsicht = 'cockpit';
let zeichenLauf = 0;

/** Zeichnet den aktuellen Bereich neu. Ältere, noch laufende Durchgänge verwerfen ihr Ergebnis. */
async function zeichnen() {
  const lauf = ++zeichenLauf;
  const inhalt = document.getElementById('inhalt');
  const box = document.createDocumentFragment();
  const ansicht = ANSICHTEN[aktuelleAnsicht];
  try { await ansicht.zeichnen(box); } catch (e) { console.error(e); box.append(leerzustand('Fehler', 'Dieser Bereich konnte nicht geladen werden.')); }
  if (lauf !== zeichenLauf) return;
  document.getElementById('titel').textContent = ansicht.titel;
  document.getElementById('untertitel').textContent = `${Firma.daten.name} · FitLine`;
  inhalt.replaceChildren(box);
  document.querySelectorAll('.tabs .tab').forEach((t) => t.setAttribute('aria-selected', String(t.dataset.ansicht === aktuelleAnsicht)));
}

function ansichtWechseln(id) {
  if (!ANSICHTEN[id]) return;
  aktuelleAnsicht = id;
  try { sessionStorage.setItem('fitline.ansicht', id); } catch (e) { /* egal */ }
  window.scrollTo(0, 0);
  zeichnen();
}

/* --- Einstellungen ------------------------------------------------------ */
function einstellungenBlatt() {
  blattOeffnen('Einstellungen', (inhalt) => {
    inhalt.append(abschnitt('Darstellung'));
    const modus = el('div', 'modus');
    [['hell', 'Hell', 'sonne'], ['dunkel', 'Dunkel', 'mond'], ['system', 'System', 'system']].forEach(([id, name, ik]) => {
      const b = el('button'); b.type = 'button';
      b.innerHTML = ikon(ik); b.append(document.createTextNode(name));
      b.setAttribute('aria-pressed', String(Modus.gewaehlt() === id));
      b.onclick = () => { Modus.setzen(id); modus.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); };
      modus.append(b);
    });
    inhalt.append(modus);
    cockpitEinstellungen(inhalt);
    inhalt.append(el('p', 'fusstext mitte', `FitLine-Cockpit · Version 1.0 · Katalog ${datumDe(Katalog.stand) || '–'}`));
  }, { beimSchliessen: zeichnen });
}

/* --- Start -------------------------------------------------------------- */
async function starten() {
  Modus.anwenden();
  window.matchMedia('(prefers-color-scheme: dark)')
    .addEventListener('change', () => { if (Modus.gewaehlt() === 'system') Modus.anwenden(); });

  document.getElementById('einstellungen-auf').onclick = einstellungenBlatt;
  document.querySelectorAll('.tabs .tab').forEach((t) => { t.onclick = () => ansichtWechseln(t.dataset.ansicht); });
  try { const a = sessionStorage.getItem('fitline.ansicht'); if (a && ANSICHTEN[a]) aktuelleAnsicht = a; } catch (e) { /* egal */ }
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});

  if (!('indexedDB' in window)) {
    document.getElementById('inhalt').append(leerzustand('Nicht unterstützt',
      'Dieser Browser kann keine Daten speichern. Bitte einen aktuellen Browser ohne privates Fenster verwenden.'));
    return;
  }
  await Promise.all([Firma.laden(), Katalog.laden()]);
  await zeichnen();

  offlineUndUpdates('sw.js');
}

starten();
