"""The owner's personal paper trade: what a MetaTrader position on gold would have done.

Fake money, no broker, no order: it reads Twelve Data's hourly candles and does the sums of a
position as a broker would. The owner asked for it on 29/11/2026: "a 10k account, 2 lots long
on XAU/USD, I want to see how it would go if I really opened it".

- 1 lot is 100 ounces: each dollar gold moves is 100 dollars a lot.
- The margin is the position's value divided by the leverage.
- The cost is the school's spread on gold, paid once. Overnight swaps are left out: a
  declared limit, they would make a long a little worse every night.
- The broker's stop-out: when equity falls to half the margin, everything is closed. It is
  checked on each hourly candle's low (or its open, when it opens beyond the level).
- An order placed while the market is shut opens at the open of the first candle from
  `apre_dal_utc`.
- The owner's own exits (`uscite`): a target and a protection, valid from `dal_utc` on.
  From that hour the trade is followed on 5-minute candles. When one candle touches both,
  the protection counts: inside a candle the order is unknown. The sizes in `confronti`
  have no exits: they show what holding a smaller position would have done.

From fx-school:  python prova.py prova.json   (prints the state as JSON)
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime

import school
from school import Candle

OUNCES_PER_LOT = 100.0
STOP_OUT_LEVEL = 0.5  # equity over margin at which a typical MetaTrader broker closes all
HOURS = 400  # hourly candles asked for: more than two weeks
FINE = "5min"  # the candles the owner's exits are checked on
FINE_MINUTES = 5
FINE_MAX = 5000  # the most candles one request gives: about 17 days


def plan(trade: dict, entry: float) -> dict:
    """The position's numbers at `entry`: size, margin, cost, and the price that ends it."""
    ounces = trade["lotti"] * OUNCES_PER_LOT
    sign = 1 if trade["lato"] == "long" else -1
    value = ounces * entry
    margin = value / trade["leva"]
    cost = school.MARKETS[trade["mercato"]]["spread"] * ounces
    room = trade["conto"] - cost - STOP_OUT_LEVEL * margin  # dollars of loss before the stop-out
    return {"once": ounces, "dollari_per_dollaro": ounces, "valore": value, "margine": margin,
            "costo_spread": cost, "leva_sul_conto": value / trade["conto"],
            "apribile": margin <= trade["conto"],
            "margine_libero": trade["conto"] - margin,
            "prezzo_stop_out": entry - sign * room / ounces,
            "distanza_stop_out_pct": room / ounces / entry * 100}  # fmt: skip


def mark(trade: dict, candles: list[Candle]) -> dict:
    """The trade's state after `candles` (oldest first)."""
    ordered = sorted(candles, key=lambda c: c.start)
    live = [c for c in ordered if c.start >= trade["apre_dal_utc"]]
    if not live:
        return {"stato": "in attesa", "entrata": None}
    entry, sign = live[0].open, 1 if trade["lato"] == "long" else -1
    p = plan(trade, entry)
    if not p["apribile"]:
        return {"stato": "rifiutata", "entrata": entry, "piano": p}
    out = {"stato": "aperta", "entrata": entry, "aperta_utc": live[0].start, "piano": p,
           "massimo": live[0].high, "minimo": live[0].low}  # fmt: skip
    level, price = p["prezzo_stop_out"], live[-1].close
    exits = trade.get("uscite") or {}
    for c in live:
        out["massimo"], out["minimo"] = max(out["massimo"], c.high), min(out["minimo"], c.low)
        worst, best = (c.low, c.high) if sign > 0 else (c.high, c.low)
        gapped = sign * (c.open - level) <= 0
        if gapped or sign * (worst - level) <= 0:
            price = c.open if gapped else level
            out |= {"stato": "chiusa dal broker", "chiusa_utc": c.start}
            break
        if not exits or c.start < exits["dal_utc"]:
            continue
        guard, goal = exits.get("protezione"), exits.get("obiettivo")
        if guard is not None and sign * (worst - guard) <= 0:
            price = c.open if sign * (c.open - guard) <= 0 else guard
            out |= {"stato": "chiusa in protezione", "chiusa_utc": c.start}
            break
        if goal is not None and sign * (best - goal) >= 0:
            price = c.open if sign * (c.open - goal) >= 0 else goal
            out |= {"stato": "chiusa all'obiettivo", "chiusa_utc": c.start}
            break
    profit = sign * (price - entry) * p["once"] - p["costo_spread"]
    equity = trade["conto"] + profit
    return out | {"prezzo": price, "prezzo_utc": out.get("chiusa_utc", live[-1].start),
                  "profitto": profit, "capitale": equity,
                  "livello_margine_pct": equity / p["margine"] * 100}  # fmt: skip


def comparisons(trade: dict, candles: list[Candle]) -> list[dict]:
    """The same order at the other sizes named in the trade's `confronti` (lots), each one
    followed on its own: a smaller size has its stop-out further away."""
    out = []
    for lots in trade.get("confronti", []):
        state = mark(trade | {"lotti": float(lots), "uscite": None}, candles)
        p = state.get("piano") or {}
        out.append({"lotti": float(lots), "stato": state["stato"],
                    "profitto": state.get("profitto"), "capitale": state.get("capitale"),
                    "chiusa_utc": state.get("chiusa_utc"), "margine": p.get("margine"),
                    "prezzo_stop_out": p.get("prezzo_stop_out"),
                    "costo_spread": p.get("costo_spread"),
                    "dollari_per_dollaro": p.get("dollari_per_dollaro")})  # fmt: skip
    return out


def series(trade: dict, hourly: list[Candle], fine: list[Candle]) -> list[Candle]:
    """Hourly candles up to the hour the exits were set in, 5-minute candles from then on."""
    exits = trade.get("uscite") or {}
    if not exits or not fine:
        return hourly
    hour = exits["dal_utc"][:13] + ":00:00"
    return [c for c in hourly if c.start < hour] + [c for c in fine if c.start >= hour]


def reaches(trade: dict, hourly: list[Candle], fine: list[Candle] | None = None) -> bool:
    """Whether the candles still go back to the opening (and the 5-minute ones to the hour the exits
    were set in). Nothing is stored: once the data window has moved past those moments the sums
    would start from a later candle and rewrite the trade's history."""
    if not hourly or min(c.start for c in hourly) > trade["apre_dal_utc"]:
        return False
    exits = trade.get("uscite") or {}
    if not exits:
        return True
    return bool(fine) and min(c.start for c in fine) <= exits["dal_utc"][:13] + ":00:00"


def fine_size(since: str, now: datetime) -> int:
    """How many 5-minute candles reach back to the hour `since` falls in, with a margin."""
    start = datetime.strptime(since[:13], "%Y-%m-%d %H").replace(tzinfo=UTC)
    return min(FINE_MAX, int((now - start).total_seconds() // 60 // FINE_MINUTES) + 24)


def main(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        trade = json.load(f)
    market = trade["mercato"]
    candles = hourly = school.fetch([market], "1h", HOURS)[market]
    fine = None
    if trade.get("uscite"):
        size = fine_size(trade["uscite"]["dal_utc"], datetime.now(UTC))
        fine = school.fetch([market], FINE, size)[market]
        candles = series(trade, hourly, fine)
    if not reaches(trade, hourly, fine):
        sys.exit("La prova è troppo vecchia: i prezzi disponibili non arrivano più al giorno "
                 "dell'apertura, e rifare i conti cambierebbe la sua storia. Resta valido l'ultimo "
                 "aggiornamento.")  # fmt: skip
    last = candles[-1]
    state = mark(trade, candles)
    if state["stato"] == "in attesa":
        state["piano"] = plan(trade, last.close)
        state |= {"prezzo": last.close, "prezzo_utc": last.start}
    # the market's last price, which the trade's own `prezzo` stops following once it is closed
    state |= {"confronti": comparisons(trade, candles), "mercato_prezzo": last.close,
              "mercato_prezzo_utc": last.start}  # fmt: skip
    print(json.dumps({"ordine": trade, **state}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
