// Erzeugt personal-training/kopf-schlaegt-kalorien-seminar/arbeitsblatt.pdf aus _arbeitsblatt.html.
//
//     node tools/arbeitsblatt.pdf.js
//
// Braucht Playwright mit Chromium. Die Quelle `_arbeitsblatt.html` wird vom
// Build nicht veröffentlicht (Dateien mit „_“ am Anfang bleiben draußen),
// nur das fertige PDF.
const path = require('path');
const { pathToFileURL } = require('url');
const { chromium } = require('playwright');

const ordner = path.join(__dirname, '..', 'personal-training', 'kopf-schlaegt-kalorien-seminar');

(async () => {
  const browser = await chromium.launch();
  const seite = await browser.newPage();
  await seite.goto(pathToFileURL(path.join(ordner, '_arbeitsblatt.html')).href);
  await seite.evaluate(() => document.fonts.ready);
  await seite.pdf({ path: path.join(ordner, 'arbeitsblatt.pdf'), printBackground: true, preferCSSPageSize: true });
  await browser.close();
  console.log(path.join(ordner, 'arbeitsblatt.pdf'));
})();
