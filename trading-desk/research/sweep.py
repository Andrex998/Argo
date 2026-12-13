"""Exam E13 of the library: the reversal after the sweep of a level, on gold.

The rules are the library's (research/biblioteca.md, E13, committed in 1bca055 before the
results were looked at), implemented as written:
- Four levels a day: the high and the low of the market day before, and the high and the
  low of the night (candles opening from 00:00 to 06:45 UTC, at least 20 out of 28).
- The sweep: a candle opening from 07:00 to 15:45 UTC that goes under a low and closes back
  above it is a long at its close; over a high and back under it, a short. The first such
  candle of the day counts; one that sweeps both a low and a high skips the day.
- The stop: the sweep candle's extreme, never nearer than the school's 5 $.
- The exit, the costs, the placebo and the two periods are E12's (research/london.py).

Where the text leaves a detail open, the simplest reading, fixed before the run:
- The day before is the last Monday-to-Friday UTC day with candles, whatever their number.
- A day without a valid night range is skipped, as in E12.

From trading-desk:  uv run --frozen python research/sweep.py out.json [candles-cache.json]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict

import london
from london import Bar

SWEEP_FROM, SWEEP_TO = 7 * 60, 16 * 60  # candles opening in this window may be the sweep


def day_trade(bars: list[Bar], prev_high: float, prev_low: float) -> dict | None:
    """The trade of one day of candles (oldest first), given the day before's high and low."""
    night = [b for b in bars if london.RANGE_FROM <= london._minute(b.ts) < london.RANGE_TO]
    if len(night) < london.MIN_RANGE_BARS:
        return None
    lows = (prev_low, min(b.low for b in night))
    highs = (prev_high, max(b.high for b in night))
    day = [b for b in bars if london._minute(b.ts) <= london.LAST_BAR]
    for i, bar in enumerate(day):
        if not SWEEP_FROM <= london._minute(bar.ts) < SWEEP_TO:
            continue
        under = any(bar.low < level < bar.close for level in lows)
        over = any(bar.high > level > bar.close for level in highs)
        if under and over:
            return None
        if not under and not over:
            continue
        side = "long" if under else "short"
        extreme = bar.low if under else bar.high
        risk = max(abs(bar.close - extreme), london.MIN_STOP)
        stop = bar.close - risk if under else bar.close + risk
        later = day[i + 1 :]
        r, reason = london.outcome(side, bar.close, risk, later)
        other = "short" if under else "long"
        return {"day": bar.ts.date().isoformat(), "side": side, "entry": bar.close, "stop": stop,
                "risk": risk, "r": r, "reason": reason,
                "r_other": london.outcome(other, bar.close, risk, later)[0]}  # fmt: skip
    return None


def trades(bars: list[Bar]) -> list[dict]:
    days: dict[str, list[Bar]] = defaultdict(list)
    for bar in sorted(bars):
        if bar.ts.weekday() < 5:
            days[bar.ts.date().isoformat()].append(bar)
    out, before = [], None
    for d in sorted(days):
        if before:
            t = day_trade(days[d], max(b.high for b in before), min(b.low for b in before))
            if t:
                out.append(t)
        before = days[d]
    return out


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
