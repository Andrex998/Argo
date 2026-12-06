"""The school's agenda (agenda.py): the dated events the agents prepare for. No network."""

import json
from pathlib import Path

import pytest

import agenda
import judgment

EVENTS = [
    {"id": "fed-1", "giorno": "2026-12-09", "evento": "Fed", "peso": "alto", "fonte": "https://a.example/x"},
    {"id": "bce-1", "giorno": "2026-12-17", "evento": "BCE", "peso": "alto", "fonte": "https://b.example/y"},
    {"id": "pil-1", "giorno": "2026-12-23", "evento": "PIL", "peso": "medio", "fonte": "https://c.example/z"},
]  # fmt: skip


def test_l_agenda_dice_gli_eventi_dei_prossimi_sette_giorni_e_tra_quanti_giorni():
    out = agenda.window(EVENTS, "2026-12-03")

    assert [(e["id"], e["tra_giorni"]) for e in out["prossimi"]] == [("fed-1", 6)]
    assert out["appena_passati"] == []


def test_l_evento_di_oggi_e_tra_zero_giorni_e_quello_di_ieri_e_appena_passato():
    today = agenda.window(EVENTS, "2026-12-09")
    after = agenda.window(EVENTS, "2026-12-10")

    assert [(e["id"], e["tra_giorni"]) for e in today["prossimi"]] == [("fed-1", 0)]
    assert [(e["id"], e["giorni_fa"]) for e in after["appena_passati"]] == [("fed-1", 1)]
    assert [e["id"] for e in after["prossimi"]] == ["bce-1"]


def test_un_evento_piu_vecchio_di_due_giorni_esce_dall_agenda():
    out = agenda.window(EVENTS, "2026-12-12")

    assert out["appena_passati"] == []


def test_l_agenda_avvisa_quando_sta_per_finire():
    assert not agenda.window(EVENTS, "2026-11-20")["da_aggiornare"]
    assert agenda.window(EVENTS, "2026-11-24")["da_aggiornare"]  # under 30 days are covered
    assert agenda.window(EVENTS, "2026-12-30")["copre_fino_al"] == "2026-12-23"


def test_gli_eventi_escono_in_ordine_di_giorno():
    out = agenda.window(list(reversed(EVENTS)), "2026-12-17", ahead=10)

    assert [e["id"] for e in out["prossimi"]] == ["bce-1", "pil-1"]


@pytest.mark.parametrize(
    "broken",
    [
        {"id": "x", "giorno": "09/12/2026", "evento": "Fed", "peso": "alto", "fonte": "https://a.example"},
        {"id": "x", "giorno": "2026-12-09", "evento": "Fed", "peso": "enorme", "fonte": "https://a.example"},
        {"id": "x", "giorno": "2026-12-09", "evento": "Fed", "peso": "alto", "fonte": "http://a.example"},
        {"id": "x", "giorno": "2026-12-09", "evento": "", "peso": "alto", "fonte": "https://a.example"},
        {"giorno": "2026-12-09", "evento": "Fed", "peso": "alto", "fonte": "https://a.example"},
        "non un evento",
    ],
)  # fmt: skip
def test_un_evento_scritto_male_ferma_l_agenda_con_un_errore_chiaro(broken):
    with pytest.raises(agenda.AgendaError):
        agenda.check([*EVENTS, broken])


def test_due_eventi_con_lo_stesso_nome_sono_un_errore():
    with pytest.raises(agenda.AgendaError):
        agenda.check([EVENTS[0], dict(EVENTS[0])])


def test_il_file_vero_si_legge_e_ha_la_fed_del_9_dicembre(tmp_path):
    events = agenda.load(str(Path(__file__).parent / "agenda.json"))

    fed = next(e for e in events if e["id"] == "fed-2026-12-09")
    assert fed["peso"] == "alto" and fed["fonte"].startswith("https://www.federalreserve.gov/")
    assert all(e["giorno"] >= "2026-12-01" for e in events)


def test_un_file_che_non_e_json_e_un_errore_dell_agenda(tmp_path):
    path = tmp_path / "agenda.json"
    path.write_text("{non json")

    with pytest.raises(agenda.AgendaError):
        agenda.load(str(path))
    with pytest.raises(agenda.AgendaError):
        agenda.load(str(tmp_path / "manca.json"))


def test_il_comando_stampa_la_finestra_di_un_giorno(tmp_path, capsys):
    path = tmp_path / "agenda.json"
    path.write_text(json.dumps({"eventi": EVENTS}))

    agenda.main(["agenda.py", str(path), "2026-12-08"])

    out = json.loads(capsys.readouterr().out)
    assert out["oggi"] == "2026-12-08" and out["prossimi"][0]["id"] == "fed-1"


def test_la_calibrazione_tiene_a_parte_le_previsioni_legate_a_un_evento():
    preds = [
        {"stato": "verificata", "probabilita": 0.7, "esito": 1, "brier": 0.09, "evento": "fed-1"},
        {"stato": "verificata", "probabilita": 0.6, "esito": 0, "brier": 0.36, "evento": "bce-1"},
        {"stato": "verificata", "probabilita": 0.8, "esito": 1, "brier": 0.04},
        {"stato": "aperta", "probabilita": 0.9, "evento": "pil-1"},
    ]

    cal = judgment.calibration(preds)

    assert cal["n"] == 3
    assert cal["eventi"] == {"n": 2, "brier": pytest.approx(0.225), "successi": 0.5}
    assert cal["senza_evento"] == {"n": 1, "brier": pytest.approx(0.04), "successi": 1.0}


def test_senza_previsioni_sugli_eventi_il_conto_a_parte_e_vuoto():
    cal = judgment.calibration([{"stato": "verificata", "probabilita": 0.8, "esito": 1, "brier": 0.04}])

    assert cal["eventi"] == {"n": 0, "brier": None, "successi": None}
    assert judgment.calibration([])["eventi"] == {"n": 0, "brier": None, "successi": None}
