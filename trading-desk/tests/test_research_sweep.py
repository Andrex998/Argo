"""Tests of exam E13, the reversal after the sweep of a level on gold. No network."""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import london  # noqa: E402
import sweep  # noqa: E402
from test_research_london import MONDAY, _day  # noqa: E402

PREV = (2030.0, 1960.0)  # the day before's high and low, far from the night's 1990-2000


def test_scende_sotto_il_minimo_della_notte_e_richiude_sopra_long_alla_chiusura():
    bars = _day(moves={"09:00": (1995, 1996, 1984, 1993)})

    t = sweep.day_trade(bars, *PREV)

    assert (t["side"], t["entry"]) == ("long", 1993.0)
    assert (t["risk"], t["stop"]) == (9.0, 1984.0)  # the candle's low


def test_sale_sopra_il_massimo_di_ieri_e_richiude_sotto_short():
    bars = _day(moves={"14:00": (1995, 2036, 1995, 2024)})

    t = sweep.day_trade(bars, *PREV)

    assert (t["side"], t["entry"], t["stop"]) == ("short", 2024.0, 2036.0)


def test_una_rottura_che_chiude_oltre_il_livello_non_e_una_spazzata():
    bars = _day(moves={"09:00": (1995, 1996, 1984, 1986)})  # closes under the night's low

    assert sweep.day_trade(bars, *PREV) is None


def test_lo_stop_non_e_mai_piu_vicino_di_5_dollari():
    bars = _day(moves={"09:00": (1995, 1996, 1989, 1992)})  # the low is only 3 $ away

    t = sweep.day_trade(bars, *PREV)

    assert (t["risk"], t["stop"]) == (5.0, 1987.0)


def test_fuori_dalla_finestra_o_spazzando_due_lati_non_si_opera():
    late = _day(moves={"16:00": (1995, 1996, 1984, 1993)})  # the window ends at 15:45
    both = _day(moves={"09:00": (1995, 2003, 1987, 1995)})  # under the low and over the high

    assert sweep.day_trade(late, *PREV) is None
    assert sweep.day_trade(both, *PREV) is None


def test_il_giorno_prima_da_i_suoi_livelli_al_giorno_dopo():
    monday = _day(night=(1990.0, 2000.0))  # high 2000, low 1990
    tuesday = _day(night=(1994.0, 1996.0), start=MONDAY + timedelta(days=1),
                   moves={"10:00": (1995, 1995, 1988, 1992)})  # under Monday's low, back above

    got = sweep.trades(monday + tuesday)

    assert [(t["day"], t["side"]) for t in got] == [("2026-11-24", "long")]
    assert got[0]["stop"] == 1987.0  # 5 $ under the entry: the candle's low is only 4 $ away
    assert london.summary(got)["n"] == 1
