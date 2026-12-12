"""Exam E12 of the library: the London breakout on gold, on 15-minute candles.

The rules are the library's (research/biblioteca.md, E12, committed in dd59714 before the
results were looked at), implemented as written:
- The night's range: the high and the low of the candles opening from 00:00 to 06:45 UTC,
  Monday to Friday. At least 20 candles out of 28, or the day is skipped.
- The entry: the first candle opening from 07:00 to 09:45 UTC that closes outside the range,
  long above the high and short below the low, at its close. One trade a day at most.
- The stop: the other side of the range. A stop nearer than the school's minimum (5 $)
  skips the day. R is the distance from the entry to the stop.
- The exit: the stop, or the target at 2R, or the close of the 19:45 UTC candle. A candle
  touching both the stop and the target counts as the stop.
- Costs: the forex school's spread on gold (0.40 $), half in and half out.
- Placebo: 1,000 series with the same entries, stop distances and exits, and the side drawn
  at random for each trade.
- The first 60% of the trades is the study period, the last 40% the unseen one.

From trading-desk:  uv run --frozen python research/london.py out.json [candles-cache.json]
Reads Twelve Data prices only; it writes nothing to the schools and places no orders.
"""

from __future__ import annotations

import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

API = "https://api.twelvedata.com/time_series"
SYMBOL, INTERVAL = "XAU/USD", "15min"
PAGE = 5000  # the most candles one request gives
MAX_PAGES = 60  # 60 pages of 15-minute candles are about 12 years: a guard against a loop
RATE_TRIES, RATE_WAIT_S = 6, 65  # the source's quota is by the minute
SPREAD = 0.40  # dollars, as MARKETS["XAU/USD"]["spread"] in fx-school/school.py
MIN_STOP = 5.0  # dollars, as MARKETS["XAU/USD"]["min_stop"]
RANGE_FROM, RANGE_TO = 0, 7 * 60  # minutes of the UTC day: the night's range
ENTRY_FROM, ENTRY_TO = 7 * 60, 10 * 60  # candles opening in this window may enter
LAST_BAR = 19 * 60 + 45  # the candle whose close ends the day
MIN_RANGE_BARS = 20
TARGET_R = 2.0
STUDY_SHARE = 0.6
DRAWS, SEED = 1000, 12
MIN_TRADES, MIN_PF_UNSEEN, PLACEBO_PCT = 100, 1.10, 95.0


class Bar(NamedTuple):
    ts: datetime
    open: float
    high: float
    low: float
    close: float


class DataError(Exception):
    """Twelve Data did not answer, or answered with an error: no number is guessed."""


def _minute(ts: datetime) -> int:
    return ts.hour * 60 + ts.minute


def outcome(side: str, entry: float, risk: float, later: list[Bar]) -> tuple[float, str]:
    """The result in R after the spread, and why the trade ended."""
    sign = 1 if side == "long" else -1
    stop, target = entry - sign * risk, entry + sign * TARGET_R * risk
    exit_price, reason = entry, "ora"
    for bar in later:
        hit_stop = bar.low <= stop if sign > 0 else bar.high >= stop
        hit_target = bar.high >= target if sign > 0 else bar.low <= target
        if hit_stop:
            exit_price, reason = stop, "stop"
            break
        if hit_target:
            exit_price, reason = target, "target"
            break
        exit_price = bar.close
    return (sign * (exit_price - entry) - SPREAD) / risk, reason


def day_trade(bars: list[Bar]) -> dict | None:
    """The trade of one day of candles (oldest first), or None when the rule stays out."""
    night = [b for b in bars if RANGE_FROM <= _minute(b.ts) < RANGE_TO]
    if len(night) < MIN_RANGE_BARS:
        return None
    high, low = max(b.high for b in night), min(b.low for b in night)
    day = [b for b in bars if _minute(b.ts) <= LAST_BAR]
    for i, bar in enumerate(day):
        if not ENTRY_FROM <= _minute(bar.ts) < ENTRY_TO:
            continue
        if low <= bar.close <= high:
            continue
        side = "long" if bar.close > high else "short"
        stop = low if side == "long" else high
        risk = abs(bar.close - stop)
        if risk < MIN_STOP:
            return None
        later = day[i + 1 :]
        r, reason = outcome(side, bar.close, risk, later)
        other = "short" if side == "long" else "long"
        return {"day": bar.ts.date().isoformat(), "side": side, "entry": bar.close, "stop": stop,
                "risk": risk, "r": r, "reason": reason,
                "r_other": outcome(other, bar.close, risk, later)[0]}  # fmt: skip
    return None


def trades(bars: list[Bar]) -> list[dict]:
    days: dict[str, list[Bar]] = defaultdict(list)
    for bar in sorted(bars):
        if bar.ts.weekday() < 5:
            days[bar.ts.date().isoformat()].append(bar)
    found = (day_trade(days[d]) for d in sorted(days))
    return [t for t in found if t]


def summary(rows: list[dict]) -> dict:
    rs = [t["r"] for t in rows]
    if not rs:
        return {"n": 0}
    gains, losses = sum(r for r in rs if r > 0), -sum(r for r in rs if r < 0)
    return {"n": len(rs), "media_r": fmean(rs), "totale_r": sum(rs),
            "vinte": sum(r > 0 for r in rs) / len(rs),
            "fattore_di_profitto": gains / losses if losses else None}  # fmt: skip


def placebo(rows: list[dict], draws: int = DRAWS, seed: int = SEED) -> dict:
    """How many random-side series the rule's average R beats, in percent."""
    rng, real = random.Random(seed), fmean(t["r"] for t in rows)
    means = sorted(fmean(t["r"] if rng.random() < 0.5 else t["r_other"] for t in rows)
                   for _ in range(draws))  # fmt: skip
    beaten = sum(m < real for m in means)
    return {"media_r": real, "percentile": 100 * beaten / draws,
            "placebo_95": means[int(0.95 * draws) - 1]}  # fmt: skip


def hourly(bars: list[Bar]) -> dict[int, float]:
    """The average size of a 15-minute candle (high - low, in % of its open) by UTC hour."""
    by_hour: dict[int, list[float]] = defaultdict(list)
    for bar in bars:
        if bar.ts.weekday() < 5 and bar.open > 0:
            by_hour[bar.ts.hour].append((bar.high - bar.low) / bar.open * 100)
    return {h: fmean(v) for h, v in sorted(by_hour.items())}


def verdict(rows: list[dict]) -> dict:
    cut = int(len(rows) * STUDY_SHARE)
    study, unseen = summary(rows[:cut]), summary(rows[cut:])
    longs = summary([t for t in rows if t["side"] == "long"])
    shorts = summary([t for t in rows if t["side"] == "short"])
    fake = placebo(rows) if rows else {"percentile": 0.0}
    pf = unseen.get("fattore_di_profitto")
    checks = {
        "rendimento": study.get("media_r", -1) > 0 and unseen.get("media_r", -1) > 0
        and pf is not None and pf >= MIN_PF_UNSEEN,
        "placebo": fake["percentile"] >= PLACEBO_PCT,
        "due_versi": longs.get("media_r", -1) > 0 and shorts.get("media_r", -1) > 0,
        "abbastanza_casi": len(rows) >= MIN_TRADES,
    }
    return {"tutto": summary(rows), "studio": study, "mai_visto": unseen, "long": longs,
            "short": shorts, "placebo": fake, "criteri": checks,
            "superato": all(checks.values())}  # fmt: skip


def _page(end: str | None) -> list[Bar]:
    params = {"symbol": SYMBOL, "interval": INTERVAL, "outputsize": PAGE, "timezone": "UTC"}
    if end:
        params["end_date"] = end
    url = f"{API}?{urllib.parse.urlencode(params)}"
    body = None
    for attempt in range(RATE_TRIES):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                body = json.load(response)
            break
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):  # the source's way of saying there is nothing that far back
                return []
            if e.code != 429 or attempt == RATE_TRIES - 1:  # 429: the minute's quota is spent
                raise DataError(f"Twelve Data non risponde: {e}") from e
            time.sleep(RATE_WAIT_S)
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            raise DataError(f"Twelve Data non risponde: {e}") from e
    if body.get("status") != "ok":
        if body.get("code") == 400 and "No data" in str(body.get("message")):
            return []
        raise DataError(f"Twelve Data: {body.get('code')} {str(body.get('message'))[:160]}")
    out = []
    for v in body.get("values") or []:
        ts = datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
        o, h, lo, c = (float(v[k]) for k in ("open", "high", "low", "close"))
        if min(o, h, lo, c) > 0 and lo <= min(o, c) and h >= max(o, c):  # else a broken candle
            out.append(Bar(ts, o, h, lo, c))
    return out


def download() -> list[Bar]:
    """All the 15-minute history the source gives, oldest first, without the candle still open."""
    bars: dict[datetime, Bar] = {}
    end = None
    for _ in range(MAX_PAGES):
        page = _page(end)
        new = [b for b in page if b.ts not in bars]
        if not new:
            break
        bars.update((b.ts, b) for b in new)
        end = (min(b.ts for b in new) - timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
        time.sleep(0.3)
    closed = datetime.now(UTC) - timedelta(minutes=15)
    return [bars[t] for t in sorted(bars) if t <= closed]


def cached(path: str | None) -> list[Bar]:
    """The history saved in `path`, or downloaded and saved there: the other exams reuse it."""
    if path and Path(path).exists():
        with open(path, encoding="utf-8") as f:
            return [Bar(datetime.fromisoformat(t), o, h, lo, c) for t, o, h, lo, c in json.load(f)]
    bars = download()
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump([[b.ts.isoformat(), b.open, b.high, b.low, b.close] for b in bars], f)
    return bars


def main(out_path: str, cache_path: str | None = None) -> None:
    bars = cached(cache_path)
    rows = trades(bars)
    report = {"dal": bars[0].ts.isoformat(), "al": bars[-1].ts.isoformat(), "candele": len(bars),
              "esame": verdict(rows), "ore_utc_pct": hourly(bars), "operazioni": rows}  # fmt: skip
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False)
    print(json.dumps({k: report[k] for k in ("dal", "al", "candele", "esame")}, indent=1,
                     ensure_ascii=False))  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:3])
