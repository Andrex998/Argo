"""Tests of the Bigdata.com news fetch of the morning meeting. No network: the server is a fake."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import bigdata  # noqa: E402


def _sse(result: dict) -> str:
    """A reply as the server sends it: one server-sent event with the JSON-RPC answer."""
    return "event: message\ndata: " + json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}) + "\n\n"


def _article(doc_id: str, headline: str = "Bitcoin falls", chunks: tuple[str, ...] = ("Text.",)) -> dict:
    return {
        "id": doc_id,
        "headline": headline,
        "timestamp": "2026-12-06T14:00:09",
        "source": {"name": "Benzinga"},
        "chunks": [{"cnum": i + 1, "text": text} for i, text in enumerate(chunks)],
        "url": f"https://app.bigdata.com/documents/{doc_id}?cnum=1",
    }


class FakeServer:
    """Answers like mcp.bigdata.com and remembers every request it got."""

    def __init__(self, balance: float = 500.0, results: list[list[dict]] | None = None, out_of_credits=False):
        self.balance = balance
        self.out_of_credits = out_of_credits
        self.results = results if results is not None else [[_article("A")]]
        self.searches: list[dict] = []

    def __call__(self, payload: dict) -> str:
        name = payload["params"]["name"]
        if name == "bigdata_help":
            payg = {"balance": self.balance, "outOfCredits": self.out_of_credits}
            return _sse({"isError": False, "content": [], "structuredContent": {"payg": payg}})
        assert name == "bigdata_search"
        self.searches.append(payload["params"]["arguments"]["request"])
        found = self.results[min(len(self.searches), len(self.results)) - 1]
        usage = {"premium_news_tokens": 1000, "web_tokens": 500}
        structured = {"results": found, "metadata": {"usage": usage}}
        return _sse({"isError": False, "content": [], "structuredContent": structured})


def test_la_risposta_del_server_si_legge_anche_quando_arriva_come_evento():
    raw = _sse({"isError": False, "structuredContent": {"payg": {"balance": 797.0}}})

    got = bigdata.parse(raw)

    assert got == {"payg": {"balance": 797.0}}


def test_un_errore_dello_strumento_ferma_tutto_con_il_suo_messaggio():
    raw = _sse({"isError": True, "content": [{"type": "text", "text": "Out of credits"}]})

    with pytest.raises(bigdata.BigdataError, match="Out of credits"):
        bigdata.parse(raw)


def test_un_errore_del_protocollo_ferma_tutto():
    raw = json.dumps({"jsonrpc": "2.0", "id": 1, "error": {"code": -32001, "message": "Unauthorized"}})

    with pytest.raises(bigdata.BigdataError, match="Unauthorized"):
        bigdata.parse(raw)


def test_una_risposta_che_non_e_json_ferma_tutto():
    with pytest.raises(bigdata.BigdataError):
        bigdata.parse("<html>403 Forbidden</html>")


def test_ogni_notizia_ha_titolo_testata_ora_indirizzo_e_testo():
    article = _article("A", "Bitcoin falls to $51,000", chunks=("First piece.", "Second piece."))

    got = bigdata.news({"results": [article]})

    assert got == [
        {
            "titolo": "Bitcoin falls to $51,000",
            "fonte": "Benzinga",
            "ora": "2026-12-06T14:00:09",
            "url": "https://app.bigdata.com/documents/A?cnum=1",
            "testo": "First piece.\n\nSecond piece.",
        }
    ]


def test_sotto_la_riserva_non_si_fa_nessuna_ricerca():
    server = FakeServer(balance=bigdata.RESERVE - 1)

    with pytest.raises(bigdata.BigdataError, match="crediti"):
        bigdata.collect(1, post=server)

    assert server.searches == []


def test_senza_crediti_non_si_fa_nessuna_ricerca():
    server = FakeServer(balance=500.0, out_of_credits=True)

    with pytest.raises(bigdata.BigdataError, match="crediti"):
        bigdata.collect(1, post=server)

    assert server.searches == []


def test_le_ricerche_sono_quante_chieste_una_per_tema_in_modo_smart_con_sei_pezzi():
    server = FakeServer(results=[[_article("A")], [_article("B")], [_article("C")]])

    bigdata.collect(2, post=server)

    assert [s["query"]["text"] for s in server.searches] == list(bigdata.THEMES[:2])
    assert all(s["search_mode"] == "smart" and s["query"]["max_chunks"] == 6 for s in server.searches)


def test_non_si_fanno_mai_piu_ricerche_dei_temi_che_ci_sono():
    server = FakeServer()

    bigdata.collect(99, post=server)

    assert len(server.searches) == len(bigdata.THEMES)


def test_lo_stesso_articolo_trovato_da_due_temi_resta_una_volta_sola():
    server = FakeServer(results=[[_article("A"), _article("B")], [_article("B"), _article("C")]])

    got = bigdata.collect(2, post=server)

    assert [n["url"][-8:-7] for n in got["notizie"]] == ["A", "B", "C"]


def test_il_riassunto_dice_crediti_di_prima_ricerche_fatte_e_gettoni_letti():
    server = FakeServer(balance=500.0)

    got = bigdata.collect(2, post=server)

    assert got["crediti_prima"] == 500.0
    assert got["ricerche"] == 2
    assert got["gettoni"] == 3000
    assert got["avviso"] == ""


def test_quando_i_crediti_stanno_per_finire_il_riassunto_ha_un_avviso():
    server = FakeServer(balance=bigdata.LOW - 1)

    got = bigdata.collect(1, post=server)

    assert "Bigdata.com" in got["avviso"]
    assert str(int(bigdata.LOW - 1)) in got["avviso"]


def test_il_comando_scrive_la_lista_delle_notizie_e_stampa_il_riassunto(tmp_path, capsys):
    out = tmp_path / "bigdata.json"

    code = bigdata.main([str(out), "1"], post=FakeServer())

    assert code == 0
    assert [n["titolo"] for n in json.loads(out.read_text())] == ["Bitcoin falls"]
    summary = json.loads(capsys.readouterr().out)
    assert summary["notizie"] == 1
    assert summary["ricerche"] == 1


def test_se_bigdata_non_risponde_il_comando_non_scrive_il_file_e_dice_perche(tmp_path, capsys):
    out = tmp_path / "bigdata.json"

    def broken(payload: dict) -> str:
        raise bigdata.BigdataError("Bigdata.com non risponde: timeout")

    code = bigdata.main([str(out)], post=broken)

    assert code == 1
    assert not out.exists()
    assert "non risponde" in json.loads(capsys.readouterr().out)["error"]


def test_senza_il_numero_il_comando_fa_le_ricerche_di_ogni_mattina(tmp_path):
    server = FakeServer()

    bigdata.main([str(tmp_path / "bigdata.json")], post=server)

    assert len(server.searches) == bigdata.SEARCHES
