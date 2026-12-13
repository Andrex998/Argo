"""Tests of exam E15's own pieces: the files' reading and the periods' numbers. No network."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import unseen  # noqa: E402


def test_una_candela_rotta_resta_fuori():
    rows = [["1609459200000", "100", "110", "90", "105", "5"],
            ["1609473600000", "100", "99", "90", "105", "5"],  # the high is under the close
            ["1609488000000", "0", "1", "0", "1", "5"]]  # fmt: skip

    got = unseen.candles(rows)

    assert [c.ts for c in got] == [1609459200000]
    assert got[0].close == 105.0


def test_il_funding_e_letto_dalla_terza_colonna_all_ora_tonda():
    rows = [["1609459200007", "8", "0.0001"], ["1609488000000", "8", "-0.0002"]]

    got = unseen.settlements(rows)

    assert got == {1609459200000: 0.0001, 1609488000000: -0.0002}


def test_il_rendimento_di_un_periodo_parte_dal_giorno_prima():
    curve = {"2021-01-31": 10_500.0, "2021-02-01": 10_600.0, "2021-02-02": 9_540.0,
             "2021-02-03": 11_025.0}  # fmt: skip

    got = unseen.period(curve, "2021-02-01", "2021-02-03", 10_000.0)

    assert round(got["rendimento_pct"], 6) == 5.0  # from 10,500 to 11,025
    assert round(got["calo_massimo_pct"], 6) == 10.0  # from 10,600 to 9,540
    assert got["giorni"] == 3


def test_il_primo_periodo_parte_dal_capitale_e_un_periodo_vuoto_non_ha_numeri():
    curve = {"2021-01-01": 10_100.0}

    first = unseen.period(curve, "2021-01-01", "2021-12-31", 10_000.0)

    assert round(first["rendimento_pct"], 6) == 1.0
    assert unseen.period(curve, "2022-01-01", "2022-12-31", 10_000.0) is None
