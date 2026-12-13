"""Exams E16, E17 and E18 of the library: three tactics for the forex wing of the school.

- E16: carry on interest rates among the school's 8 currencies.
- E17: against the large speculators when their futures position is at an extreme (CFTC).
- E18: the 12-month trend on the school's 9 markets (the second try of the trend family).

The rules and the pass criteria are the library's (research/biblioteca.md, committed in
f5e0f4c before any return was looked at), implemented as written. Where the text leaves a
detail open, the simplest reading, fixed before the run:

- Days. A day is a date with a price in the Federal Reserve's H.10 series (the currencies)
  or a Monday-to-Friday candle of Twelve Data (gold, SLV). A market without a price on a
  day keeps its position and its last price.
- Decision days. E16 and E18: the last H.10 day of every complete calendar month. E17: for
  every CFTC report, the first H.10 day on or after the report date plus 6 days (plus 13
  for the extra week of delay).
- Money as the school counts it (school.usd, school.notional): positions are held in
  units, a weight is a dollar value over the equity of that day.
- Costs: |units changed| x 2 x the school's spread (spread plus an equal slippage).
- Interest: for every calendar day since the previous day, value x (base rate - quote
  rate) / 360 for a long, the opposite for a short, minus the markup on the absolute value.
  Gold and SLV pay no interest of their own: their base rate is zero. The rates are
  refreshed on every decision day.
- A rate for a day in month M is the value of month M-2, or the latest one before it, at
  most 12 months older.
- E16 ties in the ranking are broken by the currency's name, so the run is repeatable.
- E17 percentile: the share of the other values in the window that are below the last one.
  Short at 0.9 or more, long at 0.1 or less.
- E17 episode: consecutive decision days with the same sign on one market.
- vol60: the population standard deviation of the last 60 daily returns x sqrt(260), as in
  E11; the Sharpe uses the same 260 on the daily returns of the equity curve.
- A calendar year is complete when the period covers all of it. The last 5 years start on
  the last day on or before the same date five years before the end.
- The placebo's 95th percentile is the 951st of the 1,000 sorted Sharpes (the 976th for
  97.5), as in research/placebo.py. Seed 2026.

Run: python research/valute.py e16|e17|e18|e18-lungo|all [out.json]
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import random
import statistics
import sys
import urllib.error
import urllib.request
import zipfile
from bisect import bisect_right
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fx-school"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fx_trend  # noqa: E402  the Twelve Data loader of E11, for gold and SLV
import school  # noqa: E402  fx-school/school.py: the spreads and the money

CACHE = Path(os.environ.get("VALUTE_CACHE", str(Path(__file__).parent / "data" / "valute")))
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
CFTC = "https://www.cftc.gov/files/dea/history/"
AGENT = "Mozilla/5.0 (compatible; research-reader)"

# the H.10 series of each school pair, quoted the same way as the pair
FX_SERIES = {
    "EUR/USD": "DEXUSEU",
    "GBP/USD": "DEXUSUK",
    "AUD/USD": "DEXUSAL",
    "NZD/USD": "DEXUSNZ",
    "USD/JPY": "DEXJPUS",
    "USD/CHF": "DEXSZUS",
    "USD/CAD": "DEXCAUS",
}
RATE_CODES = {
    "USD": "US",
    "EUR": "EZ",
    "GBP": "GB",
    "AUD": "AU",
    "NZD": "NZ",
    "JPY": "JP",
    "CHF": "CH",
    "CAD": "CA",
}
PAIR_OF = {s.replace("USD", "").strip("/"): s for s in FX_SERIES}  # "EUR" -> "EUR/USD"
METALS = ("XAU/USD", "SLV")
COT_CODES = {
    "EUR/USD": "099741",
    "USD/JPY": "097741",
    "GBP/USD": "096742",
    "AUD/USD": "232741",
    "USD/CAD": "090741",
    "USD/CHF": "092741",
    "NZD/USD": "112741",
    "XAU/USD": "088691",
}
COT_FIRST = "1999-01-01"  # before it the euro contract was the ECU and reports were not weekly
COT_FILES = ["deacot1986_2016.zip"] + [f"deacot{y}.zip" for y in range(2017, 2027)]
# reports published weeks late during US government shutdowns: not used (E17)
COT_LATE = (
    ("2013-09-24", "2013-11-05"),
    ("2018-12-18", "2019-03-05"),
    ("2025-09-23", "2026-01-27"),
)

CAPITAL = school.CAPITAL
DAYS_PER_YEAR = 260
YEAR_DAYS = 360.0  # money-market convention for the interest
RATE_LAG, RATE_STALE = 2, 12  # months
MARKUP = 0.01  # a retail broker's markup on the swap, per year
VOL_DAYS, TARGET = 60, 0.10
CAP_MARKET, CAP_GROSS, BAND = 0.5, 3.0, 0.25
CARRY_LEGS = 3
COT_WEEKS, COT_HIGH, COT_LOW = 156, 0.9, 0.1
COT_DELAY = 6  # days from the report's date to the Monday after its publication
TREND_DAYS = 252
AFTER_BOOKS = "2011-01-01"
SIMS, SEED = 1000, 2026
MIN_SHARPE, MIN_POSITIVE_YEARS, MAX_DROP, MIN_T, MIN_EPISODES = 0.3, 0.6, 0.25, 2.0, 30


class DataError(Exception):
    """A source did not answer or answered something that cannot be used."""


# --- data ------------------------------------------------------------------------------------


def fetch(url: str, path: Path) -> Path:
    """Download once; the file is kept as it came."""
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = response.read()
    except (urllib.error.URLError, TimeoutError) as error:
        raise DataError(f"{url}: non risponde ({error})") from error
    if not body:
        raise DataError(f"{url}: risposta vuota")
    path.write_bytes(body)
    return path


def read_fred(text: str) -> dict[str, float]:
    """A FRED csv as {date: value}; missing values (empty or ".") are skipped."""
    out = {}
    for row in list(csv.reader(io.StringIO(text)))[1:]:
        if len(row) < 2:
            continue
        try:
            value = float(row[1])
        except ValueError:
            continue
        if math.isfinite(value):
            out[row[0]] = value
    return out


def fx_prices(cache: Path = CACHE) -> dict[str, dict[str, float]]:
    out = {}
    for symbol, series in FX_SERIES.items():
        rows = read_fred(fetch(FRED + series, cache / f"{series}.csv").read_text())
        bad = [d for d, p in rows.items() if p <= 0]
        if bad or len(rows) < 1000:
            raise DataError(f"{series}: {len(rows)} prezzi, {len(bad)} non positivi")
        out[symbol] = rows
    return out


def rates(cache: Path = CACHE) -> dict[str, dict[str, float]]:
    """{currency: {"YYYY-MM": 3-month rate in percent}}"""
    out = {}
    for ccy, code in RATE_CODES.items():
        series = f"IR3TIB01{code}M156N"
        rows = read_fred(fetch(FRED + series, cache / f"{series}.csv").read_text())
        if len(rows) < 100:
            raise DataError(f"{series}: solo {len(rows)} mesi")
        out[ccy] = {d[:7]: v for d, v in rows.items()}
    return out


def metal_prices() -> dict[str, dict[str, float]]:
    """Gold and SLV daily closes from Twelve Data, read and cleaned as E11 does."""
    fx_trend.download()
    candles, _ = fx_trend.load()
    return {s: {c.start[:10]: c.close for c in candles[s]} for s in METALS}


def month_back(month: str, n: int) -> str:
    y, m = int(month[:4]), int(month[5:7])
    k = y * 12 + (m - 1) - n
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def rate_at(table: dict[str, dict[str, float]], ccy: str, day: str) -> float | None:
    """The rate one may know on `day`: month M-2, or the latest before it, 12 months at most."""
    rows = table.get(ccy, {})
    for back in range(RATE_LAG, RATE_LAG + RATE_STALE + 1):
        value = rows.get(month_back(day[:7], back))
        if value is not None:
            return value
    return None


def sides(symbol: str) -> tuple[str | None, str | None]:
    """The two currencies of a market; a metal has no rate of its own."""
    if symbol in METALS:
        return None, "USD"
    base, quote = symbol.split("/")
    return base, quote


def carry_rate(table: dict, symbol: str, day: str) -> float | None:
    """Yearly interest, as a fraction, of one dollar held long in the market."""
    base, quote = sides(symbol)
    rq = rate_at(table, quote, day)
    rb = 0.0 if base is None else rate_at(table, base, day)
    if rq is None or rb is None:
        return None
    return (rb - rq) / 100.0


def read_cot(files: list[Path]) -> dict[str, list[tuple[str, float]]]:
    """{market: [(report date, (long - short of the non-commercials) / open interest)]}"""
    by_code = {code: symbol for symbol, code in COT_CODES.items()}
    out: dict[str, dict[str, float]] = defaultdict(dict)
    for path in files:
        with zipfile.ZipFile(path) as archive:
            name = archive.namelist()[0]
            with archive.open(name) as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="latin-1"))
                head = [h.strip() for h in next(reader)]
                try:
                    i_day = head.index("As of Date in Form YYYY-MM-DD")
                    i_code = head.index("CFTC Contract Market Code")
                    i_oi = head.index("Open Interest (All)")
                    i_long = head.index("Noncommercial Positions-Long (All)")
                    i_short = head.index("Noncommercial Positions-Short (All)")
                except ValueError as error:
                    raise DataError(f"{path.name}: colonne non riconosciute ({error})") from error
                for row in reader:
                    symbol = by_code.get(row[i_code].strip())
                    day = row[i_day].strip()
                    if symbol is None or day < COT_FIRST:
                        continue
                    try:
                        oi, lng, sht = float(row[i_oi]), float(row[i_long]), float(row[i_short])
                    except ValueError:
                        continue
                    if oi <= 0 or lng < 0 or sht < 0:
                        continue
                    out[symbol][day] = (lng - sht) / oi
    missing = [s for s in COT_CODES if len(out.get(s, {})) < COT_WEEKS]
    if missing:
        raise DataError(f"CFTC: troppo pochi rapporti per {', '.join(missing)}")
    return {s: sorted(rows.items()) for s, rows in out.items()}


def cot(cache: Path = CACHE) -> dict[str, list[tuple[str, float]]]:
    return read_cot([fetch(CFTC + name, cache / name) for name in COT_FILES])


# --- the portfolio ---------------------------------------------------------------------------


def changes(new: float, held: float, band: float) -> bool:
    if band <= 0:
        return new != held
    return abs(new - held) > band * abs(held)


def simulate(
    days: list[str],
    prices: dict[str, dict[str, float]],
    targets: dict[str, dict[str, float]],
    table: dict | None = None,
    markup: float = 0.0,
    cost_mult: float = 1.0,
    band: float = 0.0,
    capital: float = CAPITAL,
) -> dict:
    """Walk the days: mark to market, add the interest, then trade to the day's targets.

    `targets[day]` holds the weight wanted for every market traded that day (a market that
    is not named goes to zero). With `table` (the rates) the interest is counted."""
    symbols = sorted({s for row in targets.values() for s in row})
    units = dict.fromkeys(symbols, 0.0)
    last: dict[str, float] = {}
    yearly: dict[str, float | None] = dict.fromkeys(symbols)
    equity, costs, interest, turnover = capital, 0.0, 0.0, 0.0
    made: dict[str, float] = defaultdict(float)
    curve, previous = [], None
    for day in days:
        for s in symbols:
            price = prices[s].get(day)
            if price is None:
                continue
            if units[s]:
                gain = school.usd(s, units[s], price - last[s], price)
                equity += gain
                made[s] += gain
            last[s] = price
        if table is not None and previous is not None:
            span = (date.fromisoformat(day) - date.fromisoformat(previous)).days / YEAR_DAYS
            for s in symbols:
                if not units[s] or yearly[s] is None:
                    continue
                value = school.notional(s, units[s], last[s])
                got = (value * yearly[s] - abs(value) * markup) * span
                equity += got
                interest += got
                made[s] += got
        row = targets.get(day)
        if row is not None and equity > 0:
            for s in symbols:
                price = prices[s].get(day)
                if price is None:
                    continue
                if table is not None:
                    yearly[s] = carry_rate(table, s, day)
                want = row.get(s, 0.0)
                held = school.notional(s, units[s], price) / equity
                if not changes(want, held, band):
                    continue
                per_unit = price if school.MARKETS[s]["usd"] == "quote" else 1.0
                new_units = want * equity / per_unit
                moved = abs(new_units - units[s])
                paid = school.usd(s, moved, 2 * school.MARKETS[s]["spread"] * cost_mult, price)
                equity -= paid
                costs += paid
                made[s] -= paid
                turnover += abs(school.notional(s, moved, price))
                units[s] = new_units
        curve.append((day, equity))
        previous = day
    return {
        "curve": curve,
        "costs": costs,
        "interest": interest,
        "turnover": turnover,
        "made": dict(made),
    }


def vol60(series: list[float], i: int) -> float | None:
    """Yearly volatility of the last 60 daily returns up to index i."""
    if i < VOL_DAYS:
        return None
    rets = [series[k] / series[k - 1] - 1 for k in range(i - VOL_DAYS + 1, i + 1)]
    vol = statistics.pstdev(rets) * math.sqrt(DAYS_PER_YEAR)
    return vol if vol > 0 else None


def capped(weights: dict[str, float]) -> dict[str, float]:
    out = {s: max(-CAP_MARKET, min(CAP_MARKET, w)) for s, w in weights.items()}
    gross = sum(abs(w) for w in out.values())
    return {s: w * CAP_GROSS / gross for s, w in out.items()} if gross > CAP_GROSS else out


class Series:
    """A market's prices in order, with the index of the last one on or before a day."""

    def __init__(self, rows: dict[str, float]):
        self.days = sorted(rows)
        self.values = [rows[d] for d in self.days]

    def at(self, day: str) -> int:
        return bisect_right(self.days, day) - 1


def month_ends(days: list[str]) -> list[str]:
    """The last day of every complete calendar month in `days` (the last month is left out)."""
    out = [a for a, b in zip(days, days[1:], strict=False) if a[:7] != b[:7]]
    return out


# --- E16: carry ------------------------------------------------------------------------------


def carry_pick(known: dict[str, float], legs: int = CARRY_LEGS) -> tuple[list[str], list[str]]:
    """The currencies to hold long (highest rates) and short (lowest), names break ties."""
    order = sorted(known, key=lambda c: (-known[c], c))
    return order[:legs], order[-legs:]


def pair_weights(long: list[str], short: list[str]) -> dict[str, float]:
    """Currencies against the dollar as weights on the school's pairs; the dollar is no trade."""
    out = dict.fromkeys(FX_SERIES, 0.0)
    for names, side in ((long, 1.0), (short, -1.0)):
        for ccy in names:
            if ccy == "USD":
                continue
            symbol = PAIR_OF[ccy]
            direct = school.MARKETS[symbol]["usd"] == "quote"  # EUR/USD: long the pair
            out[symbol] += (side if direct else -side) / len(names)
    return out


def carry_targets(
    ends: list[str],
    table: dict,
    legs: int = CARRY_LEGS,
    exclude: frozenset = frozenset(),
    rng: random.Random | None = None,
) -> dict[str, dict[str, float]]:
    """Month-end weights. With `rng` the two legs are drawn at random (the placebo)."""
    pool = [c for c in RATE_CODES if c not in exclude]
    out = {}
    for day in ends:
        known = {c: rate_at(table, c, day) for c in pool}
        if any(v is None for v in known.values()):
            continue  # the period starts when every currency has its rate
        if rng is None:
            long, short = carry_pick(known, legs)
        else:
            drawn = rng.sample(sorted(known), 2 * legs)
            long, short = drawn[:legs], drawn[legs:]
        out[day] = pair_weights(long, short)
    return out


# --- E17: against the speculators ------------------------------------------------------------


def cot_signal(values: list[float], k: int, weeks: int = COT_WEEKS, high: float = COT_HIGH) -> int:
    """-1 when the index is in the top share of its last `weeks` values, +1 at the bottom.

    The sign is for the currency (or gold) itself: -1 means against speculators who are
    long. It needs `weeks` values up to k, otherwise 0."""
    if k + 1 < weeks:
        return 0
    window = values[k + 1 - weeks : k + 1]
    below = sum(1 for v in window[:-1] if v < window[-1]) / (weeks - 1)
    if below >= high:
        return -1
    if below <= 1 - high:
        return 1
    return 0


def late(day: str) -> bool:
    return any(a <= day <= b for a, b in COT_LATE)


def action_day(report: str, fx_days: list[str], delay: int = COT_DELAY) -> str | None:
    """The first day with a price on or after the report's date plus the delay."""
    wanted = (date.fromisoformat(report) + timedelta(days=delay)).isoformat()
    i = bisect_right(fx_days, wanted)
    if i and fx_days[i - 1] == wanted:
        return wanted
    return fx_days[i] if i < len(fx_days) else None


def cot_signs(
    reports: dict[str, list[tuple[str, float]]],
    fx_days: list[str],
    weeks: int = COT_WEEKS,
    high: float = COT_HIGH,
    delay: int = COT_DELAY,
    start: str = "2002-01-01",
) -> dict[str, dict[str, int]]:
    """{decision day: {market: sign for the currency}}; a late report gives no position."""
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for symbol, rows in reports.items():
        values = [v for _, v in rows]
        for k, (report, _) in enumerate(rows):
            day = action_day(report, fx_days, delay)
            if day is None or day < start:
                continue
            out[day][symbol] = 0 if late(report) else cot_signal(values, k, weeks, high)
    return dict(sorted(out.items()))


def pair_sign(symbol: str, sign: int) -> int:
    """A sign for the currency as a sign for the school's pair (USD/JPY is the yen upside down)."""
    return sign if school.MARKETS[symbol]["usd"] == "quote" else -sign


def cot_targets(
    signs: dict[str, dict[str, int]], series: dict[str, Series]
) -> dict[str, dict[str, float]]:
    out = {}
    n = len(COT_CODES)
    for day, row in signs.items():
        weights = {}
        for symbol, sign in row.items():
            i = series[symbol].at(day)
            vol = vol60(series[symbol].values, i) if i >= 0 else None
            weights[symbol] = 0.0 if vol is None else pair_sign(symbol, sign) * (TARGET / n) / vol
        out[day] = {s: max(-CAP_MARKET, min(CAP_MARKET, w)) for s, w in weights.items()}
    return out


def episodes(signs: dict[str, dict[str, int]]) -> list[tuple[str, list[str]]]:
    """Runs of consecutive decision days with the same non-zero sign on one market."""
    days = list(signs)
    out = []
    for symbol in sorted({s for row in signs.values() for s in row}):
        run, held = [], 0
        for day in days:
            sign = signs[day].get(symbol, 0)
            if sign != held and run:
                out.append((symbol, run))
                run = []
            if sign:
                run.append(day)
            held = sign
        if run:
            out.append((symbol, run))
    return out


def coin_episodes(
    signs: dict[str, dict[str, int]], rng: random.Random
) -> dict[str, dict[str, int]]:
    """The same episodes, each with its side decided by a fair coin."""
    out = {day: dict.fromkeys(row, 0) for day, row in signs.items()}
    for symbol, run in episodes(signs):
        side = rng.choice((-1, 1))
        for day in run:
            out[day][symbol] = side
    return out


# --- E18: the 12-month trend -----------------------------------------------------------------


def trend_targets(
    ends: list[str],
    series: dict[str, Series],
    table: dict,
    lookback: int = TREND_DAYS,
    exclude: frozenset = frozenset(),
    rng: random.Random | None = None,
) -> dict[str, dict[str, float]]:
    """Month-end weights: the sign of the return over `lookback` days, sized as in E11.

    With `rng` every sign is drawn at random (the placebo)."""
    out = {}
    for day in ends:
        ready = {}
        for symbol, one in series.items():
            i = one.at(day)
            if symbol in exclude or i < lookback or carry_rate(table, symbol, day) is None:
                continue
            vol = vol60(one.values, i)
            if vol is None:
                continue
            move = one.values[i] / one.values[i - lookback] - 1
            sign = (move > 0) - (move < 0) if rng is None else rng.choice((-1, 1))
            ready[symbol] = (sign, vol)
        if ready:
            n = len(ready)
            out[day] = capped({s: sign * (TARGET / n) / vol for s, (sign, vol) in ready.items()})
    return out


# --- measures --------------------------------------------------------------------------------


def daily_returns(curve: list[tuple[str, float]]) -> list[float]:
    return [b[1] / a[1] - 1 for a, b in zip(curve, curve[1:], strict=False) if a[1] > 0]


def sharpe(curve: list[tuple[str, float]]) -> float:
    rets = daily_returns(curve)
    if len(rets) < 2:
        return 0.0
    spread = statistics.pstdev(rets)
    return statistics.fmean(rets) / spread * math.sqrt(DAYS_PER_YEAR) if spread > 0 else 0.0


def max_drop(curve: list[tuple[str, float]]) -> float:
    top, worst = -math.inf, 0.0
    for _, value in curve:
        top = max(top, value)
        worst = max(worst, 1 - value / top)
    return worst


def calendar_years(curve: list[tuple[str, float]]) -> dict[str, float]:
    """The return of every complete calendar year of the curve."""
    last_of: dict[str, float] = {}
    for day, value in curve:
        last_of[day[:4]] = value
    years = sorted(last_of)
    out = {}
    for prev, year in zip(years, years[1:], strict=False):
        if year != years[-1] or curve[-1][0][5:] >= "12-24":
            out[year] = last_of[year] / last_of[prev] - 1
    return out


def since(curve: list[tuple[str, float]], day: str) -> float:
    """The return from the last point on or before `day` to the end."""
    start = curve[0][1]
    for d, value in curve:
        if d > day:
            break
        start = value
    return curve[-1][1] / start - 1


def years_before(day: str, n: int) -> str:
    y, rest = int(day[:4]), day[4:]
    return f"{y - n:04d}{'-02-28' if rest == '-02-29' else rest}"


def figures(run: dict) -> dict:
    curve = run["curve"]
    years = calendar_years(curve)
    span = (date.fromisoformat(curve[-1][0]) - date.fromisoformat(curve[0][0])).days / 365.25
    total = curve[-1][1] / curve[0][1] - 1
    rets = daily_returns(curve)
    return {
        "dal": curve[0][0],
        "al": curve[-1][0],
        "finale": round(curve[-1][1], 2),
        "rendimento": total,
        "annuo": (1 + total) ** (1 / span) - 1 if span > 0 and total > -1 else -1.0,
        "volatilita": statistics.pstdev(rets) * math.sqrt(DAYS_PER_YEAR) if len(rets) > 1 else 0.0,
        "sharpe": sharpe(curve),
        "calo_massimo": max_drop(curve),
        "anni": years,
        "anni_positivi": sum(1 for v in years.values() if v > 0),
        "dal_2011": since(curve, AFTER_BOOKS),
        "ultimi_5_anni": since(curve, years_before(curve[-1][0], 5)),
        "costi": run["costs"],
        "interessi": run["interest"],
        "giri_l_anno": run["turnover"] / CAPITAL / span if span > 0 else 0.0,
        "per_mercato": {s: round(v, 2) for s, v in sorted(run["made"].items())},
    }


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def beaten(real: float, draws: list[float]) -> float:
    return sum(1 for d in draws if d < real) / len(draws)


def t_stat(curve: list[tuple[str, float]], marks: list[str]) -> float:
    """The t of the returns between consecutive marks (weekly decision days)."""
    value = dict(curve)
    points = [value[d] for d in marks if d in value]
    rets = [b / a - 1 for a, b in zip(points, points[1:], strict=False) if a > 0]
    if len(rets) < 2:
        return 0.0
    spread = statistics.stdev(rets)
    return statistics.fmean(rets) / spread * math.sqrt(len(rets)) if spread > 0 else 0.0


def basics(f: dict) -> dict[str, bool]:
    years = f["anni"]
    return {
        "sharpe": f["sharpe"] >= MIN_SHARPE,
        "anni_positivi": bool(years) and f["anni_positivi"] / len(years) >= MIN_POSITIVE_YEARS,
    }


def best_market(run: dict) -> str:
    return max(run["made"], key=lambda s: run["made"][s])


# --- the three exams -------------------------------------------------------------------------


def exam_e16(fx: dict, table: dict, sims: int = SIMS) -> dict:
    days = sorted(set().union(*[set(p) for p in fx.values()]))
    ends = month_ends(days)

    def run(legs=CARRY_LEGS, markup=MARKUP, cost_mult=1.0, exclude=frozenset(), rng=None):
        targets = carry_targets(ends, table, legs, exclude, rng)
        span = [d for d in days if d >= min(targets)]
        return simulate(span, fx, targets, table, markup, cost_mult)

    main = run()
    f = figures(main)
    best = best_market(main).replace("USD", "").strip("/")
    without = figures(run(exclude=frozenset({best})))
    variants = {
        "b_2_contro_2": figures(run(legs=2)),
        "c_senza_ricarico": figures(run(markup=0.0)),
        "d_ricarico_2_costi_doppi": figures(run(markup=2 * MARKUP, cost_mult=2.0)),
    }
    rng = random.Random(SEED)
    draws = [sharpe(run(rng=rng)["curve"]) for _ in range(sims)]
    wall = percentile(draws, 0.95)
    criteria = {
        **basics(f),
        "placebo": f["sharpe"] > wall,
        "senza_la_migliore": without["rendimento"] > 0,
        "dal_2011": f["dal_2011"] > 0,
        "ultimi_5_anni": f["ultimi_5_anni"] > 0,
        "calo": f["calo_massimo"] <= MAX_DROP,
        "vicini": variants["b_2_contro_2"]["rendimento"] > 0
        and variants["d_ricarico_2_costi_doppi"]["rendimento"] > 0,
    }
    return {
        "esame": "E16",
        "risultato": f,
        "migliore": best,
        "senza_la_migliore": without,
        "varianti": variants,
        "placebo": {
            "p95": wall,
            "battuti": beaten(f["sharpe"], draws),
            "mediana": percentile(draws, 0.5),
        },
        "criteri": criteria,
        "passa": all(criteria.values()),
    }


def exam_e17(fx: dict, metals: dict, reports: dict, sims: int = SIMS) -> dict:
    prices = {**fx, "XAU/USD": metals["XAU/USD"]}
    series = {s: Series(prices[s]) for s in COT_CODES}
    fx_days = sorted(set().union(*[set(p) for p in fx.values()]))
    days = sorted(set(fx_days) | set(prices["XAU/USD"]))

    def signs_of(weeks=COT_WEEKS, high=COT_HIGH, delay=COT_DELAY):
        return cot_signs(reports, fx_days, weeks, high, delay)

    def run(signs, cost_mult=1.0, exclude=frozenset()):
        kept = {d: {s: v for s, v in row.items() if s not in exclude} for d, row in signs.items()}
        targets = cot_targets(kept, series)
        span = [d for d in days if d >= min(targets)]
        return simulate(span, prices, targets, cost_mult=cost_mult)

    base = signs_of()
    main = run(base)
    f = figures(main)
    marks = list(base)
    best = best_market(main)
    mirror = figures(run({d: {s: -v for s, v in row.items()} for d, row in base.items()}))
    checks = {
        "senza_il_migliore": figures(run(base, exclude=frozenset({best}))),
        "ritardo_una_settimana": figures(run(signs_of(delay=COT_DELAY + 7))),
        "costi_doppi": figures(run(base, cost_mult=2.0)),
    }
    variants = {
        "b_soglie_20_80": figures(run(signs_of(high=0.8))),
        "c_104_settimane": figures(run(signs_of(weeks=104))),
        "d_208_settimane": figures(run(signs_of(weeks=208))),
    }
    rng = random.Random(SEED)
    draws = [sharpe(run(coin_episodes(base, rng))["curve"]) for _ in range(sims)]
    wall = percentile(draws, 0.95)
    count = len(episodes(base))
    t = t_stat(main["curve"], marks)
    same_sign = all((v["rendimento"] > 0) == (f["rendimento"] > 0) for v in variants.values())
    criteria = {
        **basics(f),
        "t": t >= MIN_T,
        "placebo": f["sharpe"] > wall,
        "senza_il_migliore": checks["senza_il_migliore"]["rendimento"] > 0,
        "ultimi_5_anni": f["ultimi_5_anni"] > 0,
        "ritardo_e_costi": checks["ritardo_una_settimana"]["rendimento"] > 0
        and checks["costi_doppi"]["rendimento"] > 0,
        "vicini": same_sign,
        "campione": count >= MIN_EPISODES,
    }
    return {
        "esame": "E17",
        "risultato": f,
        "t": t,
        "episodi": count,
        "migliore": best,
        "specchio": mirror,
        "controlli": checks,
        "varianti": variants,
        "placebo": {
            "p95": wall,
            "battuti": beaten(f["sharpe"], draws),
            "mediana": percentile(draws, 0.5),
        },
        "criteri": criteria,
        "passa": all(criteria.values()),
    }


def all_rates_from(ends: list[str], table: dict) -> list[str]:
    """The month ends from the first one on which every currency has its rate."""
    for k, day in enumerate(ends):
        if all(rate_at(table, c, day) is not None for c in RATE_CODES):
            return ends[k:]
    return []


def exam_e18(
    fx: dict, metals: dict, table: dict, sims: int = SIMS, long_history: bool = False
) -> dict:
    """The period is the exam card's: from the month end on which all 8 currencies have a
    rate (mid 2002). `long_history` starts each pair as soon as its own two rates exist
    (1972): an observation outside the verdict."""
    prices = {**fx, **metals}
    series = {s: Series(rows) for s, rows in prices.items()}
    fx_days = sorted(set().union(*[set(p) for p in fx.values()]))
    days = sorted(set(fx_days).union(*[set(p) for p in metals.values()]))
    ends = month_ends(fx_days)
    if not long_history:
        ends = all_rates_from(ends, table)

    def run(lookback=TREND_DAYS, exclude=frozenset(), rng=None, only=None):
        chosen = series if only is None else {only: series[only]}
        targets = trend_targets(ends, chosen, table, lookback, exclude, rng)
        span = [d for d in days if d >= min(targets)]
        return simulate(span, prices, targets, table, MARKUP, band=BAND)

    main = run()
    f = figures(main)
    best = best_market(main)
    without = figures(run(exclude=frozenset({best})))
    variants = {
        "b_189_giorni": figures(run(lookback=189)),
        "c_126_giorni": figures(run(lookback=126)),
    }
    rng = random.Random(SEED)
    draws = [sharpe(run(rng=rng)["curve"]) for _ in range(sims)]
    wall = percentile(draws, 0.975)
    same_sign = all((v["rendimento"] > 0) == (f["rendimento"] > 0) for v in variants.values())
    criteria = {
        **basics(f),
        "placebo": f["sharpe"] > wall,
        "senza_il_migliore": without["rendimento"] > 0,
        "ultimi_5_anni": f["ultimi_5_anni"] > 0,
        "dal_2011": f["dal_2011"] > 0,
        "vicini": same_sign,
    }
    return {
        "esame": "E18",
        "risultato": f,
        "migliore": best,
        "senza_il_migliore": without,
        "varianti": variants,
        "oro_da_solo": figures(run(only="XAU/USD")),
        "placebo": {
            "p975": wall,
            "battuti": beaten(f["sharpe"], draws),
            "mediana": percentile(draws, 0.5),
        },
        "criteri": criteria,
        "passa": all(criteria.values()),
    }


def main(which: str, out_path: str | None = None) -> None:
    fx, table = fx_prices(), rates()
    results = {}
    if which in ("e16", "all"):
        results["E16"] = exam_e16(fx, table)
    if which in ("e17", "e18", "e18-lungo", "all"):
        metals = metal_prices()
        if which in ("e17", "all"):
            results["E17"] = exam_e17(fx, metals, cot())
        if which in ("e18", "all"):
            results["E18"] = exam_e18(fx, metals, table)
        if which == "e18-lungo":
            results["E18-lungo"] = exam_e18(fx, metals, table, long_history=True)
    text = json.dumps(results, indent=1, ensure_ascii=False)
    if out_path:
        Path(out_path).write_text(text)
    for name, r in results.items():
        f = r["risultato"]
        print(
            f"{name}: {'PASSA' if r['passa'] else 'NON PASSA'} | {f['dal']} - {f['al']} | "
            f"finale {f['finale']:.0f} | Sharpe {f['sharpe']:.2f} | calo {f['calo_massimo']:.1%} | "
            f"criteri {r['criteri']}"
        )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all", sys.argv[2] if len(sys.argv) > 2 else None)
