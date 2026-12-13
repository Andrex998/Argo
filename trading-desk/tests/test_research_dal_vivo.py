"""Exam E19 (research/dal_vivo.py): the pieces that are new, on made-up data. The wallet's
rule itself is the school's and has its own tests. No request to Binance is made here."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import dal_vivo  # noqa: E402  research/dal_vivo.py

from desk.models import Candle  # noqa: E402

HOUR_4 = 4 * 3_600_000


def span(gain: float, drop: float = 5.0) -> dict:
    return {"rendimento_pct": gain, "calo_massimo_pct": drop, "giorni": 100}


def run(
    unseen_gain=10.0,
    unseen_drop=10.0,
    used=10.0,
    years=(1, 1, 1, 1, 1, 1),
    two=(5.0, 5.0),
    whole_drop=10.0,
) -> dict:
    return {
        "periodi": {
            "mai_visto": span(unseen_gain, unseen_drop),
            "gia_usato": span(used),
            "penultimo_anno": span(two[0]),
            "ultimo_anno": span(two[1]),
            "tutto": span(1.0, whole_drop),
        },
        "anni": {str(2021 + k): span(float(g)) for k, g in enumerate(years)},
    }


def test_i_file_spot_dal_2025_sono_in_microsecondi_e_tornano_in_millisecondi():
    old = ["1609459200000", "100", "110", "90", "105", "7"]
    new = ["1735689600000000", "100", "110", "90", "105", "7"]

    candles = dal_vivo.spot_candles([old, new])

    assert [c.ts for c in candles] == [1609459200000, 1735689600000]
    assert candles[1].volume == 7.0


def test_una_candela_rotta_dello_spot_si_scarta():
    broken = ["1609459200000", "100", "95", "90", "105", "7"]  # the high is under the close

    assert dal_vivo.spot_candles([broken]) == []


def test_la_candela_mista_ha_i_prezzi_di_un_mercato_e_il_volume_dell_altro():
    prices = [Candle(0, 10, 12, 9, 11, 500), Candle(HOUR_4, 11, 13, 10, 12, 600)]
    volumes = [Candle(0, 10.1, 12.1, 9.1, 11.1, 42), Candle(HOUR_4, 11.1, 13.1, 10.1, 12.1, 43)]

    mixed = dal_vivo.hybrid(prices, volumes)

    assert [(c.open, c.high, c.low, c.close) for c in mixed] == [(10, 12, 9, 11), (11, 13, 10, 12)]
    assert [c.volume for c in mixed] == [42, 43]


def test_la_candela_mista_esiste_solo_dove_ci_sono_tutte_e_due():
    prices = [Candle(0, 10, 12, 9, 11, 500), Candle(HOUR_4, 11, 13, 10, 12, 600)]
    volumes = [Candle(HOUR_4, 11, 13, 10, 12, 43), Candle(2 * HOUR_4, 12, 14, 11, 13, 44)]

    assert [c.ts for c in dal_vivo.hybrid(prices, volumes)] == [HOUR_4]
    assert dal_vivo.hybrid_book({"X/USDT": prices}, {}) == {"X/USDT": []}


def test_due_operazioni_coincidono_per_moneta_verso_e_giorno_d_entrata():
    day = 86_400_000
    one = dal_vivo.entries(
        [
            {"symbol": "SOL", "side": "long", "entry_ts": 3 * day + HOUR_4},
            {"symbol": "ETH", "side": "short", "entry_ts": 5 * day},
        ]
    )
    other = dal_vivo.entries(
        [
            {"symbol": "SOL", "side": "long", "entry_ts": 3 * day + 2 * HOUR_4},  # same day, later
            {"symbol": "ETH", "side": "long", "entry_ts": 5 * day},  # the other side
            {"symbol": "ETH", "side": "short", "entry_ts": 6 * day},  # the day after
        ]
    )

    assert dal_vivo.common({"entrate": one}, {"entrate": other}) == 1


def test_la_prova_lunga_passa_con_gli_anni_mai_visti_e_usati_positivi_e_5_anni_su_6():
    assert all(dal_vivo.passes_long(run(years=(1, 1, -1, 1, 1, 1))).values())


def test_la_prova_lunga_non_passa_se_gli_anni_mai_visti_perdono_o_calano_oltre_il_30():
    assert not dal_vivo.passes_long(run(unseen_gain=-0.1))["mai_visto"]
    assert not dal_vivo.passes_long(run(unseen_drop=30.1))["mai_visto"]
    assert dal_vivo.passes_long(run(unseen_drop=30.0))["mai_visto"]


def test_la_prova_lunga_non_passa_con_il_periodo_usato_in_perdita_o_due_anni_negativi():
    assert not dal_vivo.passes_long(run(used=-1.0))["gia_usato"]
    assert not dal_vivo.passes_long(run(years=(1, -1, -1, 1, 1, 1)))["anni_positivi"]


def test_un_anno_senza_dati_non_conta_come_positivo():
    r = run()
    r["anni"]["2021"] = None
    r["anni"]["2022"] = None

    assert not dal_vivo.passes_long(r)["anni_positivi"]


def test_la_prova_corta_vuole_tutti_e_due_gli_anni_sopra_zero_e_il_calo_entro_il_30():
    assert all(dal_vivo.passes_short(run()).values())
    assert not dal_vivo.passes_short(run(two=(5.0, -0.1)))["due_anni"]
    assert not dal_vivo.passes_short(run(whole_drop=31.0))["calo"]
