"""Exam E20 (research/bybit_esame.py): the pieces that read Bybit and mix the volumes, on
made-up data. No request to an exchange is made here."""

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import bybit_esame  # noqa: E402  research/bybit_esame.py

from desk.models import Candle  # noqa: E402

HOUR = 3_600_000
STEP = 4 * HOUR


def test_una_moneta_rinominata_si_legge_con_il_nome_vecchio_e_poi_con_il_nuovo():
    assert bybit_esame.symbols("SOL") == ["SOL/USDT:USDT"]
    assert bybit_esame.symbols("MATIC") == ["MATIC/USDT:USDT", "POL/USDT:USDT"]


def test_una_riga_che_non_e_una_candela_possibile_si_scarta():
    rows = [
        [0, 10, 12, 9, 11, 500],
        [STEP, 10, 9, 8, 11, 500],  # the high is under the close
        [2 * STEP, 10, 12, 9, 11, None],
        [3 * STEP, 10, 12, 0, 11, 500],  # a zero price
        ["x", 10, 12, 9, 11, 500],
        [4 * STEP, 10, 12, 9, 11, -1],  # a negative volume
        [5 * STEP, "10", "12", "9", "11", "7"],
    ]

    candles = bybit_esame.to_candles(rows)

    assert [c.ts for c in candles] == [0, 5 * STEP]
    assert candles[1] == Candle(5 * STEP, 10.0, 12.0, 9.0, 11.0, 7.0)


def test_le_finestre_coprono_tutto_il_periodo_senza_buchi_e_senza_doppioni():
    asked = []

    def fetch(since, until):
        asked.append((since, until))
        return [[t] for t in range(since, until + 1, 10)]

    rows = bybit_esame.windows(fetch, 0, 250, 100, full=99)

    assert asked == [(0, 99), (100, 199), (200, 249)]
    assert [r[0] for r in rows] == list(range(0, 250, 10))


def test_una_finestra_che_torna_piena_si_richiede_a_meta_per_non_perdere_righe():
    """An exchange gives at most `full` rows: a full answer may have been cut."""
    width = 8 * HOUR
    every_hour = list(range(0, width, HOUR))

    def fetch(since, until):
        inside = [[t] for t in every_hour if since <= t <= until]
        return inside[:4]  # the exchange never gives more than 4

    rows = bybit_esame.windows(fetch, 0, width, width, full=4)

    assert sorted(r[0] for r in rows) == every_hour


def test_una_finestra_vuota_non_ferma_la_lettura():
    def fetch(since, until):
        return [] if since < 200 else [[since]]  # the coin was listed later

    assert bybit_esame.windows(fetch, 0, 300, 100, full=50) == [[200]]


def test_il_funding_si_tiene_per_ora_e_le_righe_rotte_si_saltano():
    rows = [
        {"timestamp": 8 * HOUR + 12, "fundingRate": 0.0001},
        {"timestamp": 16 * HOUR, "fundingRate": "-0.0002"},
        {"timestamp": None, "fundingRate": 0.1},
        {"fundingRate": 0.1},
    ]

    assert bybit_esame.settlements(rows) == {8 * HOUR: 0.0001, 16 * HOUR: -0.0002}


def test_le_candele_prendono_il_volume_di_binance_solo_dove_c_e():
    prices = [Candle(0, 10, 12, 9, 11, 500), Candle(STEP, 11, 13, 10, 12, 600)]

    mixed = bybit_esame.with_volumes(prices, {STEP: 42.0, 2 * STEP: 43.0})

    assert mixed == [Candle(STEP, 11, 13, 10, 12, 42.0)]


def test_il_file_dei_volumi_si_rilegge_in_millisecondi(tmp_path):
    path = tmp_path / "volumi.json.gz"
    path.write_bytes(gzip.compress(json.dumps({"BTC/USDT": [[4, 1.5], [8, 2.5]]}).encode()))

    assert bybit_esame.read_volumes(path) == {"BTC/USDT": {4 * HOUR: 1.5, 8 * HOUR: 2.5}}


def test_il_file_dei_volumi_salvato_ha_le_36_monete_dal_2020():
    volumes = bybit_esame.read_volumes()

    assert len(volumes) == 36
    btc = volumes["BTC/USDT"]
    assert min(btc) == 1_577_836_800_000  # 2020-01-01 00:00 UTC
    assert all(v >= 0 for v in btc.values())


def test_il_riassunto_dice_esito_finale_e_monete_mancanti():
    span = {"rendimento_pct": 12.34, "calo_massimo_pct": 5.0, "giorni": 10}
    run = {
        "finale": 12345.6,
        "operazioni": 7,
        "periodi": {"mai_visto": span, "gia_usato": None},
        "anni": {"2021": span, "2022": None},
    }
    report = {
        "corse": {"y_tutto_bybit": run},
        "passa": {"y_tutto_bybit": False},
        "criteri": {"y_tutto_bybit": {"mai_visto": True}},
        "mancanti": ["WLD"],
        "monete": 35,
        "btc_dal": "2020-03-25",
    }

    text = bybit_esame.summary(report)

    assert "y_tutto_bybit: NON PASSA | finale 12346 | operazioni 7" in text
    assert "mai visto +12.3% calo 5.0%" in text and "gia usato nessun dato" in text
    assert "monete senza dati su Bybit: WLD" in text
