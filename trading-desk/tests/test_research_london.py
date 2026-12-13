"""Tests of exam E12, the London breakout on gold. No network."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import london  # noqa: E402

MONDAY = datetime(2026, 11, 23, tzinfo=UTC)
QUARTER = timedelta(minutes=15)


def _day(night=(1990.0, 2000.0), moves=None, start=MONDAY, night_bars=28):
    """A day of 15-minute bars: a night between `night` low and high, then flat at the middle
    except the bars in `moves`, {"HH:MM": (open, high, low, close)}."""
    low, high = night
    mid = (low + high) / 2
    moves = moves or {}
    bars = []
    for i in range(80):  # 00:00 to 19:45
        ts = start + i * QUARTER
        if i < 28:
            if i >= night_bars:
                continue
            bars.append(london.Bar(ts, mid, high, low, mid))
            continue
        o, h, lo, c = moves.get(ts.strftime("%H:%M"), (mid, mid, mid, mid))
        bars.append(london.Bar(ts, o, h, lo, c))
    return bars


def test_entra_long_alla_prima_chiusura_sopra_l_intervallo_della_notte():
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002)})

    t = london.day_trade(bars)

    assert (t["side"], t["entry"], t["stop"]) == ("long", 2002.0, 1990.0)
    assert t["risk"] == 12.0


def test_entra_short_sotto_il_minimo_e_lo_stop_e_il_massimo():
    bars = _day(moves={"08:00": (1995, 1995, 1987, 1988)})

    t = london.day_trade(bars)

    assert (t["side"], t["entry"], t["stop"]) == ("short", 1988.0, 2000.0)


def test_senza_una_chiusura_fuori_tra_le_7_e_le_10_non_si_opera():
    late = _day(moves={"10:00": (1995, 2005, 1995, 2004)})  # the window ends at 09:45
    wick = _day(moves={"07:30": (1995, 2005, 1995, 1999)})  # a high outside, the close inside

    assert london.day_trade(late) is None
    assert london.day_trade(wick) is None


def test_una_notte_con_poche_candele_o_uno_stop_troppo_vicino_si_salta():
    few = _day(moves={"07:30": (1995, 2003, 1995, 2002)}, night_bars=19)
    narrow = _day(night=(1998.0, 2000.0), moves={"07:30": (1999, 2002, 1999, 2001)})  # 3 $ away

    assert london.day_trade(few) is None
    assert london.day_trade(narrow) is None


def test_esce_al_target_di_2r_meno_lo_spread():
    # long at 2002, stop 1990, risk 12: the target is 2026
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002), "12:00": (2002, 2027, 2002, 2020)})

    t = london.day_trade(bars)

    assert t["reason"] == "target"
    assert round(t["r"], 6) == round(2 - london.SPREAD / 12, 6)


def test_se_una_candela_tocca_stop_e_target_vale_lo_stop():
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002), "12:00": (2002, 2030, 1989, 2010)})

    t = london.day_trade(bars)

    assert t["reason"] == "stop"
    assert round(t["r"], 6) == round(-1 - london.SPREAD / 12, 6)


def test_senza_stop_ne_target_esce_alla_chiusura_delle_19_45():
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002), "19:45": (1995, 2008, 1995, 2008)})

    t = london.day_trade(bars)

    assert t["reason"] == "ora"
    assert round(t["r"], 6) == round((2008 - 2002 - london.SPREAD) / 12, 6)


def test_il_verso_opposto_ha_lo_stop_alla_stessa_distanza():
    # the real trade is long and hits its stop at 1990; the same entry taken short would
    # have its target at 2002 - 24 = 1978, not reached, and would close at the end of the day
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002), "12:00": (2002, 2002, 1989, 1992),
                       "19:45": (1995, 1995, 1992, 1992)})  # fmt: skip

    t = london.day_trade(bars)

    assert t["reason"] == "stop"
    assert round(t["r_other"], 6) == round((2002 - 1992 - london.SPREAD) / 12, 6)


def test_sabato_e_domenica_non_contano():
    saturday = MONDAY + timedelta(days=5)
    bars = _day(moves={"07:30": (1995, 2003, 1995, 2002)}, start=saturday)

    assert london.trades(bars) == []


def test_il_riassunto_conta_media_vinte_e_fattore_di_profitto():
    got = london.summary([{"r": 2.0}, {"r": -1.0}, {"r": -1.0}, {"r": 1.0}])

    assert got["n"] == 4
    assert got["media_r"] == 0.25
    assert got["vinte"] == 0.5
    assert got["fattore_di_profitto"] == 1.5


def test_il_placebo_di_una_regola_senza_informazione_non_viene_battuto():
    # each day the real side and the other side earn the same: the direction says nothing
    same = [{"r": 0.3, "r_other": 0.3}] * 50

    got = london.placebo(same, draws=200, seed=1)

    assert got["percentile"] <= 50.0
