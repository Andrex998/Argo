"""Tests of exam E14, the trend continuation after a pullback on gold. No network."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import continuation  # noqa: E402
import london  # noqa: E402
from london import Bar  # noqa: E402

MONDAY = datetime(2026, 11, 23, tzinfo=UTC)
QUARTER = timedelta(minutes=15)
FOUR_HOURS = timedelta(hours=4)
TAIL_BLOCKS = 60  # ten days: the weekend's candles are dropped, 480 market candles must remain


def _block(n: int, high: float, low: float, close: float, start=MONDAY) -> list[Bar]:
    """The n-th 4-hour block as 16 candles: the first shows the high, the second the low, the
    others stay at the close."""
    t0 = start + n * FOUR_HOURS
    bars = [Bar(t0, close, high, close, close), Bar(t0 + QUARTER, close, close, low, close)]
    return bars + [Bar(t0 + i * QUARTER, close, close, close, close) for i in range(2, 16)]


def _uptrend() -> list[Bar]:
    """Nine blocks with rising pivots: lows 1900 then 1920, highs 1990 then 2040."""
    shape = [(1950, 1940, 1945), (1945, 1900, 1930), (1960, 1930, 1955), (1990, 1950, 1975),
             (1980, 1940, 1960), (1975, 1920, 1950), (2010, 1950, 2005), (2040, 2000, 2030),
             (2030, 1990, 1995)]  # fmt: skip
    return [bar for n, (h, lo, c) in enumerate(shape) for bar in _block(n, h, lo, c)]


def _pullback(closes: list[float], n: int = 9) -> list[Bar]:
    """A block whose candles have no wicks: each opens and closes at its price."""
    t0 = MONDAY + n * FOUR_HOURS
    return [Bar(t0 + i * QUARTER, c, c, c, c) for i, c in enumerate(closes)]


def _flat(n_from: int, blocks: int, price: float) -> list[Bar]:
    return [bar for n in range(n_from, n_from + blocks) for bar in _block(n, price, price, price)]


def test_le_candele_a_4_ore_prendono_apertura_massimo_minimo_e_chiusura():
    got = continuation.four_hour(_block(0, 1950, 1940, 1945) + _block(1, 1945, 1900, 1930))

    assert len(got) == 2
    assert got[1] == Bar(MONDAY + FOUR_HOURS, 1930, 1945, 1900, 1930)


def test_un_perno_si_conosce_solo_quando_la_candela_dopo_e_chiusa():
    h4 = continuation.four_hour(_uptrend())

    got = continuation.pivots(h4, FOUR_HOURS)

    first = got[0]
    assert first[1:3] == ("low", 1900)
    assert first[0] == MONDAY + 3 * FOUR_HOURS  # block 1's low, known at the close of block 2
    assert [p[2] for p in got if p[1] == "high"] == [1990, 2040]
    assert [p[2] for p in got if p[1] == "low"] == [1900, 1920]


def test_in_salita_entra_long_nella_meta_bassa_quando_i_15_minuti_tornano_a_salire():
    # the zone is from 1920 to 1980; a 15-minute pivot high at 1972, then a close at 1975
    pullback = _pullback([1970, 1965, 1968, 1972, 1968, 1966, 1975] + [1975] * 9)
    bars = _uptrend() + pullback + _flat(10, TAIL_BLOCKS, 1975)

    got = continuation.trades(bars)

    assert len(got) == 1
    t = got[0]
    assert (t["side"], t["entry"], t["stop"], t["risk"]) == ("long", 1975, 1920, 55)
    assert t["reason"] == "tempo"


def test_sopra_la_meta_del_movimento_non_entra():
    pullback = _pullback([1990, 1985, 1988, 1992, 1988, 1986, 1995] + [1995] * 9)  # above 1980
    # the tail stays under the pullback's low, so that low never becomes a new pivot
    bars = _uptrend() + pullback + _flat(10, TAIL_BLOCKS, 1984)

    assert continuation.trades(bars) == []


def test_una_candela_che_apre_oltre_lo_stop_esce_all_apertura():
    later = [Bar(MONDAY, 1900, 1905, 1895, 1900)]  # the stop was 1920: a gap under it

    r, reason, held = continuation.outcome("long", 1975, 55, later)

    assert (reason, held) == ("stop", 1)
    assert round(r, 6) == round((1900 - 1975 - london.SPREAD) / 55, 6)


def test_il_target_di_2r_e_l_uscita_a_tempo():
    up = [Bar(MONDAY, 1975, 2090, 1975, 2080)]  # the target is 1975 + 110
    still = [Bar(MONDAY + i * QUARTER, 1975, 1980, 1970, 1978) for i in range(3)]

    assert continuation.outcome("long", 1975, 55, up)[:2] == (2 - london.SPREAD / 55, "target")
    r, reason, held = continuation.outcome("long", 1975, 55, still)
    assert (reason, held) == ("tempo", 3)
    assert round(r, 6) == round((1978 - 1975 - london.SPREAD) / 55, 6)
