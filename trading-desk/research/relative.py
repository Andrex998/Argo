"""Exam E07-A of the library: relative strength among the coins as a FILTER on the breakout
wallet's trades, and the breakout's neighbours (its stop cap at 10% and 14% beside 12%).

The rules are the library's (research/biblioteca.md, E07, written before any data was looked
at), implemented as written:
- Every day at 00:00 UTC, for each coin: R21 = yesterday's close over the close 22 days ago,
  minus 1 (the last day is skipped); score = R21 / vol30. The coins with a score are ranked.
- A: the breakout's longs pass only on coins in the top third, its shorts only in the bottom
  third. Nothing else changes. Neighbours for the plateau: 14 and 28 days.
- Placebo: the same share of trades dropped at random, 1,000 times.

Where the text leaves a detail open, the simplest reading, fixed before the run:
- vol30 is the population standard deviation of the 30 daily returns ending yesterday.
- The thirds are cut on the day's ranking: the first len/3 coins are the top, the last len/3
  the bottom.
- It passes when the kept trades' average R beats 95% of the random drops, over the whole run
  and in the unseen period too (to 2023-09-30).
- The trades are the school's breakout wallet on Binance perpetuals from 2021, as in exam E15
  (research/unseen.py), from one run without the filter: dropping trades would free room for
  others, which this measure leaves out.

From trading-desk:  uv run --frozen python research/relative.py out.json cache.pkl
"""

from __future__ import annotations

import json
import random
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from statistics import fmean, pstdev

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "crypto-school"))

import perps  # noqa: E402
import rules  # noqa: E402
import unseen  # noqa: E402

LOOKBACK, NEIGHBOURS = 21, (14, 28)
VOL_DAYS = 30
DRAWS, SEED = 1000, 7
UNSEEN_TO = "2023-09-30"
STOP_CAPS = (10.0, 12.0, 14.0)  # the breakout's stop cap and its neighbours


def _back(day: str, n: int) -> str:
    return (date.fromisoformat(day) - timedelta(days=n)).isoformat()


def momentum(closes: dict[str, float], day: str, lookback: int) -> float | None:
    """Yesterday's close over the close `lookback` days before it, minus 1."""
    last, first = closes.get(_back(day, 1)), closes.get(_back(day, 1 + lookback))
    return last / first - 1 if last and first else None


def score(closes: dict[str, float], day: str, lookback: int) -> float | None:
    """The momentum over the volatility of the 30 daily returns ending yesterday."""
    r = momentum(closes, day, lookback)
    prices = [closes.get(_back(day, k)) for k in range(VOL_DAYS + 1, 0, -1)]
    if r is None or any(p is None for p in prices):
        return None
    vol = pstdev(b / a - 1 for a, b in zip(prices, prices[1:], strict=False))
    return r / vol if vol > 0 else None


def thirds(table: dict[str, dict[str, float]], day: str, lookback: int) -> dict[str, str]:
    """Each ranked coin's third on `day`: "alto", "mezzo" or "basso"."""
    scores = {coin: score(closes, day, lookback) for coin, closes in table.items()}
    ranked = sorted((c for c, s in scores.items() if s is not None), key=lambda c: -scores[c])
    cut = len(ranked) // 3
    return {c: "alto" if i < cut else "basso" if i >= len(ranked) - cut else "mezzo"
            for i, c in enumerate(ranked)}  # fmt: skip


def kept(side: str, third: str | None) -> bool:
    return (side == "long" and third == "alto") or (side == "short" and third == "basso")


def against_chance(rows: list[dict], draws: int = DRAWS, seed: int = SEED) -> dict:
    """The kept trades' average R against the same number of trades picked at random."""
    all_r, mine = [t["r"] for t in rows], [t["r"] for t in rows if t["tenuta"]]
    if not mine:
        return {"tenute": 0, "quota": 0.0}
    rng, real = random.Random(seed), fmean(mine)
    beaten = sum(fmean(rng.sample(all_r, len(mine))) < real for _ in range(draws))
    return {"tutte": len(all_r), "tenute": len(mine), "quota": len(mine) / len(all_r),
            "media_tutte": fmean(all_r), "media_tenute": real, "totale_tenute": sum(mine),
            "totale_tutte": sum(all_r), "percentile": 100 * beaten / draws}  # fmt: skip


def breakout(k4h: dict, k1d: dict, rates: dict, stop_cap: float) -> dict:
    """The school's breakout wallet (rules.falco) with another cap on the stop."""
    start, end = rules.ms_of(unseen.START), rules.ms_of(unseen.END) + rules.DAY_MS
    k4h = {s: [c for c in v if c.ts < end] for s, v in k4h.items() if v}
    setup = perps.Setup(sides="both", cap_pos=0.33, cap_total=1.5, fee=0.00055,
                        rules={"max_stop_pct": stop_cap, "risk_per_trade_pct": 1.0},
                        keep_trades=True, keep_curve=True)  # fmt: skip
    btc = [c for c in k1d["BTC/USDT"] if c.ts < end]
    setup.risk_scale = rules.vol_target(rules.panic_days(btc))
    r = perps.replay({"klines": k4h, "funding": rates}, setup, start, end)
    scale = rules.CAPITAL / 1000  # the replay keeps its books on 1,000
    curve = {d: v * scale for d, v in r["curve"]}
    spans = {k: unseen.period(curve, a, b, rules.CAPITAL) for k, (a, b) in unseen.PERIODS.items()}
    years = {str(y): unseen.period(curve, f"{y}-01-01", f"{y}-12-31", rules.CAPITAL)
             for y in range(2021, 2027)}  # fmt: skip
    trades = [{"symbol": t["symbol"], "side": "long" if t["side"] > 0 else "short",
               "entry_ts": t["entry_ts"], "r": t["r"]} for t in r["trade_list"]]  # fmt: skip
    return {"trades": trades, "finale": curve[max(curve)], "periodi": spans, "anni": years}


def filtered(trades: list[dict], table: dict, lookback: int) -> list[dict]:
    rows, cache = [], {}
    for t in trades:
        day = datetime.fromtimestamp(t["entry_ts"], UTC).date().isoformat()
        if day not in cache:
            cache[day] = thirds(table, day, lookback)
        third = cache[day].get(t["symbol"].split("/")[0])
        rows.append({"day": day, "symbol": t["symbol"], "side": t["side"], "r": t["r"],
                     "terzo": third, "tenuta": kept(t["side"], third)})  # fmt: skip
    return [t for t in rows if t["terzo"] is not None]


def main(out_path: str, cache_path: str) -> None:
    k4h, k1d, rates = unseen.load(cache_path)
    table = {s.split("/")[0]: {rules.day_of(c.ts): c.close for c in v} for s, v in k1d.items()}
    runs = {cap: breakout(k4h, k1d, rates, cap) for cap in STOP_CAPS}
    trades = runs[12.0]["trades"]
    exam = {}
    for n in (LOOKBACK, *NEIGHBOURS):
        rows = filtered(trades, table, n)
        old = [t for t in rows if t["day"] <= UNSEEN_TO]
        new = [t for t in rows if t["day"] > UNSEEN_TO]
        exam[str(n)] = {"tutto": against_chance(rows), "mai_visto": against_chance(old),
                        "gia_usato": against_chance(new)}  # fmt: skip
    neighbours = {}
    for cap, run in runs.items():
        neighbours[str(cap)] = {k: v for k, v in run.items() if k != "trades"}
        neighbours[str(cap)]["operazioni"] = len(run["trades"])
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"filtro": exam, "vicini_dello_stop": neighbours}, f, ensure_ascii=False)
    print(json.dumps({"filtro": exam}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
