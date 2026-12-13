"""Tests of the Binance reader: the candles and volumes the Falco's rule reads. No network."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import binance  # noqa: E402
import data  # noqa: E402

H4 = 4 * 3_600_000
START = 1_795_000_000_000 - 1_795_000_000_000 % H4
OPENS = [START + i * H4 for i in range(2500)]  # more than two pages


def _row(ts: int, close: float = 105.0, high: float = 110.0) -> list:
    return [ts, "100", str(high), "90", str(close), "7.5", ts + H4 - 1, "0", 0, "0", "0", "0"]


def _exchange(monkeypatch, rows_for=None):
    calls = []

    def get(path, params):
        calls.append(params)
        rows = [_row(t) for t in OPENS if params["startTime"] <= t <= params["endTime"]]
        if rows_for:
            rows = rows_for(params, rows)
        return rows[: params["limit"]]

    monkeypatch.setattr(binance, "_get", get)
    return calls


def test_le_candele_arrivano_tutte_anche_su_piu_pagine(monkeypatch):
    calls = _exchange(monkeypatch)

    got = binance.klines("BTC", "4h", OPENS[0], OPENS[-1] + H4)

    assert [c.ts for c in got] == OPENS
    assert (got[0].open, got[0].high, got[0].low, got[0].close, got[0].volume) == (100, 110, 90, 105, 7.5)
    assert len(calls) == 3


def test_la_candela_ancora_aperta_resta_fuori(monkeypatch):
    _exchange(monkeypatch)

    got = binance.klines("BTC", "4h", OPENS[0], OPENS[10] + 1)  # the 11th candle has just opened

    assert [c.ts for c in got] == OPENS[:10]


def test_le_monete_rinominate_si_chiedono_con_il_nome_nuovo(monkeypatch):
    calls = _exchange(monkeypatch)

    binance.klines("MATIC", "4h", OPENS[0], OPENS[5])

    assert calls[0]["symbol"] == "POLUSDT"
    assert binance.symbol("BTC") == "BTCUSDT" and binance.symbol("FTM") == "SUSDT"


def test_una_candela_con_numeri_impossibili_ferma_tutto(monkeypatch):
    def broken(params, rows):
        return [_row(r[0], high=80.0) if r[0] == OPENS[3] else r for r in rows]  # high under the close

    _exchange(monkeypatch, broken)

    with pytest.raises(data.DataError, match="BTC"):
        binance.klines("BTC", "4h", OPENS[0], OPENS[10])


def test_un_buco_tra_le_candele_ferma_tutto(monkeypatch):
    _exchange(monkeypatch, lambda params, rows: [r for r in rows if r[0] != OPENS[4]])

    with pytest.raises(data.DataError, match="buco"):
        binance.klines("BTC", "4h", OPENS[0], OPENS[10])


def test_il_libro_salta_le_monete_senza_mercato_ma_non_btc(monkeypatch):
    def klines(coin, interval, a, b):
        if coin in ("ORDI", "WLD"):
            raise binance.NoMarket(coin)
        return [data.Candle(OPENS[-1], 1, 1, 1, 1, 1)]

    monkeypatch.setattr(binance, "klines", klines)

    book, missing = binance.book("4h", OPENS[0], OPENS[-1] + H4)

    assert missing == ["ORDI", "WLD"]
    assert len(book) == 34 and "BTC/USDT" in book


def test_il_libro_si_ferma_se_le_candele_sono_vecchie_o_le_monete_poche(monkeypatch):
    old = lambda coin, interval, a, b: [data.Candle(OPENS[0], 1, 1, 1, 1, 1)]  # noqa: E731
    monkeypatch.setattr(binance, "klines", old)
    with pytest.raises(data.DataError, match="ferm"):
        binance.book("4h", OPENS[0], OPENS[-1] + H4)

    def few(coin, interval, a, b):
        if coin not in ("BTC", "ETH"):
            raise binance.NoMarket(coin)
        return [data.Candle(OPENS[-1], 1, 1, 1, 1, 1)]

    monkeypatch.setattr(binance, "klines", few)
    with pytest.raises(data.DataError, match="monete"):
        binance.book("4h", OPENS[0], OPENS[-1] + H4)
