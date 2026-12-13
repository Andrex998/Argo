// Lo studente memecoin: la logica pura delle uscite di una posizione, con piano per singola
// operazione. Niente rete, niente database: si prova da sola (piano.test.mjs). La stessa
// matematica e' ricopiata in SQL (02-funzioni.sql, studente_exits) e gira ogni 15 secondi;
// prova-sql.sh la prova sul database.
//
// Il proprietario vuole uno studente con libero arbitrio che, quando e' in profitto, sappia
// "quando vendere, quanto vendere, e quando lasciare correre fino alla luna". Qui sotto:
//  - stop: esce tutto il resto se il prezzo scende al livello di stop;
//  - obiettivi (targets): vendite PARZIALI, "quanto" a ogni gradino di guadagno;
//  - trailing: lo stop sale sotto il massimo, per proteggere il guadagno;
//  - luna (moon): dopo gli obiettivi, il resto resta con il solo trailing, senza tempo;
//  - tempo: se non e' "luna", chiude il resto dopo max_hold_h.

export const num = (x) => {
  if (x === null || x === undefined || x === "") return null;
  const n = Number(x);
  return Number.isFinite(n) ? n : null;
};

// Come simSell del desk: impatto da pool a prodotto costante, poi commissione e costo fisso.
// Con liquidita' zero non si incassa niente.
export function simSell(costs, qty, price, liq) {
  const gross = qty * price;
  if (!(gross > 0)) return { proceeds: 0, costs: 0, gross: 0 };
  const Y = liq != null && liq > 0 ? liq / 2 : 0;
  const after = Y > 0 ? gross / (1 + gross / Y) : 0;
  const fee = (after * (costs.fee_pct_per_side || 0)) / 100;
  const proceeds = Math.max(0, after - fee - (costs.fixed_usd_per_tx || 0));
  return { proceeds, costs: gross - proceeds, gross };
}

// Come simBuy del desk: dal budget toglie commissione e costo fisso, poi l'impatto sul prezzo.
export function simBuy(costs, budget, price, liq) {
  if (!(budget >= 1) || price == null || liq == null) return null;
  const fee = (budget * (costs.fee_pct_per_side || 0)) / 100;
  const net = budget - fee - (costs.fixed_usd_per_tx || 0);
  if (!(net > 0)) return null;
  const Y = liq / 2;
  const qty = net / price / (1 + net / Y);
  return { cost_usd: budget, qty, entry_costs_usd: budget - qty * price };
}

// DexScreener risponde ma la moneta non c'e' piu' per ~30 minuti (un controllo ogni 15 s):
// la pool e' sparita, la posizione vale zero. Se invece DexScreener non risponde affatto, il
// controllo si salta e non si conta niente (lo decide chi chiama planStep).
export const MAX_MISSING_TICKS = 120;
// Un prezzo 5 volte sopra o sotto l'ultimo buono, in un solo controllo, e' sospetto: si
// aspetta. Se si ripete per 4 controlli di fila (circa un minuto) e' vero e si usa.
export const JUMP_X = 5;
export const JUMP_CONFIRM = 4;
export const MAX_TARGETS = 10;

const isNum = (x) => typeof x === "number" && Number.isFinite(x);

// Controlla un piano prima di usarlo: null se va bene, altrimenti cosa non va (come
// studente_piano_errore in SQL). Le chiavi sconosciute si ignorano.
export function planError(plan) {
  if (plan == null) return null;
  if (typeof plan !== "object" || Array.isArray(plan)) return "il piano deve essere un oggetto";
  const has = (k) => Object.prototype.hasOwnProperty.call(plan, k);
  const bad = (k, ok) => has(k) && !(isNum(plan[k]) && ok(plan[k]));
  if (bad("stop_pct", (v) => v > 0 && v < 100)) return "stop_pct: un numero tra 0 e 100 (es. 35)";
  if (bad("trail_pct", (v) => v > 0 && v < 100)) return "trail_pct: un numero tra 0 e 100";
  if (bad("trail_activate_pct", (v) => v >= 0)) return "trail_activate_pct: un numero da 0 in su";
  if (has("trail_pct") !== has("trail_activate_pct")) {
    return "trail_pct e trail_activate_pct vanno insieme";
  }
  if (bad("max_hold_h", (v) => v > 0)) return "max_hold_h: ore, un numero sopra 0";
  if (has("moon") && typeof plan.moon !== "boolean") return "moon: true o false";
  if (bad("stop_price", (v) => v > 0)) return "stop_price: un prezzo sopra 0";
  if (has("targets")) {
    if (!Array.isArray(plan.targets)) return "targets: una lista di gradini";
    if (plan.targets.length > MAX_TARGETS) return `targets: al massimo ${MAX_TARGETS} gradini`;
    for (const t of plan.targets) {
      const ok = t && typeof t === "object" && !Array.isArray(t);
      if (!ok || !isNum(t.gain_pct) || !(t.gain_pct > 0)) {
        return "ogni gradino vuole gain_pct sopra 0";
      }
      if (!isNum(t.sell_pct) || !(t.sell_pct > 0 && t.sell_pct <= 100)) {
        return "ogni gradino vuole sell_pct tra 0 e 100";
      }
    }
  }
  return null;
}

// Un controllo di una posizione aperta, quando DexScreener ha risposto. `price` null o zero:
// la moneta non c'era nella risposta. `liq` null: liquidita' non indicata, vale l'ultima nota.
// targets: [{gain_pct, sell_pct}] ordinati per gain_pct crescente. sell_pct = % della quantita'
// INIZIALE da vendere a quel gradino. next_target = indice del prossimo gradino da raggiungere.
export function planStep({ costs, pos, price, liq, now }) {
  const entry = num(pos.entry_price);
  const plan = pos.plan || {};
  const targets = Array.isArray(plan.targets) ? plan.targets : [];
  const nextTarget0 = pos.next_target || 0;

  // Prezzo mancante: si conta, non si inventa. Dopo troppi controlli, la posizione vale zero.
  if (price == null || !(price > 0)) {
    const miss = (num(pos.missing_ticks) || 0) + 1;
    if (miss >= MAX_MISSING_TICKS) {
      return {
        marks: { missing_ticks: miss, last_value_usd: 0 },
        sells: [{ qty: num(pos.qty), proceeds: 0, costs: 0, code: "DATA_LOST", gain_pct: -100,
          reason: `la moneta manca da ${miss} controlli: la pool e' sparita, posizione a zero` }],
        closed: true,
        next_target: nextTarget0,
      };
    }
    return { marks: { missing_ticks: miss }, sells: [], closed: false, next_target: nextTarget0 };
  }

  // Salto sospetto rispetto all'ultimo prezzo buono: si aspetta la conferma.
  const last = num(pos.last_price) ?? entry;
  if (price > last * JUMP_X || price < last / JUMP_X) {
    const jumps = (num(pos.anomaly_ticks) || 0) + 1;
    if (jumps < JUMP_CONFIRM) {
      return { marks: { anomaly_ticks: jumps, missing_ticks: 0 }, sells: [], closed: false,
        next_target: nextTarget0, anomaly: true };
    }
  }

  let qty = num(pos.qty);
  const peak = Math.max(num(pos.peak_price) ?? entry, price);
  let stop = num(pos.stop_price);
  let trailing = !!pos.trailing_active;
  let nextTarget = nextTarget0;
  const liqEff = liq != null && liq >= 0 ? liq : (num(pos.last_liq_usd) ?? num(pos.entry_liq_usd));
  const marks = () => ({ last_price: price, last_liq_usd: liqEff, peak_price: peak, stop_price: stop,
    trailing_active: trailing, missing_ticks: 0, anomaly_ticks: 0 });

  // Stop iniziale dal piano, se non ancora impostato.
  if (stop == null && plan.stop_pct != null) stop = entry * (1 - plan.stop_pct / 100);

  // Trailing: si attiva sopra una certa salita, poi lo stop segue il massimo.
  if (plan.trail_activate_pct != null && plan.trail_pct != null) {
    if (!trailing && price >= entry * (1 + plan.trail_activate_pct / 100)) trailing = true;
    if (trailing) {
      const trail = peak * (1 - plan.trail_pct / 100);
      stop = stop != null ? Math.max(stop, trail) : trail;
    }
  }

  const gainPct = (price / entry - 1) * 100;

  // 1) Stop: esce tutto il resto.
  if (stop != null && price <= stop) {
    const s = simSell(costs, qty, price, liqEff);
    const code = trailing ? "TRAIL_STOP" : "STOP_LOSS";
    return {
      marks: marks(),
      sells: [{ qty, proceeds: s.proceeds, costs: s.costs, code, gain_pct: Number(gainPct.toFixed(1)),
        reason: `${trailing ? "trailing stop" : "stop"}: prezzo ${gainPct.toFixed(1)}% dall'ingresso` }],
      closed: true,
      next_target: nextTarget,
    };
  }

  // 2) Obiettivi: vendite parziali, anche piu' gradini nello stesso controllo (candela grande).
  const sells = [];
  const origQty = num(pos.orig_qty) || qty;
  while (nextTarget < targets.length && qty > 0) {
    const t = targets[nextTarget];
    if (price < entry * (1 + (num(t.gain_pct) || 0) / 100)) break;
    let sellQty = origQty * ((num(t.sell_pct) || 0) / 100);
    sellQty = Math.min(sellQty, qty);
    nextTarget += 1;
    if (!(sellQty > 0)) continue;
    const s = simSell(costs, sellQty, price, liqEff);
    qty -= sellQty;
    const full = qty <= origQty * 1e-9;
    sells.push({ qty: sellQty, proceeds: s.proceeds, costs: s.costs,
      code: full ? "TAKE_PROFIT" : "TAKE_PARTIAL", gain_pct: Number(gainPct.toFixed(1)),
      reason: `obiettivo +${(num(t.gain_pct) || 0)}%: vendo ${(num(t.sell_pct) || 0)}% del lotto a +${gainPct.toFixed(1)}%` });
    if (full) break;
  }
  const emptied = qty <= origQty * 1e-9;

  // 3) Tempo: se non e' "luna" e non resta nessun obiettivo, chiude il resto dopo max_hold_h.
  if (!emptied && !plan.moon && plan.max_hold_h != null && nextTarget >= targets.length) {
    const heldH = (now - Date.parse(pos.opened_at)) / 36e5;
    if (heldH >= plan.max_hold_h) {
      const s = simSell(costs, qty, price, liqEff);
      sells.push({ qty, proceeds: s.proceeds, costs: s.costs, code: "TIME_STOP",
        gain_pct: Number(gainPct.toFixed(1)),
        reason: `uscita a tempo dopo ${plan.max_hold_h}h: prezzo ${gainPct.toFixed(1)}% dall'ingresso` });
      qty = 0;
    }
  }

  return { marks: marks(), sells, closed: qty <= origQty * 1e-9, next_target: nextTarget };
}
