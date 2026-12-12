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


# --- the same order at other sizes -------------------------------------------------------------


def test_le_taglie_piu_piccole_si_seguono_ognuna_per_conto_suo():
    """A 40 dollar drop closes 2 lots; 0.5 and 0.2 lots are still open, with a small loss."""
    trade = TRADE | {"confronti": [0.5, 0.2]}
    candles = [
        _c("2026-11-29 23:00:00", 3660.0, 3661.0, 3655.0, 3656.0),
        _c("2026-11-30 00:00:00", 3656.0, 3657.0, 3620.0, 3625.0),
    ]

    main = prova.mark(trade, candles)
    half, fifth = prova.comparisons(trade, candles)

    assert main["stato"] == "chiusa dal broker"
    assert (half["lotti"], half["stato"]) == (0.5, "aperta")
    assert round(half["profitto"], 2) == round((3625.0 - 3660.0) * 50 - 20.0, 2)
    assert round(half["capitale"], 2) == round(10_000 + half["profitto"], 2)
    assert (fifth["lotti"], fifth["stato"]) == (0.2, "aperta")
    assert round(fifth["profitto"], 2) == round((3625.0 - 3660.0) * 20 - 8.0, 2)
    assert half["dollari_per_dollaro"] == 50.0 and fifth["dollari_per_dollaro"] == 20.0
    # a smaller size has its stop-out much further away
    assert fifth["prezzo_stop_out"] < half["prezzo_stop_out"] < main["piano"]["prezzo_stop_out"]


def test_una_taglia_piu_piccola_puo_essere_chiusa_anche_lei():
    trade = TRADE | {"confronti": [0.5]}
    candles = [
        _c("2026-11-29 23:00:00", 3660.0, 3661.0, 3655.0, 3656.0),
        _c("2026-11-30 00:00:00", 3656.0, 3657.0, 3400.0, 3410.0),
    ]

    (half,) = prova.comparisons(trade, candles)

    assert half["stato"] == "chiusa dal broker"
    assert half["chiusa_utc"] == "2026-11-30 00:00:00"
    assert half["capitale"] < 1_000  # what is left is about half the margin


def test_senza_confronti_nel_file_non_c_e_niente_da_seguire():
    candles = [_c("2026-11-29 23:00:00", 3660.0, 3661.0, 3655.0, 3656.0)]

    assert prova.comparisons(TRADE, candles) == []


def test_prima_dell_apertura_le_taglie_piu_piccole_sono_in_attesa():
    trade = TRADE | {"confronti": [0.5]}
    candles = [_c("2026-11-28 20:00:00", 3660.0, 3661.0, 3655.0, 3656.0)]

    (half,) = prova.comparisons(trade, candles)

    assert half["stato"] == "in attesa" and half["profitto"] is None


# --- the owner's own exits: a target and a protection ------------------------------------------

EXITS = {"obiettivo": 3750.0, "protezione": 3680.0, "dal_utc": "2026-11-30 01:10:00"}


def _open_then(*later: Candle) -> list[Candle]:
    return [_c("2026-11-29 23:00:00", 3660.0, 3661.0, 3655.0, 3656.0), *later]


def test_all_obiettivo_si_chiude_in_guadagno_a_quel_prezzo():
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(_c("2026-11-30 01:10:00", 3700.0, 3755.0, 3695.0, 3752.0))

    state = prova.mark(trade, candles)

    assert state["stato"] == "chiusa all'obiettivo"
    assert state["prezzo"] == 3750.0 and state["chiusa_utc"] == "2026-11-30 01:10:00"
    assert round(state["profitto"], 2) == round((3750.0 - 3660.0) * 200 - 80.0, 2)


def test_sotto_la_protezione_si_chiude_tenendo_il_guadagno_rimasto():
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(_c("2026-11-30 01:10:00", 3690.0, 3692.0, 3678.0, 3685.0))

    state = prova.mark(trade, candles)

    assert state["stato"] == "chiusa in protezione"
    assert state["prezzo"] == 3680.0
    assert round(state["profitto"], 2) == round((3680.0 - 3660.0) * 200 - 80.0, 2)


def test_una_candela_che_apre_sotto_la_protezione_chiude_all_apertura():
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(_c("2026-11-30 01:10:00", 3672.0, 3675.0, 3670.0, 3671.0))

    assert prova.mark(trade, candles)["prezzo"] == 3672.0


def test_se_una_candela_tocca_tutte_e_due_vale_la_protezione():
    """Inside one candle the order is unknown: the worse outcome is the one counted."""
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(_c("2026-11-30 01:10:00", 3700.0, 3760.0, 3675.0, 3740.0))

    assert prova.mark(trade, candles)["stato"] == "chiusa in protezione"


def test_le_uscite_non_valgono_per_le_candele_prima_che_fossero_decise():
    """The price was under the protection before the owner set it: that does not close it."""
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(
        _c("2026-11-30 00:00:00", 3656.0, 3704.0, 3647.0, 3693.0),  # before the rule
        _c("2026-11-30 01:10:00", 3693.0, 3696.0, 3690.0, 3694.0),
    )

    state = prova.mark(trade, candles)

    assert state["stato"] == "aperta" and state["prezzo"] == 3694.0


def test_la_chiusura_forzata_resta_e_viene_prima_delle_uscite():
    trade = TRADE | {"uscite": EXITS | {"protezione": 3600.0}}  # a protection under the stop-out
    candles = _open_then(_c("2026-11-30 01:10:00", 3650.0, 3651.0, 3590.0, 3595.0))

    assert prova.mark(trade, candles)["stato"] == "chiusa dal broker"


def test_dopo_un_uscita_le_candele_seguenti_non_cambiano_niente():
    trade = TRADE | {"uscite": EXITS}
    candles = _open_then(
        _c("2026-11-30 01:10:00", 3700.0, 3755.0, 3695.0, 3752.0),
        _c("2026-11-30 01:15:00", 3752.0, 3790.0, 3600.0, 3610.0),
    )

    state = prova.mark(trade, candles)

    assert state["stato"] == "chiusa all'obiettivo" and state["prezzo"] == 3750.0


def test_le_taglie_di_confronto_non_hanno_uscite_e_restano_aperte():
    trade = TRADE | {"uscite": EXITS, "confronti": [0.5]}
    candles = _open_then(_c("2026-11-30 01:10:00", 3700.0, 3755.0, 3695.0, 3752.0))

    (half,) = prova.comparisons(trade, candles)

    assert prova.mark(trade, candles)["stato"] == "chiusa all'obiettivo"
    assert half["stato"] == "aperta"
    assert round(half["profitto"], 2) == round((3752.0 - 3660.0) * 50 - 20.0, 2)


def test_dal_momento_delle_uscite_si_guardano_le_candele_da_5_minuti():
    hourly = [
        _c("2026-11-29 23:00:00", 3660.0, 3661.0, 3655.0, 3656.0),
        _c("2026-11-30 00:00:00", 3656.0, 3704.0, 3647.0, 3693.0),
        _c("2026-11-30 01:00:00", 3693.0, 3760.0, 3670.0, 3700.0),  # too coarse to judge an exit
    ]
    fine = [
        _c("2026-11-30 00:55:00", 3690.0, 3694.0, 3689.0, 3693.0),
        _c("2026-11-30 01:00:00", 3693.0, 3696.0, 3691.0, 3695.0),
        _c("2026-11-30 01:10:00", 3695.0, 3699.0, 3694.0, 3698.0),
    ]

    merged = prova.series(TRADE | {"uscite": EXITS}, hourly, fine)

    assert [c.start for c in merged] == [
        "2026-11-29 23:00:00", "2026-11-30 00:00:00", "2026-11-30 01:00:00", "2026-11-30 01:10:00",
    ]  # fmt: skip
    assert merged[2].high == 3696.0  # the 5-minute candle, not the hourly one
    assert prova.series(TRADE, hourly, fine) == hourly  # no exits: hourly candles as before


def test_se_le_candele_non_arrivano_piu_all_apertura_la_prova_si_ferma():
    late = [_c("2026-12-20 10:00:00", 3700.0, 3701.0, 3699.0, 3700.0)]
    reaching = [_c("2026-11-29 22:00:00", 3650.0, 3651.0, 3649.0, 3650.0)] + late

    assert prova.reaches(TRADE, reaching) is True
    assert prova.reaches(TRADE, late) is False  # the entry would move to a later candle


def test_anche_le_candele_da_5_minuti_devono_arrivare_all_ora_delle_uscite():
    hourly = [_c("2026-11-29 22:00:00", 3650.0, 3651.0, 3649.0, 3650.0)]
    fine_late = [_c("2026-12-15 00:00:00", 3700.0, 3701.0, 3699.0, 3700.0)]
    fine_ok = [_c("2026-11-30 00:55:00", 3690.0, 3694.0, 3689.0, 3693.0)] + fine_late

    assert prova.reaches(TRADE | {"uscite": EXITS}, hourly, fine_ok) is True
    assert prova.reaches(TRADE | {"uscite": EXITS}, hourly, fine_late) is False
