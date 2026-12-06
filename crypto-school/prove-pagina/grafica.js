const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
// Prova della grafica del campus su telefono e computer, senza rete e con un database finto: camera col dito
// e col mouse, qualità che segue gli fps, errori. Prima, in questa cartella:
// `npm i three@0.128.0 marked@4.3.0 dompurify@3.0.6`, poi `node grafica.js` (oppure `node grafica.js telefono`).
const ROOT = path.join(__dirname, '..', 'pagina'), S = __dirname;
const LIB = { 'three.min.js': S + '/node_modules/three/build/three.min.js', 'marked.min.js': S + '/node_modules/marked/marked.min.js', 'purify.min.js': S + '/node_modules/dompurify/dist/purify.min.js' };
const EX = S + '/node_modules/three/examples/js/';
const DOCS = { 'classe/programma': JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'programma.json'), 'utf8')) };
const DEVICES = {
  telefono: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  computer: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 },
};
const results = [];
const check = (name, ok, detail) => { results.push(ok); console.log((ok ? 'OK  ' : 'NO  ') + name + (detail ? '  · ' + detail : '')); };

async function open(b, which) {
  const p = await b.newPage(DEVICES[which]);
  const errs = [];
  p.on('console', (m) => { if (m.type() === 'error' && !/ERR_FAILED|ERR_ABORTED/.test(m.text())) errs.push(m.text()); });
  p.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message));
  await p.addInitScript((docs) => {
    const snap = (k) => ({ exists: k in docs, data: () => docs[k] });
    const db = { doc: (k) => ({ onSnapshot: (ok) => { setTimeout(() => ok(snap(k)), 50); return () => {}; } }),
      collection: () => ({ onSnapshot: (ok) => { setTimeout(() => ok({ docs: [] }), 60); return () => {}; }, doc: () => ({ set: async () => {} }) }) };
    window.claude = { use: async (name) => (name === 'db' ? db : null) };
  }, DOCS);
  await p.route('**/*', (r) => {
    const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com') return r.fulfill({ path: LIB[path.basename(u.pathname)], contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net' && u.pathname.includes('/examples/js/')) {
      const f = EX + u.pathname.split('/examples/js/')[1];
      return fs.existsSync(f) ? r.fulfill({ path: f, contentType: 'text/javascript' }) : r.fulfill({ status: 404, body: '' });
    }
    if (u.hostname === 'school.test') {
      const f = ROOT + decodeURIComponent(u.pathname);
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
      if (f.endsWith('.html')) {
        // the published artifact gets a viewport meta from its document skeleton: the local copy needs one too
        const html = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' + fs.readFileSync(f, 'utf8');
        return r.fulfill({ body: html, contentType: 'text/html; charset=utf-8' });
      }
      const ct = f.endsWith('.js') ? 'text/javascript; charset=utf-8' : f.endsWith('.webp') ? 'image/webp' : undefined;
      return r.fulfill({ path: f, contentType: ct });
    }
    return r.abort();
  });
  await p.goto('http://school.test/scuola-cripto.html');
  await p.waitForFunction(() => window.Campus && Campus.ctx && Campus.render && Campus.render.renderer, null, { timeout: 30000 });
  await p.evaluate(() => { if (Campus.gioco && Campus.gioco.enterCampus) Campus.gioco.enterCampus(); });
  await p.waitForTimeout(1500);
  await p.evaluate(() => document.getElementById('campus-stage').scrollIntoView({ block: 'center' }));
  await p.waitForTimeout(500);
  return { p, errs };
}

const state = (p) => p.evaluate(() => {
  const s = Campus.render._state(), P = s.position, T = s.target, o = { x: P.x - T.x, y: P.y - T.y, z: P.z - T.z };
  const d = Math.hypot(o.x, o.y, o.z);
  return { mode: s.mode, yaw: Math.atan2(o.x, o.z) * 180 / Math.PI, el: Math.asin(o.y / d) * 180 / Math.PI, dist: d, T, scrollY: scrollY,
    touchAction: Campus.render.renderer.domElement.style.touchAction, quality: Campus.render.quality, prStep: s.prStep, pr: s.pixelRatio, hand: s.hand,
    w: Campus.ctx.size.w, h: Campus.ctx.size.h };
});
const angle = (a) => ((a + 540) % 360) - 180;

async function touchDrag(cdp, fingers, steps, ms) {
  // fingers: [[x0, y0, x1, y1], ...]
  const at = (i) => fingers.map(([x0, y0, x1, y1], id) => ({ x: x0 + ((x1 - x0) * i) / steps, y: y0 + ((y1 - y0) * i) / steps, id }));
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: at(0) });
  for (let i = 1; i <= steps; i++) {
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: at(i) });
    await new Promise((r) => setTimeout(r, ms / steps));
  }
  await new Promise((r) => setTimeout(r, 150));   // the finger rests before lifting: no flick
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
}

async function phone(b) {
  const { p, errs } = await open(b, 'telefono');
  await p.waitForTimeout(4000);
  const q = await state(p);
  check('telefono: parte in qualità media con le ombre', q.quality === 'medium', 'qualità ' + q.quality);
  // keep the level fixed for the gestures: the software GPU of the test is far slower than a real phone
  await p.evaluate(() => Campus.render.setQuality('medium'));
  const cdp = await p.context().newCDPSession(p);
  const box = await p.evaluate(() => { const r = document.querySelector('#campus-stage canvas').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;

  const s0 = await state(p);
  await touchDrag(cdp, [[cx, cy + 60, cx + 3, cy - 90]], 10, 300);
  await p.waitForTimeout(600);
  const s1 = await state(p);
  check('regia: un trascinamento su e giù fa scorrere la pagina', s1.scrollY > s0.scrollY + 40 && s1.mode === 'regia', `scroll ${Math.round(s0.scrollY)} → ${Math.round(s1.scrollY)}, modo ${s1.mode}`);
  await p.evaluate(() => document.getElementById('campus-stage').scrollIntoView({ block: 'center' }));
  await p.waitForTimeout(400);
  const box2 = await p.evaluate(() => { const r = document.querySelector('#campus-stage canvas').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const ax = box2.x + box2.w / 2, ay = box2.y + box2.h / 2;

  // the director moves the view by itself (it tracks people): the jump is measured between the last frame
  // in regia and the first one in libera, not between two moments a second apart
  await p.evaluate(() => { const g = (window.__grab = { last: null, first: null }); const tick = () => { const s = Campus.render._state();
    if (s.mode === 'regia') g.last = s.target; else if (!g.first) g.first = s.target; if (!g.first) requestAnimationFrame(tick); }; tick(); });
  await touchDrag(cdp, [[ax - 60, ay, ax + 60, ay + 3]], 10, 300);
  await p.waitForTimeout(700);
  const a1 = await state(p), grab = await p.evaluate(() => window.__grab);
  const jump = grab.last && grab.first ? Math.hypot(grab.first.x - grab.last.x, grab.first.z - grab.last.z) : NaN;
  check('regia: un trascinamento di lato prende la camera (Libera)', a1.mode === 'libera' && a1.touchAction === 'none', 'modo ' + a1.mode);
  check('il centro della vista non salta quando si prende la camera', jump < 0.6, 'spostamento ' + jump.toFixed(2) + ' m');

  await touchDrag(cdp, [[ax - 0.25 * a1.w, ay, ax + 0.25 * a1.w, ay]], 12, 400);
  await p.waitForTimeout(700);
  const a2 = await state(p);
  const handTurn = (a2.hand.yaw - a1.hand.yaw) * 180 / Math.PI, seen = angle(a2.yaw - a1.yaw);
  check('mezza larghezza di trascinamento a destra = 90° di giro', Math.abs(handTurn + 90) < 4 && Math.abs(seen - handTurn) < 3, `giro ${handTurn.toFixed(1)}°, camera ${seen.toFixed(1)}°`);

  await touchDrag(cdp, [[ax, ay - 60, ax, ay + 60]], 10, 300);
  await p.waitForTimeout(600);
  const a3 = await state(p);
  const tilt = (a3.hand.el - a2.hand.el) * 180 / Math.PI, tiltWant = 120 / a2.h * 1.2 * 180 / Math.PI;
  check('libera: giù col dito alza la camera, la pagina resta ferma', Math.abs(tilt - tiltWant) < 2 && Math.abs(a3.scrollY - a2.scrollY) < 2, `inclinazione +${tilt.toFixed(1)}° (attesa +${tiltWant.toFixed(1)}°)`);

  await touchDrag(cdp, [[ax - 50, ay, ax + 30, ay], [ax + 50, ay, ax + 130, ay]], 12, 400);
  await p.waitForTimeout(700);
  const a4 = await state(p);
  const moved = Math.hypot(a4.T.x - a3.T.x, a4.T.z - a3.T.z), moveWant = 80 * 2 * a3.dist * Math.tan(21 * Math.PI / 180) / a3.h;
  check('libera: due dita insieme spostano la vista senza girarla', Math.abs(moved - moveWant) < 0.25 * moveWant && Math.abs(angle(a4.yaw - a3.yaw)) < 2,
    `spostamento ${moved.toFixed(2)} m (atteso ${moveWant.toFixed(2)}), giro ${angle(a4.yaw - a3.yaw).toFixed(1)}°`);

  await touchDrag(cdp, [[ax - 100, ay, ax - 40, ay], [ax + 100, ay, ax + 40, ay]], 12, 400);
  await p.waitForTimeout(700);
  const a5 = await state(p);
  // the camera stops at 90 m (DIST_MAX in render.js): from a far start the pinch reaches the limit
  check('libera: stringere due dita allontana la camera', a5.dist > Math.min(a4.dist * 1.8, 89.5), `distanza ${a4.dist.toFixed(1)} → ${a5.dist.toFixed(1)} m`);
  await touchDrag(cdp, [[ax - 40, ay, ax - 100, ay], [ax + 40, ay, ax + 100, ay]], 12, 400);
  await p.waitForTimeout(700);
  const a6 = await state(p);
  check('libera: allargare due dita avvicina la camera', a6.dist < a5.dist * 0.6, `distanza ${a5.dist.toFixed(1)} → ${a6.dist.toFixed(1)} m`);

  // a quick flick keeps turning for a moment, then stops
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: ax - 60, y: ay, id: 0 }] });
  for (let i = 1; i <= 6; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: ax - 60 + i * 20, y: ay, id: 0 }] }); await new Promise((r) => setTimeout(r, 16)); }
  const f0 = await state(p);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await p.waitForTimeout(1200);
  const f1 = await state(p);
  await p.waitForTimeout(800);
  const f2 = await state(p);
  check('un colpo veloce continua a girare un poco e poi si ferma', angle(f1.yaw - f0.yaw) < -3 && Math.abs(angle(f2.yaw - f1.yaw)) < 0.5, `dopo il dito ${angle(f1.yaw - f0.yaw).toFixed(1)}°, poi ${angle(f2.yaw - f1.yaw).toFixed(2)}°`);

  await p.evaluate(() => Campus.render.setCameraMode('regia'));
  await p.waitForTimeout(300);
  const r0 = await state(p);
  check('il pulsante Regia ridà la pagina al dito su e giù', r0.mode === 'regia' && r0.touchAction === 'pan-y', 'touch-action ' + r0.touchAction);
  const pr = await p.evaluate(() => Campus.render.renderer.getPixelRatio());
  check('telefono: nitidezza fino a 2 pixel per punto', pr >= 1.19, 'pixel ratio ' + pr);
  check('telefono: nessun errore', errs.length === 0, errs.slice(0, 3).join(' | '));
  await p.screenshot({ path: S + '/grafica-telefono.png' });
  await p.close();
}

async function adaptive(b) {
  const { p, errs } = await open(b, 'computer');
  const run = (fps, s) => p.evaluate(([f, t]) => { Campus.render._simulateFps(f, t); const st = Campus.render._state(); return { q: Campus.render.quality, step: st.prStep, pr: st.pixelRatio }; }, [fps, s]);
  await p.evaluate(() => Campus.render.setQuality('auto'));
  const capped = await run(30, 30);
  check('30 fps fissi (risparmio batteria) non abbassano niente', capped.q === 'medium' && capped.step === 0, JSON.stringify(capped));
  const slow = await run(20, 3.8);
  check('fps bassi: scende prima la risoluzione, non il livello', slow.q === 'medium' && slow.step === 1, JSON.stringify(slow));
  const slower = await run(15, 30);
  check('fps sempre bassissimi: alla fine un solo passo giù di livello', slower.q === 'low', JSON.stringify(slower));
  const fast = await run(60, 40);
  check('dopo un passo giù il livello non risale da solo', fast.q === 'low', JSON.stringify(fast));
  check('computer: nessun errore', errs.length === 0, errs.slice(0, 3).join(' | '));
  await p.close();
}

async function desktop(b) {
  const { p, errs } = await open(b, 'computer');
  await p.evaluate(() => Campus.render.setQuality('medium'));
  const box = await p.evaluate(() => { const r = document.querySelector('#campus-stage canvas').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
  const w0 = await state(p);
  await p.mouse.move(cx, cy); await p.mouse.wheel(0, 300); await p.waitForTimeout(500);
  const w1 = await state(p);
  check('regia: la rotella sopra la scena fa scorrere la pagina', w1.mode === 'regia' && w1.scrollY > w0.scrollY, `scroll ${Math.round(w0.scrollY)} → ${Math.round(w1.scrollY)}`);
  await p.evaluate(() => document.getElementById('campus-stage').scrollIntoView({ block: 'center' }));
  await p.waitForTimeout(300);
  const box2 = await p.evaluate(() => { const r = document.querySelector('#campus-stage canvas').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const ax = box2.x + box2.w / 2, ay = box2.y + box2.h / 2;
  const drag = async (x0, x1) => {
    await p.mouse.move(x0, ay); await p.mouse.down();
    for (let i = 1; i <= 10; i++) { await p.mouse.move(x0 + ((x1 - x0) * i) / 10, ay); await p.waitForTimeout(16); }
    await p.waitForTimeout(150); await p.mouse.up(); await p.waitForTimeout(600);
  };
  await drag(ax - 60, ax + 60);
  const m1 = await state(p);
  check('mouse: trascinare in regia prende la camera (Libera)', m1.mode === 'libera', 'modo ' + m1.mode);
  await drag(ax - 100, ax + 100);
  const m2 = await state(p);
  const turn = (m2.hand.yaw - m1.hand.yaw) * 180 / Math.PI, want = -200 / m1.w * 180;
  check('mouse: il giro è proporzionale al gesto', Math.abs(turn - want) < 3, `giro ${turn.toFixed(1)}° (atteso ${want.toFixed(1)}°)`);
  await p.mouse.move(ax, ay); await p.mouse.wheel(0, 400); await p.waitForTimeout(600);
  const m3 = await state(p);
  check('libera: la rotella allontana e avvicina la camera', m3.dist > m2.dist * 1.3, `distanza ${m2.dist.toFixed(1)} → ${m3.dist.toFixed(1)} m`);
  check('computer: nessun errore', errs.length === 0, errs.slice(0, 3).join(' | '));
  await p.screenshot({ path: S + '/grafica-computer.png' });
  await p.close();
}

(async () => {
  const b = await chromium.launch();
  const only = process.argv[2];
  try {
    if (!only || only === 'telefono') await phone(b);
    if (!only || only === 'computer') { await desktop(b); await adaptive(b); }
  } finally { await b.close(); }
  const bad = results.filter((x) => !x).length;
  console.log(`\n${results.length - bad}/${results.length} prove passate`);
  process.exit(bad ? 1 : 0);
})();
