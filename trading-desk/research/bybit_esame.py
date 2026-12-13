"""Exam E20 of the library: the breakout wallet (Falco) on Bybit's data, the exchange the
office desk reads. It runs on the office PC: Bybit does not answer from the cloud, and
Binance does not answer from the PC.

The rules are the library's (research/biblioteca.md, E20, committed in 5143dad before any
result was looked at). The wallet's code is the school's, unchanged (rules.falco):
- (y) all Bybit: its perpetuals' prices, volumes and funding. The office desk as it is.
- (z) Bybit's prices and funding with the volumes of Binance's spot market, candle by
  candle (the file research/volumi_spot_binance.json.gz, saved from exam E19's download).

Where the text leaves a detail open, the simplest reading, fixed before the run:
- Bybit is read through ccxt's public calls, as the desk reads it, in fixed windows of time
  so that the answer does not depend on how the exchange orders a page.
- A renamed coin is read under its old and its new name; the old name wins where both
  have a candle, as in E15. A name Bybit does not list is skipped.
- BTC's daily candles (the panic days) are Bybit's.

From trading-desk:  uv run --frozen python research/bybit_esame.py out.json bybit.pkl
Reads public data only; it writes nothing to the desk or the school and places no orders.
"""

from __future__ import annotations

import gzip
import json
import pickle
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "crypto-school"))
sys.path.insert(0, str(Path(__file__).parent))

import dal_vivo  # noqa: E402  research/dal_vivo.py: the run and the criteria of E19
import data  # noqa: E402  crypto-school/data.py
import rules  # noqa: E402  crypto-school/rules.py
import unseen  # noqa: E402  research/unseen.py: the periods and the renamed coins of E15

from desk.models import Candle  # noqa: E402

VOLUMES = Path(__file__).parent / "volumi_spot_binance.json.gz"
FIRST_DAY = "2020-01-01"
HOUR_MS = 3_600_000
STEP_MS = {"4h": 4 * HOUR_MS, "1d": 24 * HOUR_MS}
PAGE = 1000  # candles in one answer
FUNDING_PAGE = 200  # settlements in one answer
FUNDING_WINDOW_MS = 60 * 24 * HOUR_MS  # 180 settlements at one every 8 hours
MIN_WINDOW_MS = HOUR_MS  # a window is never split under this
REFERENCE = 45_493  # the same wallet on Binance's perpetuals (E15)


def symbols(coin: str) -> list[str]:
    """The coin's USDT perpetual on Bybit as ccxt names it, the old name first."""
    return [f"{name}/USDT:USDT" for name in unseen.STITCH.get(coin, [coin])]


def to_candles(rows: list) -> list[Candle]:
    """ccxt's rows as candles; a row that is not a possible candle is left out."""
    out = []
    for row in rows:
        try:
            ts = int(row[0])
            o, h, lo, c, v = (float(x) for x in row[1:6])
        except (TypeError, ValueError, IndexError):
            continue
        if min(o, h, lo, c) > 0 and lo <= min(o, c) and h >= max(o, c) and v >= 0:
            out.append(Candle(ts, o, h, lo, c, v))
    return out


def windows(fetch: Callable[[int, int], list], start: int, end: int, width: int, full: int) -> list:
    """Every row from `start` to `end`: `fetch(since, until)` is asked window by window, and
    a window that comes back full is asked again in two halves, so nothing is cut off."""
    out = []
    since = start
    while since < end:
        until = min(since + width, end) - 1
        out.extend(_window(fetch, since, until, full))
        since = until + 1
    return out


def _window(fetch: Callable[[int, int], list], since: int, until: int, full: int) -> list:
    rows = fetch(since, until) or []
    if len(rows) < full or until - since < MIN_WINDOW_MS:
        return rows
    middle = (since + until) // 2
    return _window(fetch, since, middle, full) + _window(fetch, middle + 1, until, full)


def settlements(rows: list[dict]) -> dict[int, float]:
    """Each funding settlement's rate by its hour, as research/unseen.py keeps them."""
    out = {}
    for row in rows:
        try:
            ts, rate = int(row["timestamp"]), float(row["fundingRate"])
        except (KeyError, TypeError, ValueError):
            continue
        out[ts - ts % HOUR_MS] = rate
    return out


def download(cache_path: str) -> tuple[dict, list[Candle], dict, list[str]]:
    """Bybit's 4-hour candles and funding of the school's coins and BTC's daily candles."""
    import ccxt  # here, so that the tests never need the network

    cache = Path(cache_path)
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    ex = ccxt.bybit({"enableRateLimit": True, "options": {"defaultType": "swap"}})
    ex.load_markets()
    start, end = rules.ms_of(FIRST_DAY), rules.ms_of(unseen.END) + rules.DAY_MS

    def klines(symbol: str, timeframe: str) -> list[Candle]:
        def fetch(since: int, until: int) -> list:
            return ex.fetch_ohlcv(symbol, timeframe, since, PAGE, {"until": until})

        # one candle fewer than a full page, so a window is never split for being full
        return to_candles(windows(fetch, start, end, (PAGE - 1) * STEP_MS[timeframe], PAGE + 1))

    def funding(symbol: str) -> dict[int, float]:
        def fetch(since: int, until: int) -> list:
            return ex.fetch_funding_rate_history(symbol, since, FUNDING_PAGE, {"until": until})

        return settlements(windows(fetch, start, end, FUNDING_WINDOW_MS, FUNDING_PAGE))

    k4h, rates, missing = {}, {}, []
    for coin in data.COINS:
        candles: dict[int, Candle] = {}
        paid: dict[int, float] = {}
        for symbol in symbols(coin):  # the old name wins where both exist
            if symbol not in ex.markets:
                continue
            for c in klines(symbol, "4h"):
                candles.setdefault(c.ts, c)
            for ts, rate in funding(symbol).items():
                paid.setdefault(ts, rate)
        if not candles:
            missing.append(coin)
            continue
        key = data.pair(coin)
        k4h[key], rates[key] = [candles[t] for t in sorted(candles)], dict(sorted(paid.items()))
        print(coin, len(k4h[key]), "candele", len(rates[key]), "funding", flush=True)
    by_day = {c.ts: c for c in klines("BTC/USDT:USDT", "1d")}
    btc_daily = [by_day[t] for t in sorted(by_day)]
    out = (k4h, btc_daily, rates, missing)
    cache.write_bytes(pickle.dumps(out))
    return out


def read_volumes(path: Path = VOLUMES) -> dict[str, dict[int, float]]:
    """{pair: {candle opening time in ms: Binance spot volume}} from the saved file."""
    raw = json.loads(gzip.decompress(path.read_bytes()))
    return {pair: {int(h) * HOUR_MS: float(v) for h, v in rows} for pair, rows in raw.items()}


def with_volumes(prices: list[Candle], volume: dict[int, float]) -> list[Candle]:
    """The same candles with another market's volume, where that market has the candle."""
    return [replace(c, volume=volume[c.ts]) for c in prices if c.ts in volume]


def exam(k4h: dict, btc_daily: list[Candle], rates: dict, volumes: dict) -> dict:
    mixed = {pair: with_volumes(candles, volumes.get(pair, {})) for pair, candles in k4h.items()}
    runs = {
        "y_tutto_bybit": dal_vivo.falco_run(k4h, rates, btc_daily),
        "z_prezzi_bybit_volumi_spot_binance": dal_vivo.falco_run(mixed, rates, btc_daily),
    }
    criteria = {name: dal_vivo.passes_long(run) for name, run in runs.items()}
    for run in runs.values():
        del run["entrate"]
    return {
        "corse": runs,
        "criteri": criteria,
        "passa": {name: all(checks.values()) for name, checks in criteria.items()},
        "riferimento_perpetui_binance": REFERENCE,
    }


def summary(report: dict) -> str:
    """The few lines to send back: one per run, then what is missing."""
    lines = []
    for name, run in report["corse"].items():
        spans = run["periodi"]

        def part(key: str, spans: dict = spans) -> str:
            span = spans.get(key)
            if not span:
                return "nessun dato"
            return f"{span['rendimento_pct']:+.1f}% calo {span['calo_massimo_pct']:.1f}%"

        years = " ".join(f"{y}:{v['rendimento_pct']:+.0f}%" for y, v in run["anni"].items() if v)
        verdict = "PASSA" if report["passa"][name] else "NON PASSA"
        lines.append(
            f"{name}: {verdict} | finale {run['finale']:.0f} | operazioni {run['operazioni']} | "
            f"mai visto {part('mai_visto')} | gia usato {part('gia_usato')} | anni {years} | "
            f"criteri {report['criteri'][name]}"
        )
    lines.append(f"monete senza dati su Bybit: {', '.join(report['mancanti']) or 'nessuna'}")
    lines.append(
        f"monete con candele: {report['monete']}; prima candela di BTC: {report['btc_dal']}"
    )
    return "\n".join(lines)


def main(out_path: str, cache_path: str, volumes_path: str = str(VOLUMES)) -> None:
    k4h, btc_daily, rates, missing = download(cache_path)
    report = exam(k4h, btc_daily, rates, read_volumes(Path(volumes_path)))
    report["mancanti"] = missing
    report["monete"] = len(k4h)
    btc = k4h.get("BTC/USDT") or []
    report["btc_dal"] = rules.day_of(btc[0].ts) if btc else None
    Path(out_path).write_text(json.dumps(report, ensure_ascii=False))
    print(summary(report))


if __name__ == "__main__":
    main(*sys.argv[1:4])
