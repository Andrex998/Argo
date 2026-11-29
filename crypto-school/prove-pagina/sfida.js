const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
// Prova della sezione «La sfida» senza rete e con un database finto: prima, in questa cartella,
// `npm i three@0.128.0 marked@4.3.0 dompurify@3.0.6`, poi `node sfida.js`.
const ROOT = path.join(__dirname, '..', 'pagina'), S = __dirname;
const LIB = { 'three.min.js': S + '/node_modules/three/build/three.min.js', 'marked.min.js': S + '/node_modules/marked/marked.min.js', 'purify.min.js': S + '/node_modules/dompurify/dist/purify.min.js' };
const pos = (symbol, side, entry, marginPct, liq, stop) => ({ id: 'x', symbol, side, units: 10000 * marginPct / 100 * 10 / entry, entry, margin: 10000 * marginPct / 100, stop, target: null, liquidazione: liq });
const DOCS = {
  'classe/programma': JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'programma.json'), 'utf8')),
  'prova/oro': { ordine: { mercato: 'XAU/USD', lato: 'long', lotti: 2, conto: 10000, leva: 100, apre_dal_utc: '2026-11-29 23:00:00' }, stato: 'aperta', entrata: 3660, prezzo: 3670, prezzo_utc: '2026-11-30 00:00:00',
    profitto: 1920, capitale: 11920, massimo: 3672, minimo: 3657, aggiornata_utc: '2026-11-30 01:00:00',
    piano: { once: 200, dollari_per_dollaro: 200, valore: 732000, margine: 7320, costo_spread: 80, leva_sul_conto: 73.2, prezzo_stop_out: 3628.7 },
    storico: { periodo: 'dal 2023', giorni: 1011, entro_1_pct: 33, entro_5_pct: 63, in_guadagno_5_pct: 34 } },
  'motore/giudizio': { prices: { BTC: 62000, SOL: 66, TRX: 0.3 }, prices_at: '2026-11-30 05:50:00', wallets: {} },
};
const GARA = { 'p-1': { finita: false, aperta_alle: '2026-11-29 06:00:00', stato: { scadenza_utc: '2099-12-06 20:00:00', leva: 10, wallets: {
  falco: { cash: 9984.5, positions: [pos('BTC', 'long', 60000, 100, 54300, 57000)], closed: [] },          // +3,33% x10
  tartaruga: { cash: 9998.4, positions: [pos('SOL', 'short', 70, 10, 76.65, null)], closed: [] },
  spazzino: { cash: 8969, positions: [], closed: [{ symbol: 'TRX', side: 'long', entry: 0.3, exit: 0.2715, exit_reason: 'liquidazione', pnl: -1031, margin: 1000 }] },
  ragioniere: { cash: 10000, positions: [], closed: [] } } } } };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
  const errs = []; p.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message));
  await p.addInitScript(([docs, gara]) => {
    const snap = (k) => ({ exists: k in docs, data: () => docs[k] });
    const db = { doc: (k) => ({ onSnapshot: (ok) => { setTimeout(() => ok(snap(k)), 50); return () => {}; } }),
                 collection: (c) => ({ onSnapshot: (ok) => { const m = c === 'gara' ? gara : {}; setTimeout(() => ok({ docs: Object.entries(m).map(([id, d]) => ({ id, exists: true, data: () => d })) }), 60); return () => {}; }, doc: () => ({ set: async () => {} }) }) };
    window.claude = { use: async (name) => (name === 'db' ? db : null) };
  }, [DOCS, GARA]);
  await p.route('**/*', (r) => {
    const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com') return r.fulfill({ path: LIB[path.basename(u.pathname)], contentType: 'text/javascript; charset=utf-8' });
    if (u.hostname === 'school.test') { const f = ROOT + decodeURIComponent(u.pathname); const ct = f.endsWith('.js') ? 'text/javascript; charset=utf-8' : f.endsWith('.html') ? 'text/html; charset=utf-8' : f.endsWith('.webp') ? 'image/webp' : undefined; return fs.existsSync(f) ? r.fulfill({ path: f, contentType: ct }) : r.fulfill({ status: 404, body: '' }); }
    return r.abort();
  });
  await p.goto('http://school.test/scuola-cripto.html'); await p.waitForTimeout(4000);
  const got = await p.evaluate(() => {
    const box = document.getElementById('sfida-section'), rows = [...document.querySelectorAll('#sfida tbody tr')].map((tr) => tr.innerText.replace(/\s+/g, ' '));
    return { hidden: box.hidden, rows, wide: document.documentElement.scrollWidth > document.documentElement.clientWidth };
  });
  const gold = await p.evaluate(async () => {
    const box = document.getElementById('oro-section'), inp = document.getElementById('oro-prezzo'), out = [];
    for (const v of ['3700', '3.700', '3654,5', '3654.5', '3600']) { inp.value = v; inp.dispatchEvent(new Event('input')); out.push(document.getElementById('oro-esito').textContent); }
    return { hidden: box.hidden, text: box.innerText.replace(/\s+/g, ' ').slice(0, 400), out };
  });
  const first = got.rows[0] || '', last = got.rows[got.rows.length - 1] || '';
  const checks = { 'la sfida si vede con quattro righe': !got.hidden && got.rows.length === 4,
                   'in testa chi guadagna di più (Falco, +3.317,83)': /Falco/.test(first) && /3\.317,83/.test(first),
                   'in coda chi è stato liquidato': /Spazzino/.test(last) && /liquidata/i.test(last),
                   'chi non ha aperto è detto': got.rows.some((r) => /Ragioniere/.test(r) && /non ha aperto/.test(r)),
                   'la prova sull’oro si vede con profitto e chiusura forzata': !gold.hidden && /1\.920,00/.test(gold.text) && /3\.628,70/.test(gold.text),
                   'il prezzo scritto a mano dà il conto giusto': /\+7\.920,00/.test(gold.out[0]) && gold.out[1] === gold.out[0] && /−1\.180,00/.test(gold.out[2]) && gold.out[3] === gold.out[2] && /chiuso tutto/.test(gold.out[4]),
                   'nessuno scorrimento orizzontale': !got.wide, 'nessun errore della pagina': errs.length === 0 };
  let fail = 0; for (const [k, v] of Object.entries(checks)) { console.log(v ? 'OK  ' : 'FAIL', k); if (!v) fail++; }
  if (fail) console.log(JSON.stringify(got, null, 1), JSON.stringify(gold, null, 1), errs);
  await p.locator('#sfida').screenshot({ path: S + '/sfida.png' });
  await b.close(); process.exit(fail ? 1 : 0);
})();
