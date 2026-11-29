"""Tests of the owner's personal paper trade on gold. No network."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import prova  # noqa: E402
from school import Candle  # noqa: E402

TRADE = {"mercato": "XAU/USD", "lato": "long", "lotti": 2.0, "conto": 10_000.0, "leva": 100,
         "ordine_utc": "2026-11-29 05:40:00", "apre_dal_utc": "2026-11-29 23:00:00"}  # fmt: skip


def _c(start: str, o: float, h: float, lo: float, c: float) -> Candle:
    return Candle(start, o, h, lo, c)


def test_i_numeri_del_piano_per_2_lotti_su_10_mila():
    p = prova.plan(TRADE, 3654.5)

    assert p["once"] == 200.0  # 2 lots of 100 ounces
    assert p["dollari_per_dollaro"] == 200.0
    assert round(p["valore"], 2) == 730_900.0
    assert round(p["margine"], 2) == 7_309.0  # 1% with leverage 100
    assert round(p["costo_spread"], 2) == 80.0
    # the broker closes everything when equity falls to half the margin
    assert round(p["prezzo_stop_out"], 3) == round(3654.5 - (10_000 - 80 - 7_309 / 2) / 200, 3)
    assert p["leva_sul_conto"] > 70


def test_con_la_leva_europea_l_ordine_non_si_puo_aprire():
    p = prova.plan({**TRADE, "leva": 20}, 3654.5)

    assert p["apribile"] is False  # the margin, 36,545, is more than the account


def test_prima_della_riapertura_l_ordine_resta_in_attesa():
    weekend = [_c("2026-11-29 06:00:00", 3654.5, 3654.7, 3654.4, 3654.6)]

    got = prova.mark(TRADE, weekend)

    assert got["stato"] == "in attesa"
    assert got["entrata"] is None


def test_si_apre_all_apertura_della_prima_candela_dopo_la_riapertura():
    candles = [_c("2026-11-29 22:00:00", 3654.5, 3654.7, 3654.4, 3654.6),
               _c("2026-11-29 23:00:00", 3660.0, 3668.0, 3657.0, 3665.0),
               _c("2026-11-30 00:00:00", 3665.0, 3672.0, 3661.0, 3670.0)]  # fmt: skip

    got = prova.mark(TRADE, candles)

    assert got["stato"] == "aperta"
    assert got["entrata"] == 3660.0
    assert round(got["profitto"], 2) == round((3670.0 - 3660.0) * 200 - 80, 2)  # 1,920
    assert round(got["capitale"], 2) == 11_920.0
    assert (got["massimo"], got["minimo"]) == (3672.0, 3657.0)


def test_una_discesa_fino_allo_stop_out_chiude_tutto_a_quel_prezzo():
    stop_out = prova.plan(TRADE, 3660.0)["prezzo_stop_out"]
    candles = [_c("2026-11-29 23:00:00", 3660.0, 3668.0, 3657.0, 3665.0),
               _c("2026-11-30 00:00:00", 3665.0, 3666.0, stop_out - 5, 3650.0),
               _c("2026-11-30 01:00:00", 3650.0, 3700.0, 3649.0, 3695.0)]  # fmt: skip

    got = prova.mark(TRADE, candles)

    assert got["stato"] == "chiusa dal broker"
    assert got["chiusa_utc"] == "2026-11-30 00:00:00"
    assert round(got["profitto"], 2) == round((stop_out - 3660.0) * 200 - 80, 2)
    assert got["profitto"] < -6000  # the later rally to 3,700 comes too late


def test_una_candela_che_apre_sotto_lo_stop_out_chiude_all_apertura():
    stop_out = prova.plan(TRADE, 3660.0)["prezzo_stop_out"]
    candles = [_c("2026-11-29 23:00:00", 3660.0, 3668.0, 3657.0, 3665.0),
               _c("2026-11-30 00:00:00", stop_out - 20, stop_out - 10, stop_out - 30,
                  stop_out - 15)]  # fmt: skip

    got = prova.mark(TRADE, candles)

    assert got["stato"] == "chiusa dal broker"
    assert round(got["profitto"], 2) == round((stop_out - 20 - 3660.0) * 200 - 80, 2)
