"""Exam E19 of the library: the breakout wallet (Falco) on the data one can read live.

E15 passed the rule on Binance's perpetual contracts. Nobody reads those live: the school
reads Binance's spot candles, the office desk reads Bybit. Spot and perpetual prices are
almost the same but their volumes differ, and the rule enters on a volume spike.

The rules are the library's (research/biblioteca.md, E19, committed in 9e346ba before any
result was looked at). The wallet's code is the school's, unchanged (rules.falco); only the
candles differ:
- (R) the reference: Binance perpetuals, E15 again.
- (a) all spot: Binance spot prices and volumes.
- (b) perpetual prices with spot volumes, candle by candle; a candle exists where both do.
- (c) BingX prices with Binance spot volumes, from 2024-11-28 to 2026-10-31.

Where the text leaves a detail open, the simplest reading, fixed before the run:
- Funding is always that of Binance's perpetuals. BTC's daily candles (the panic days) come
  from the exchange that gives the prices.
- (c) is shown next to the same window on BingX alone (its own volumes and funding, as in
  E15's comparison) and on the perpetuals alone.
- Two trades coincide when coin, side and day of entry are the same.
- Spot files give microseconds from 2025: they are brought back to milliseconds.

From trading-desk:
  uv run --frozen python research/dal_vivo.py out.json perps.pkl spot.pkl bingx.pkl
Reads public Binance files only; it writes nothing to the school and places no orders.
"""

from __future__ import annotations

import json
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "crypto-school"))
sys.path.insert(0, str(Path(__file__).parent))

import data  # noqa: E402  crypto-school/data.py
import rules  # noqa: E402  crypto-school/rules.py
import unseen  # noqa: E402  research/unseen.py: the perpetuals' files and the periods of E15

from desk.models import Candle  # noqa: E402

SPOT = "https://data.binance.vision/data/spot/monthly/klines"
MICROSECONDS = 10**14  # a timestamp above this is in microseconds
SHORT_START = "2024-11-28"  # the first day of the BingX history used in E15
MAX_DROP_PCT = 30.0
MIN_POSITIVE_YEARS = 5
LAST_TWO_YEARS = ("penultimo_anno", "ultimo_anno")


def spot_candles(rows: list[list[str]]) -> list[Candle]:
    """The candles of a spot file, with the opening time in milliseconds."""
    fixed = []
    for row in rows:
        ts = int(row[0])
        fixed.append([str(ts // 1000 if ts > MICROSECONDS else ts), *row[1:]])
    return unseen.candles(fixed)


def _spot_coin(base: str) -> list[Candle]:
    k4: dict[int, Candle] = {}
    for ticker in unseen.STITCH.get(base, [base]):  # the old name wins where both exist
        urls = [f"{SPOT}/{ticker}USDT/4h/{ticker}USDT-4h-{m}.zip" for m in unseen.MONTHS]
        with ThreadPoolExecutor(max_workers=12) as pool:
            for rows in pool.map(unseen._rows, urls):
                for c in spot_candles(rows):
                    k4.setdefault(c.ts, c)
    return [k4[t] for t in sorted(k4)]


def load_spot(cache_path: str) -> dict[str, list[Candle]]:
    cache = Path(cache_path)
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    out = {}
    for base in data.COINS:
        out[data.pair(base)] = _spot_coin(base)
        print(base, len(out[data.pair(base)]), flush=True)
    cache.write_bytes(pickle.dumps(out))
    return out


def hybrid(prices: list[Candle], volumes: list[Candle]) -> list[Candle]:
    """The prices of one market with the volume of another, where both have the candle."""
    volume = {c.ts: c.volume for c in volumes}
    return [
        Candle(c.ts, c.open, c.high, c.low, c.close, volume[c.ts]) for c in prices if c.ts in volume
    ]


def hybrid_book(prices: dict, volumes: dict) -> dict[str, list[Candle]]:
    return {s: hybrid(prices[s], volumes.get(s, [])) for s in prices}


def falco_run(k4h: dict, rates: dict, btc_daily: list[Candle], first: str = unseen.START) -> dict:
    """The wallet from `first` to the end of E15's period, with what the exam reads."""
    start, end = rules.ms_of(first), rules.ms_of(unseen.END) + rules.DAY_MS
    book = {s: [c for c in v if c.ts < end] for s, v in k4h.items() if v}
    r = rules.falco(book, rates, [c for c in btc_daily if c.ts < end], start, end)
    curve = r["curve"]
    spans = {k: unseen.period(curve, a, b, rules.CAPITAL) for k, (a, b) in unseen.PERIODS.items()}
    spans["tutto"] = unseen.period(curve, first, unseen.END, rules.CAPITAL)
    years = range(int(first[:4]), int(unseen.END[:4]) + 1)
    return {
        "finale": curve[max(curve)],
        "operazioni": len(r["trades"]),
        "periodi": spans,
        "anni": {
            str(y): unseen.period(curve, f"{y}-01-01", f"{y}-12-31", rules.CAPITAL) for y in years
        },
        "entrate": entries(r["trades"]),
    }


def entries(trades: list[dict]) -> list[list[str]]:
    """Coin, side and day of entry of every trade, without repeats."""
    return [
        list(e)
        for e in sorted({(t["symbol"], t["side"], rules.day_of(t["entry_ts"])) for t in trades})
    ]


def common(a: dict, b: dict) -> int:
    """How many trades of two runs coincide by coin, side and day of entry."""
    return len({tuple(e) for e in a["entrate"]} & {tuple(e) for e in b["entrate"]})


def _gain(run: dict, key: str) -> float | None:
    span = run["periodi"].get(key)
    return span["rendimento_pct"] if span else None


def passes_long(run: dict) -> dict[str, bool]:
    """Criteria of (a) and (b): E15's on the unseen years, the used years, 5 years in 6."""
    unseen_years = run["periodi"].get("mai_visto")
    positive = sum(1 for y in run["anni"].values() if y and y["rendimento_pct"] > 0)
    return {
        "mai_visto": bool(unseen_years)
        and unseen_years["rendimento_pct"] > 0
        and unseen_years["calo_massimo_pct"] <= MAX_DROP_PCT,
        "gia_usato": (_gain(run, "gia_usato") or -1) > 0,
        "anni_positivi": positive >= MIN_POSITIVE_YEARS,
    }


def passes_short(run: dict) -> dict[str, bool]:
    """Criteria of (c): each of the last two years above zero, the drop within 30%."""
    whole = run["periodi"].get("tutto")
    return {
        "due_anni": all((_gain(run, k) or -1) > 0 for k in LAST_TWO_YEARS),
        "calo": bool(whole) and whole["calo_massimo_pct"] <= MAX_DROP_PCT,
    }


def exam(perps: tuple, spot: dict, bingx: tuple) -> dict:
    p4, p1, rates = perps
    b4, b1, b_rates = bingx[0], bingx[1], bingx[2]
    btc = "BTC/USDT"
    runs = {
        "R_perpetui": falco_run(p4, rates, p1[btc]),
        "a_tutto_spot": falco_run(spot, rates, p1[btc]),
        "b_prezzi_perpetui_volumi_spot": falco_run(hybrid_book(p4, spot), rates, p1[btc]),
    }
    short = {
        "c_prezzi_bingx_volumi_spot": falco_run(hybrid_book(b4, spot), rates, b1[btc], SHORT_START),
        "bingx_da_solo": falco_run(b4, b_rates, b1[btc], SHORT_START),
        "perpetui_stessa_finestra": falco_run(p4, rates, p1[btc], SHORT_START),
    }
    criteria = {
        "a_tutto_spot": passes_long(runs["a_tutto_spot"]),
        "b_prezzi_perpetui_volumi_spot": passes_long(runs["b_prezzi_perpetui_volumi_spot"]),
        "c_prezzi_bingx_volumi_spot": passes_short(short["c_prezzi_bingx_volumi_spot"]),
    }
    same = {k: common(v, runs["R_perpetui"]) for k, v in runs.items() if k != "R_perpetui"}
    same |= {
        k: common(v, short["perpetui_stessa_finestra"])
        for k, v in short.items()
        if k != "perpetui_stessa_finestra"
    }
    for one in (*runs.values(), *short.values()):
        del one["entrate"]  # only needed to count the trades in common
    return {
        "corse": runs,
        "finestra_bingx": short,
        "in_comune_col_riferimento": same,
        "criteri": criteria,
        "passa": {k: all(v.values()) for k, v in criteria.items()},
    }


def main(out_path: str, perps_cache: str, spot_cache: str, bingx_cache: str) -> None:
    perps = unseen.load(perps_cache)
    spot = load_spot(spot_cache)
    bingx = pickle.loads(Path(bingx_cache).read_bytes())
    report = exam(perps, spot, bingx)
    Path(out_path).write_text(json.dumps(report, ensure_ascii=False))
    print(json.dumps({"criteri": report["criteri"], "passa": report["passa"]}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
