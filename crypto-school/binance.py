"""Binance's public market data, read without keys: the candles and volumes of the Falco's rule.

The breakout rule enters on a volume spike, and exam E15 (trading-desk/research/biblioteca.md)
found that its result depends on the exchange whose volumes it reads: measured on Binance's
data, much weaker on BingX's. So the Falco's rules wallet reads Binance, the largest market;
everything else in the school stays on BingX.

data-api.binance.vision is Binance's host for market data only. Nothing here can place an
order, and an answer that looks wrong stops the day's numbers instead of being used.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

import data
from data import Candle, DataError

API = "https://data-api.binance.vision"
PAGE = 1000
MIN_COINS = 30  # with fewer markets the rule is not the one that was examined
STALE_STEPS = 2  # BTC's last candle must be this recent, in candles, or the feed is stuck
UNKNOWN_SYMBOL = -1121  # Binance's code for a market it does not have


class NoMarket(DataError):
    """Binance has no market for this coin: the coin is left out, the others go on."""


def symbol(coin: str) -> str:
    """SOL -> SOLUSDT; the renamed coins by their new name, as on BingX."""
    return f"{data.ALIAS.get(coin, coin)}USDT"


def _get(path: str, params: dict, tries: int = 4):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                body = json.load(response)
            time.sleep(0.05)
            return body
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:200]
            if f'"code":{UNKNOWN_SYMBOL}' in detail.replace(" ", ""):
                raise NoMarket(f"Binance non ha il mercato {params.get('symbol')}") from e
            if attempt == tries - 1:
                raise DataError(f"Binance {path}: {e.code} {detail}") from e
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            if attempt == tries - 1:
                raise DataError(f"Binance non risponde su {path}: {e}") from e
        time.sleep(2 * (attempt + 1))
    raise DataError(f"Binance {path}: nessuna risposta")


def klines(coin: str, interval: str, start_ms: int, end_ms: int) -> list[Candle]:
    """The candles that opened from start_ms and closed by end_ms, oldest first, with no hole."""
    step = data.STEP_MS[interval]
    out: dict[int, Candle] = {}
    cursor = start_ms - start_ms % step
    while cursor < end_ms:
        rows = _get("/api/v3/klines", {"symbol": symbol(coin), "interval": interval,
                    "startTime": cursor, "endTime": end_ms - 1, "limit": PAGE}) or []  # fmt: skip
        if not rows:
            break
        for k in rows:
            ts = int(k[0])
            o, h, lo, c, v = (float(x) for x in k[1:6])
            if not (min(o, h, lo, c) > 0 and lo <= min(o, c) and h >= max(o, c) and v >= 0):
                raise DataError(f"Binance: candela impossibile per {coin} ({ts}): {k[1:6]}")
            if start_ms <= ts and ts + step <= end_ms:
                out[ts] = Candle(ts, o, h, lo, c, v)
        cursor = int(rows[-1][0]) + step
        if len(rows) < PAGE:
            break
    times = sorted(out)
    for a, b in zip(times, times[1:], strict=False):
        if b - a != step:
            raise DataError(f"Binance: buco nelle candele di {coin} tra {a} e {b}")
    return [out[t] for t in times]


def book(interval: str, start_ms: int, end_ms: int) -> tuple[dict[str, list[Candle]], list[str]]:
    """The candles of every coin of the class that Binance has, by pair, and the coins it lacks.
    It raises when BTC is missing or stale, or when too few coins are left."""
    out, missing = {}, []
    for coin in data.COINS:
        try:
            candles = klines(coin, interval, start_ms, end_ms)
        except NoMarket:
            missing.append(coin)
            continue
        if candles:
            out[data.pair(coin)] = candles
        else:
            missing.append(coin)
    btc = out.get(data.pair("BTC"))
    step = data.STEP_MS[interval]
    if not btc or end_ms - (btc[-1].ts + step) > STALE_STEPS * step:
        raise DataError("Binance: le candele di BTC mancano o sono ferme, il Falco oggi non si calcola")
    if len(out) < MIN_COINS:
        raise DataError(f"Binance: solo {len(out)} monete su {len(data.COINS)}, il Falco oggi non si calcola")
    return out, missing
