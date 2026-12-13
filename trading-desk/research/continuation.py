"""Exam E14 of the library: the trend continuation after a pullback, on gold.

The rules are the library's (research/biblioteca.md, E14, committed in 1bca055 before the
results were looked at), implemented as written:
- 4-hour candles are built from the 15-minute ones (blocks starting at 00, 04, 08, 12, 16
  and 20 UTC), Monday to Friday.
- A pivot high is a candle whose high is above the highs of the candle before and of the
  candle after; a pivot low the reverse. A pivot exists only once the candle after has closed.
- The structure is up when, on 4 hours, the last pivot high is above the one before and the
  last pivot low is above the one before; down when both are below.
- B is the last 4-hour pivot low, A the last pivot high. Up, the zone is the lower half
  between B and A; down, the upper half.
- The entry, up: a 15-minute candle closing above the last 15-minute pivot high with its
  close inside the zone, long at the close. Down, the reverse. One position at a time, and
  one trade for each pair of pivots A and B.
- The stop: B for a long, A for a short; nearer than 5 $, no trade.
- The exit: the stop, the target at 2R, or 480 candles of 15 minutes. A candle opening
  beyond the stop exits at its open; one touching both stop and target counts as the stop.
- The costs, the placebo and the two periods are E12's (research/london.py).

Where the text leaves a detail open, the simplest reading, fixed before the run:
- A stop nearer than 5 $ skips that candle only: a later candle of the same pair may enter.
- An entry with fewer than 480 candles of history after it is left out: it could not finish.
- A candle opening beyond the target exits at the target, not at the better open.

From trading-desk:  uv run --frozen python research/continuation.py out.json [cache.json]
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

import london
from london import Bar

BLOCK_HOURS = 4
MAX_BARS = 480  # five market days of 15-minute candles
QUARTER = timedelta(minutes=15)


def four_hour(bars: list[Bar]) -> list[Bar]:
    """The 4-hour candles of `bars` (15-minute, oldest first), each stamped with its start."""
    out: list[Bar] = []
    for bar in bars:
        start = bar.ts.replace(hour=bar.ts.hour // BLOCK_HOURS * BLOCK_HOURS, minute=0)
        if out and out[-1].ts == start:
            last = out[-1]
            out[-1] = Bar(start, last.open, max(last.high, bar.high), min(last.low, bar.low),
                          bar.close)  # fmt: skip
        else:
            out.append(Bar(start, bar.open, bar.high, bar.low, bar.close))
    return out


def pivots(bars: list[Bar], width: timedelta) -> list[tuple[datetime, str, float, datetime]]:
    """Each pivot as (the moment it is known, "high" or "low", its price, its candle's start).
    It is known when the candle after it has closed."""
    out = []
    for before, bar, after in zip(bars, bars[1:], bars[2:], strict=False):
        known = after.ts + width
        if bar.high > before.high and bar.high > after.high:
            out.append((known, "high", bar.high, bar.ts))
        if bar.low < before.low and bar.low < after.low:
            out.append((known, "low", bar.low, bar.ts))
    return sorted(out, key=lambda p: p[0])


def outcome(side: str, entry: float, risk: float, later: list[Bar]) -> tuple[float, str, int]:
    """The result in R after the spread, why the trade ended, and how many candles it lasted."""
    sign = 1 if side == "long" else -1
    stop, target = entry - sign * risk, entry + sign * london.TARGET_R * risk
    exit_price, reason, held = entry, "tempo", 0
    for bar in later:
        held += 1
        if (bar.open <= stop) if sign > 0 else (bar.open >= stop):
            exit_price, reason = bar.open, "stop"
            break
        if (bar.low <= stop) if sign > 0 else (bar.high >= stop):
            exit_price, reason = stop, "stop"
            break
        if (bar.high >= target) if sign > 0 else (bar.low <= target):
            exit_price, reason = target, "target"
            break
        exit_price = bar.close
    return (sign * (exit_price - entry) - london.SPREAD) / risk, reason, held


def _signal(bar: Bar, highs: list, lows: list, high15: float | None, low15: float | None):
    """The side, the stop and the pivots' pair for this candle's close, or None."""
    if len(highs) < 2 or len(lows) < 2:
        return None
    (h1, _), (a, a_id) = highs[-2:]
    (l1, _), (b, b_id) = lows[-2:]
    if a <= b:
        return None
    mid = (a + b) / 2
    if a > h1 and b > l1 and high15 is not None and bar.close > high15 and b <= bar.close <= mid:
        return "long", b, (a_id, b_id)
    if a < h1 and b < l1 and low15 is not None and bar.close < low15 and mid <= bar.close <= a:
        return "short", a, (a_id, b_id)
    return None


def trades(bars: list[Bar]) -> list[dict]:
    bars = sorted(b for b in bars if b.ts.weekday() < 5)
    known4 = pivots(four_hour(bars), timedelta(hours=BLOCK_HOURS))
    highs, lows, used, rows = [], [], set(), []
    high15 = low15 = None
    next4, busy_until = 0, -1
    for i in range(2, len(bars) - MAX_BARS):
        bar, mid, first = bars[i], bars[i - 1], bars[i - 2]
        while next4 < len(known4) and known4[next4][0] <= bar.ts + QUARTER:
            _, kind, price, start = known4[next4]
            (highs if kind == "high" else lows).append((price, start))
            next4 += 1
        if mid.high > first.high and mid.high > bar.high:
            high15 = mid.high
        if mid.low < first.low and mid.low < bar.low:
            low15 = mid.low
        if i <= busy_until:
            continue
        signal = _signal(bar, highs, lows, high15, low15)
        if not signal or signal[2] in used:
            continue
        side, stop, pair = signal
        risk = abs(bar.close - stop)
        if risk < london.MIN_STOP:
            continue
        later = bars[i + 1 : i + 1 + MAX_BARS]
        r, reason, held = outcome(side, bar.close, risk, later)
        other = "short" if side == "long" else "long"
        rows.append({"day": bar.ts.date().isoformat(), "side": side, "entry": bar.close,
                     "stop": stop, "risk": risk, "r": r, "reason": reason, "candele": held,
                     "r_other": outcome(other, bar.close, risk, later)[0]})  # fmt: skip
        used.add(pair)
        busy_until = i + held
    return rows


def main(out_path: str, cache_path: str | None = None) -> None:
    bars = london.cached(cache_path)
    rows = trades(bars)
    report = {"dal": bars[0].ts.isoformat(), "al": bars[-1].ts.isoformat(), "candele": len(bars),
              "esame": london.verdict(rows), "operazioni": rows}  # fmt: skip
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False)
    print(json.dumps({k: report[k] for k in ("dal", "al", "candele", "esame")}, indent=1,
                     ensure_ascii=False))  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:3])
