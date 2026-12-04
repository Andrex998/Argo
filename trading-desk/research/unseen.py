"""Exam E15 of the library: the school's four rules wallets on years they have never seen.

The rules are the library's (research/biblioteca.md, E15, committed in b9fef91 before the
results were looked at). The code of the wallets is the school's, unchanged
(crypto-school/rules.py); only the data differs: Binance's perpetual contracts from its
public data site, 4-hour and daily candles and the funding history of the school's 36
coins, from January 2020 to October 2026.
- One run from 2021-01-01 to 2026-10-31. Unseen: to 2023-09-30. Already used: from 2023-10-01.
- A second run with fee and slippage doubled, for the carry wallet's criterion.

Where the text leaves a detail open, the simplest reading, fixed before the run:
- A period's return is equity at its last day over equity at the day before its first.
- The carry wallet's "gross gain" is its price result plus its funding, over the whole run.

From trading-desk:  uv run --frozen python research/unseen.py out.json cache.pkl
Reads public Binance files only; it writes nothing to the school and places no orders.
"""

from __future__ import annotations

import csv
import io
import json
import pickle
import sys
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "crypto-school"))

import data  # noqa: E402  crypto-school/data.py
import rules  # noqa: E402  crypto-school/rules.py

from desk.models import Candle  # noqa: E402

SITE = "https://data.binance.vision/data/futures/um/monthly"
MONTHS = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13)]
MONTHS = [m for m in MONTHS if m <= "2026-10"]
STITCH = {"MATIC": ["MATIC", "POL"], "FTM": ["FTM", "S"], "RNDR": ["RNDR", "RENDER"]}
START, END = "2021-01-01", "2026-10-31"
PERIODS = {"mai_visto": ("2021-01-01", "2023-09-30"), "gia_usato": ("2023-10-01", "2026-10-31"),
           "penultimo_anno": ("2024-11-01", "2025-10-31"),
           "ultimo_anno": ("2025-11-01", "2026-10-31")}  # fmt: skip
MAX_DROP_PCT = 30.0  # the breakout and trend wallets pass only under this drop
BEST_TRADES_OUT = 2  # the mean-reversion wallet must stay positive without its best trades
MIN_FUNDING_SHARE = 0.25  # of the carry wallet's gross gain
HOUR_MS = 3_600_000


def _rows(url: str) -> list[list[str]]:
    """The rows of a monthly file, or none when the month does not exist for that coin."""
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode()
    return [row for row in csv.reader(io.StringIO(text)) if row and row[0].isdigit()]


def candles(rows: list[list[str]]) -> list[Candle]:
    out = []
    for row in rows:
        o, h, lo, c, v = (float(x) for x in row[1:6])
        if min(o, h, lo, c) > 0 and lo <= min(o, c) and h >= max(o, c):  # else a broken candle
            out.append(Candle(int(row[0]), o, h, lo, c, v))
    return out


def settlements(rows: list[list[str]]) -> dict[int, float]:
    """Each funding settlement's rate by its hour: the files give calc_time, interval, rate."""
    return {int(row[0]) - int(row[0]) % HOUR_MS: float(row[2]) for row in rows}


def _coin(base: str) -> tuple[list[Candle], list[Candle], dict[int, float]]:
    k4: dict[int, Candle] = {}
    k1: dict[int, Candle] = {}
    rates: dict[int, float] = {}
    for ticker in STITCH.get(base, [base]):  # the old name wins where both exist
        urls = [(kind, f"{SITE}/klines/{ticker}USDT/{kind}/{ticker}USDT-{kind}-{m}.zip")
                for m in MONTHS for kind in ("4h", "1d")]  # fmt: skip
        urls += [("f", f"{SITE}/fundingRate/{ticker}USDT/{ticker}USDT-fundingRate-{m}.zip")
                 for m in MONTHS]  # fmt: skip
        with ThreadPoolExecutor(max_workers=12) as pool:
            for (kind, _), rows in zip(urls, pool.map(_rows, [u for _, u in urls]), strict=True):
                if kind == "f":
                    for t, rate in settlements(rows).items():
                        rates.setdefault(t, rate)
                else:
                    for c in candles(rows):
                        (k4 if kind == "4h" else k1).setdefault(c.ts, c)
    return [k4[t] for t in sorted(k4)], [k1[t] for t in sorted(k1)], dict(sorted(rates.items()))


def load(cache_path: str) -> tuple[dict, dict, dict]:
    cache = Path(cache_path)
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    k4h, k1d, rates = {}, {}, {}
    for base in data.COINS:
        s = data.pair(base)
        k4h[s], k1d[s], rates[s] = _coin(base)
        print(base, len(k4h[s]), len(k1d[s]), len(rates[s]), flush=True)
    cache.write_bytes(pickle.dumps((k4h, k1d, rates)))
    return k4h, k1d, rates


def period(curve: dict[str, float], first: str, last: str, capital: float) -> dict | None:
    """The return and the largest drop of the equity curve from `first` to `last`, in %."""
    days = sorted(d for d in curve if first <= d <= last)
    if not days:
        return None
    before = [d for d in curve if d < first]
    base = curve[max(before)] if before else capital
    peak, drop = base, 0.0
    for d in days:
        peak = max(peak, curve[d])
        drop = min(drop, curve[d] / peak - 1)
    return {"rendimento_pct": (curve[days[-1]] / base - 1) * 100, "calo_massimo_pct": -drop * 100,
            "giorni": len(days)}  # fmt: skip


def run(k4h: dict, k1d: dict, rates: dict) -> dict:
    start, end = rules.ms_of(START), rules.ms_of(END) + rules.DAY_MS
    k4h = {s: [c for c in v if c.ts < end] for s, v in k4h.items() if v}
    k1d = {s: [c for c in v if c.ts < end] for s, v in k1d.items() if v}
    results = {
        "falco": rules.falco(k4h, rates, k1d["BTC/USDT"], start, end),
        "tartaruga": rules.tartaruga(k1d, rates, START),
        "spazzino": rules.spazzino(k1d, rates, START),
        "ragioniere": rules.ragioniere(k1d, rates, START),
    }
    out = {}
    for name, r in results.items():
        curve = r["curve"]
        spans = {k: period(curve, a, b, rules.CAPITAL) for k, (a, b) in PERIODS.items()}
        out[name] = {"finale": curve[max(curve)], "operazioni": len(r.get("trades") or []),
                     "parti": r.get("parti"), "periodi": spans,
                     "anni": {str(y): period(curve, f"{y}-01-01", f"{y}-12-31", rules.CAPITAL)
                              for y in range(2021, 2027)},
                     "pnl_operazioni": [t.get("pnl") for t in r.get("trades") or []]}  # fmt: skip
    return out


def verdict(normal: dict, doubled: dict) -> dict:
    def ret(run_, name, key):
        p = run_[name]["periodi"][key]
        return p["rendimento_pct"] if p else None

    def trend_like(name):
        p = normal[name]["periodi"]["mai_visto"]
        return bool(p) and p["rendimento_pct"] > 0 and p["calo_massimo_pct"] <= MAX_DROP_PCT

    sp = normal["spazzino"]
    pnls = sorted(x for x in sp["pnl_operazioni"] if x is not None)
    without_best = sp["finale"] - rules.CAPITAL - sum(pnls[-BEST_TRADES_OUT:])
    rg = normal["ragioniere"]["parti"] or {}
    gross = rg.get("prezzo", 0) + rg.get("funding", 0)
    share = rg.get("funding", 0) / gross if gross > 0 else 0.0
    carry = {
        "periodi": all((ret(normal, "ragioniere", k) or -1) > 0
                       for k in ("mai_visto", "penultimo_anno", "ultimo_anno")),
        "costi_doppi": doubled["ragioniere"]["finale"] > rules.CAPITAL,
        "quota_funding": share >= MIN_FUNDING_SHARE,
    }  # fmt: skip
    return {
        "falco": trend_like("falco"),
        "tartaruga": trend_like("tartaruga"),
        "spazzino": {"periodi": (ret(normal, "spazzino", "mai_visto") or -1) > 0
                     and (ret(normal, "spazzino", "gia_usato") or -1) > 0,
                     "senza_le_migliori": without_best > 0,
                     "senza_le_migliori_usdt": without_best},  # fmt: skip
        "ragioniere": carry | {"quota_funding_valore": share},
    }


def main(out_path: str, cache_path: str) -> None:
    k4h, k1d, rates = load(cache_path)
    normal = run(k4h, k1d, rates)
    rules.COST *= 2
    try:
        doubled = run(k4h, k1d, rates)
    finally:
        rules.COST /= 2
    report = {"dal": START, "al": END, "normale": normal, "costi_doppi": doubled,
              "criteri": verdict(normal, doubled)}  # fmt: skip
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False)
    print(json.dumps(report["criteri"], indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
