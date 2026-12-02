// Prove della logica delle uscite dello studente (piano.mjs). Node, nessuna dipendenza:
//   node memecoin-desk/studente/piano.test.mjs
import {
  planStep, planError, simSell, simBuy, MAX_MISSING_TICKS, JUMP_CONFIRM,
} from "./piano.mjs";

let pass = 0, fail = 0;
const near = (a, b, tol = 1e-6) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(b));
function ok(cond, name) { if (cond) { pass++; } else { fail++; console.log("  FALLITA:", name); } }

const COSTS = { fee_pct_per_side: 2.25, fixed_usd_per_tx: 0.15 };
const T0 = Date.parse("2026-12-02T00:00:00Z");
function pos(extra = {}) {
  return {
    entry_price: 1, orig_qty: 1000, qty: 1000, sold_qty: 0, realized_usd: 0, cost_usd: 100,
    entry_liq_usd: 20000, last_liq_usd: 20000, last_price: 1, peak_price: 1, stop_price: null,
    trailing_active: false, missing_ticks: 0, anomaly_ticks: 0, next_target: 0, opened_at: "2026-12-02T00:00:00Z",
    plan: {}, ...extra,
  };
}
const step = (p, price, opts = {}) =>
  planStep({ costs: COSTS, pos: p, price, liq: "liq" in opts ? opts.liq : 20000,
    now: opts.now ?? T0 + 60000 });
// la posizione dopo un controllo, come la riscrive il database
const after = (p, r) => {
  const sold = r.sells.reduce((a, s) => a + s.qty, 0);
  return { ...p, ...r.marks, qty: p.qty - sold, next_target: r.next_target };
};

// --- la matematica di base ---
{
  const b = simBuy(COSTS, 100, 1, 20000);
  ok(b && b.qty > 0 && b.qty < 100, "simBuy: la quantita' e' sotto il nominale per costi e impatto");
  const s = simSell(COSTS, b.qty, 1, 20000);
  ok(s.proceeds < 100 && s.proceeds > 90, "simSell: andata e ritorno subito perde solo i costi");
}

// --- lo stop esce tutto il resto ---
{
  const r = step(pos({ plan: { stop_pct: 50 } }), 0.49);
  ok(r.closed && r.sells.length === 1 && r.sells[0].code === "STOP_LOSS", "stop: chiude tutto a -50%");
  ok(r.sells[0].qty === 1000, "stop: vende tutta la quantita' rimasta");
}

// --- un obiettivo: vendita parziale, la posizione resta aperta ---
{
  const r = step(pos({ plan: { targets: [{ gain_pct: 100, sell_pct: 50 }] } }), 2.0);
  ok(!r.closed && r.sells.length === 1 && r.sells[0].code === "TAKE_PARTIAL", "obiettivo: vendita parziale");
  ok(near(r.sells[0].qty, 500), "obiettivo: vende il 50% del lotto iniziale");
  ok(r.next_target === 1, "obiettivo: avanza al gradino dopo");
}

// --- piu' obiettivi nello stesso controllo (candela grande) ---
{
  const p = pos({ plan: { targets: [{ gain_pct: 50, sell_pct: 30 }, { gain_pct: 100, sell_pct: 30 }] } });
  const r = step(p, 2.5);
  ok(r.sells.length === 2, "due obiettivi raggiunti in un colpo = due vendite");
  ok(near(r.sells[0].qty, 300) && near(r.sells[1].qty, 300), "ogni obiettivo vende la sua quota del lotto iniziale");
  ok(!r.closed && r.next_target === 2, "resta aperta col 40% del lotto");
}

// --- l'ultimo obiettivo svuota: chiusura con TAKE_PROFIT ---
{
  const p = pos({ plan: { targets: [{ gain_pct: 50, sell_pct: 100 }] } });
  const r = step(p, 1.6);
  ok(r.closed && r.sells[0].code === "TAKE_PROFIT", "obiettivo che svuota = chiusura in profitto");
}

// --- luna: niente uscita a tempo, resta col solo trailing ---
{
  const old = T0 - 48 * 3600 * 1000; // aperta 48h fa, oltre ogni max_hold
  const p = pos({ opened_at: new Date(old).toISOString(),
    plan: { moon: true, max_hold_h: 6, trail_activate_pct: 100, trail_pct: 30, targets: [{ gain_pct: 50, sell_pct: 50 }] } });
  const r = step(p, 3.0, { now: T0 });
  ok(r.sells.length === 1 && r.sells[0].code === "TAKE_PARTIAL", "luna: vende la quota dell'obiettivo");
  ok(!r.closed && r.marks.trailing_active, "luna: il resto corre col trailing, nessuna uscita a tempo");
}

// --- il trailing protegge: sale sotto il massimo e poi scatta ---
{
  let p = pos({ plan: { trail_activate_pct: 50, trail_pct: 20 } });
  let r = step(p, 2.0); // attiva (sopra +50%), massimo 2.0, stop a 1.6
  ok(r.marks.trailing_active && near(r.marks.stop_price, 1.6), "trailing: attivato, stop sotto il massimo");
  p = { ...p, ...r.marks, qty: 1000, next_target: r.next_target };
  r = step(p, 1.59); // ricade sotto lo stop mobile
  ok(r.closed && r.sells[0].code === "TRAIL_STOP", "trailing: scatta quando il prezzo ricade");
}

// --- tempo: senza luna e senza obiettivi aperti, chiude dopo max_hold_h ---
{
  const old = T0 - 10 * 3600 * 1000;
  const p = pos({ opened_at: new Date(old).toISOString(), plan: { max_hold_h: 6 } });
  const r = step(p, 1.1, { now: T0 });
  ok(r.closed && r.sells[0].code === "TIME_STOP", "tempo: chiude il resto dopo le ore previste");
}

// --- prezzo mancante: dopo troppi controlli, vale zero (rug) ---
{
  const p = pos({ missing_ticks: MAX_MISSING_TICKS - 1 });
  const r = step(p, null);
  ok(r.closed && r.sells[0].code === "DATA_LOST" && r.sells[0].proceeds === 0, "pool sparita: posizione a zero");
  const r2 = step(pos({ missing_ticks: 0 }), null);
  ok(!r2.closed && r2.marks.missing_ticks === 1, "un solo prezzo mancante non chiude: aspetta");
}

// --- salto sospetto: un prezzo 25 volte l'ultimo in un colpo non si usa subito ---
{
  const p = pos({ plan: { targets: [{ gain_pct: 100, sell_pct: 100 }], stop_pct: 50 } });
  const r = step(p, 25);
  ok(!r.closed && r.sells.length === 0 && r.anomaly, "salto sospetto: nessuna vendita");
  ok(r.marks.anomaly_ticks === 1 && r.marks.peak_price === undefined,
    "salto sospetto: si conta e il massimo non si sposta");
}

// --- ...ma se il prezzo resta li' per 4 controlli di fila e' vero e si vende ---
{
  let p = pos({ plan: { targets: [{ gain_pct: 100, sell_pct: 100 }], stop_pct: 50 } });
  let r;
  for (let i = 1; i < JUMP_CONFIRM; i++) {
    r = step(p, 25);
    ok(r.sells.length === 0, `salto confermato: al controllo ${i} si aspetta ancora`);
    p = after(p, r);
  }
  r = step(p, 25);
  ok(r.closed && r.sells[0].code === "TAKE_PROFIT", "salto confermato: al 4o controllo si vende");
  ok(r.marks.anomaly_ticks === 0, "salto confermato: il conteggio riparte da zero");
}

// --- un prezzo normale dopo un salto azzera il conteggio (era un errore di lettura) ---
{
  let p = pos({ plan: { stop_pct: 50 } });
  p = after(p, step(p, 40));
  const r = step(p, 1.1);
  ok(r.marks.anomaly_ticks === 0 && r.marks.peak_price === 1.1, "lettura sbagliata dimenticata");
}

// --- crollo vero (rug): sotto lo stop di 10 volte, si vende dopo la conferma ---
{
  let p = pos({ plan: { stop_pct: 40 } });
  let r;
  for (let i = 1; i < JUMP_CONFIRM; i++) { r = step(p, 0.05); p = after(p, r); }
  ok(!r.closed, "crollo: i primi controlli aspettano");
  r = step(p, 0.05);
  ok(r.closed && r.sells[0].code === "STOP_LOSS", "crollo confermato: lo stop vende al prezzo vero");
}

// --- luna vera, a gradini: nessun tetto, si vende anche a +2.000% ---
{
  let p = pos({ plan: { stop_pct: 50, trail_activate_pct: 100, trail_pct: 35, moon: true,
    targets: [{ gain_pct: 100, sell_pct: 40 }, { gain_pct: 2000, sell_pct: 30 }] } });
  let r;
  for (const price of [3, 9, 22]) { r = step(p, price); p = after(p, r); }
  ok(r.sells.length === 1 && r.sells[0].code === "TAKE_PARTIAL" && near(r.sells[0].qty, 300),
    "luna: a 22 volte vende il gradino del +2.000%");
  ok(near(p.qty, 300) && !r.closed, "luna: il 30% del lotto corre ancora");
  r = step(p, 13);
  ok(r.closed && r.sells[0].code === "TRAIL_STOP", "luna: il trailing chiude il resto sotto il massimo");
  ok(r.sells[0].gain_pct > 1000, "luna: anche il resto esce con piu' di 10 volte");
}

// --- liquidita': zero vuol dire niente incasso; non indicata vale l'ultima nota ---
{
  const r = step(pos({ plan: { stop_pct: 50 } }), 0.4, { liq: 0 });
  ok(r.closed && r.sells[0].proceeds === 0, "pool svuotata: lo stop non incassa niente");
  const r2 = step(pos({ plan: { stop_pct: 50 } }), 0.4, { liq: null });
  ok(r2.sells[0].proceeds > 0 && r2.marks.last_liq_usd === 20000, "liquidita' non indicata: l'ultima nota");
}

// --- il piano si controlla prima di usarlo ---
{
  const good = { stop_pct: 35, trail_activate_pct: 80, trail_pct: 30, max_hold_h: 24, moon: true,
    targets: [{ gain_pct: 100, sell_pct: 40 }, { gain_pct: 300, sell_pct: 30 }] };
  ok(planError(good) === null && planError(null) === null && planError({}) === null, "piano buono: ok");
  ok(/stop_pct/.test(planError({ stop_pct: 0 })), "stop a zero: rifiutato");
  ok(/stop_pct/.test(planError({ stop_pct: "35" })), "stop scritto come testo: rifiutato");
  ok(/insieme/.test(planError({ trail_pct: 30 })), "trailing senza soglia di attivazione: rifiutato");
  ok(/gain_pct/.test(planError({ targets: [{ gain_pct: -5, sell_pct: 50 }] })), "gradino in perdita: rifiutato");
  ok(/sell_pct/.test(planError({ targets: [{ gain_pct: 50, sell_pct: 150 }] })), "vendere il 150%: rifiutato");
  ok(/moon/.test(planError({ moon: "si" })), "moon non vero/falso: rifiutato");
  ok(/10 gradini/.test(planError({ targets: Array(11).fill({ gain_pct: 10, sell_pct: 5 }) })),
    "troppi gradini: rifiutato");
  ok(/oggetto/.test(planError([1, 2])), "piano che non e' un oggetto: rifiutato");
}

console.log(`\nstudente/piano: ${pass} ok, ${fail} fallite`);
process.exit(fail ? 1 : 0);
