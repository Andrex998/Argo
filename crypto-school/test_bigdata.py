"""Bigdata news for the Cronista: fake answers only, never a real call."""

import pytest

import bigdata

RESULT = {"headline": "Bitcoin scende", "source": {"name": "CNBC.com"}, "timestamp": "2026-12-05T15:23:35",
          "url": "https://app.bigdata.com/documents/X", "chunks": [{"text": "primo"}, {"text": "secondo"}]}


def fake(balances, results):
    """A stand-in for Bigdata that hands out the given balances in turn and records the calls."""
    calls, left = [], list(balances)

    def call(tool, arguments):
        calls.append(tool)
        if tool == "bigdata_help":
            return {"payg": {"balance": left.pop(0)}}
        return {"results": results}

    return call, calls


def test_legge_la_risposta_dentro_un_flusso_di_eventi():
    body = 'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"structuredContent":{"a":1}}}\n'
    assert bigdata.parse(body) == {"a": 1}


def test_un_errore_di_bigdata_non_passa_per_una_risposta_buona():
    body = 'data: {"jsonrpc":"2.0","id":1,"result":{"isError":true,"structuredContent":{}}}\n'
    with pytest.raises(bigdata.BigdataError):
        bigdata.parse(body)


def test_una_notizia_senza_testata_o_senza_ora_resta_fuori():
    no_source, no_time = {**RESULT, "source": None}, {**RESULT, "timestamp": ""}
    items = bigdata.news({"results": [RESULT, no_source, no_time]})
    assert items == [{"titolo": "Bitcoin scende", "fonte": "CNBC.com", "ora": "2026-12-05T15:23:35",
                      "url": "https://app.bigdata.com/documents/X", "testo": "primo\nsecondo"}]


def test_sotto_la_soglia_dei_crediti_non_si_cerca_niente():
    call, calls = fake([bigdata.FLOOR_CREDITS - 1], [RESULT])
    assert bigdata.morning(call) is None
    assert calls == ["bigdata_help"]


def test_la_mattina_porta_le_notizie_e_i_crediti_prima_e_dopo():
    call, calls = fake([773, 757], [RESULT])
    today = bigdata.morning(call, sleep=lambda s: None)
    assert (today["crediti_prima"], today["crediti_dopo"], len(today["notizie"])) == (773, 757, 1)
    assert calls == ["bigdata_help", "bigdata_search", "bigdata_help"]


def test_se_bigdata_scala_i_crediti_in_ritardo_si_aspetta_e_si_rilegge():
    call, calls = fake([727, 727, 727, 715], [RESULT])
    waits = []
    today = bigdata.morning(call, sleep=waits.append)
    assert (today["crediti_prima"], today["crediti_dopo"]) == (727, 715)
    assert len(waits) == 2


def test_se_i_crediti_non_scendono_mai_il_dopo_resta_vuoto_e_non_uguale_al_prima():
    call, calls = fake([727] * (1 + bigdata.AFTER_READS), [RESULT])
    today = bigdata.morning(call, sleep=lambda s: None)
    assert today["crediti_prima"] == 727 and today["crediti_dopo"] is None
    assert calls.count("bigdata_help") == 1 + bigdata.AFTER_READS


def test_una_ricerca_senza_notizie_utilizzabili_e_un_errore():
    call, _ = fake([773], [])
    with pytest.raises(bigdata.BigdataError):
        bigdata.morning(call)
