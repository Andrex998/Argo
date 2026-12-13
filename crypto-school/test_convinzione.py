"""The conviction bet of the judgment wallets: more risk when an agent feels it, by
intuition or from the news, inside limits that keep the school alive.

From trading-desk/:  uv run --frozen pytest ../crypto-school/test_convinzione.py -q
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import judgment  # noqa: E402

NOW = datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
DAY = "2026-12-02"


def state_with() -> dict:
    s = judgment.new_state("2026-11-26")
    s["market"] = {"day": DAY, "panic": False, "fragile": False, "ogni_giorno": True}  # calm, every day
    s["prices"] = {"BTC": 60_000.0, "ETH": 2_000.0, "SOL": 100.0, "XRP": 1.0, "ADA": 0.5}
    return s


def conviction(why: str = "la Fed taglia e il mercato non lo ha ancora prezzato", leverage=2.5) -> dict:
    return {"perche": why, "leva_calcolata": leverage}


def order(symbol: str = "SOL", stop: float = 98.0, risk: float = 5.0, **extra) -> dict:
    return {"action": "open", "symbol": symbol, "side": "long", "stop": stop, "risk_pct": risk, **extra}


def run(s: dict, *orders: dict, name: str = "falco", now: datetime = NOW) -> list[dict]:
    if s["market"].get("ogni_giorno"):
        s["market"]["day"] = now.date().isoformat()
    return judgment.execute(s, {name: list(orders)}, s["prices"], now)


# --- what it allows -------------------------------------------------------------------------------


def test_senza_convinzione_il_rischio_resta_al_massimo_il_5_per_cento():
    s = state_with()

    (event,) = run(s, order(risk=6.0))

    assert event["event"] == "respinto" and "0-5%" in event["reason"]


def test_con_la_convinzione_si_puo_rischiare_fino_al_10_per_cento():
    s = state_with()

    (event,) = run(s, order(risk=10.0, convinzione=conviction()))

    assert event["event"] == "aperta"
    assert event["risk_pct"] == pytest.approx(10.0, rel=0.02)
    assert event["convinzione"] is True


def test_oltre_il_10_per_cento_neanche_la_convinzione_basta():
    s = state_with()

    (event,) = run(s, order(risk=10.5, convinzione=conviction()))

    assert event["event"] == "respinto" and "0-10%" in event["reason"]


def test_con_lo_stop_all_1_per_cento_il_10_per_cento_fa_circa_7_6_volte_il_capitale():
    """The loss at a 1% stop is 1.31% of the price with the costs in and out: 1,000 USDT
    buy about 763 SOL at 100, 7.6 times the wallet, well under the most of 20."""
    s = state_with()

    (event,) = run(s, order(stop=99.0, risk=10.0, convinzione=conviction(leverage=7.6)))

    assert event["event"] == "aperta"
    assert event["leva_vera"] == pytest.approx(7.63, abs=0.02)


def test_si_registra_la_leva_calcolata_dall_agente_accanto_a_quella_vera():
    """5% of risk on a 2% stop: the loss at the stop is 2% of the price plus 0.31% of costs in
    and out, so 500 USDT buy 216 SOL at 100, about 2.2 times the wallet."""
    s = state_with()

    (event,) = run(s, order(stop=98.0, risk=5.0, convinzione=conviction(leverage=2.5)))

    assert event["leva_calcolata"] == 2.5
    assert event["leva_vera"] == pytest.approx(2.16, abs=0.01)
    assert event["perche_convinzione"].startswith("la Fed taglia")


def test_il_motivo_puo_essere_un_intuizione_ma_deve_esserci():
    s = state_with()

    (empty,) = run(s, order(convinzione=conviction(why="  ")))
    (gut,) = run(s, order(convinzione=conviction(why="me la sento: il grafico respira")))

    assert empty["event"] == "respinto" and "perché" in empty["reason"]
    assert gut["event"] == "aperta"


def test_la_leva_calcolata_e_obbligatoria_e_deve_essere_un_numero_sensato():
    s = state_with()

    for bad in (None, "tanta", 0, -1, 50):
        (event,) = run(s, order(convinzione={"perche": "notizia", "leva_calcolata": bad}))
        assert event["event"] == "respinto" and "leva" in event["reason"]


# --- the limits that keep the school alive -------------------------------------------------------


def test_una_sola_convinzione_aperta_alla_volta():
    s = state_with()
    run(s, order(symbol="SOL", convinzione=conviction()))

    (event,) = run(s, order(symbol="ETH", stop=1960.0, convinzione=conviction()))

    assert event["event"] == "respinto" and "già una convinzione aperta" in event["reason"]


def test_al_massimo_due_convinzioni_in_sette_giorni():
    s = state_with()
    wallet = s["wallets"]["falco"]
    for when in ("2026-11-27 06:00:00", "2026-11-30 06:00:00"):
        wallet["closed"].append({"convinzione": True, "opened": when, "pnl": 10.0})

    (event,) = run(s, order(convinzione=conviction()))

    assert event["event"] == "respinto" and "2 convinzioni" in event["reason"]


def test_una_convinzione_di_piu_di_sette_giorni_fa_non_conta_piu():
    s = state_with()
    wallet = s["wallets"]["falco"]
    for when in ("2026-11-20 06:00:00", "2026-11-30 06:00:00"):
        wallet["closed"].append({"convinzione": True, "opened": when, "pnl": 10.0})

    (event,) = run(s, order(convinzione=conviction()))

    assert event["event"] == "aperta"


def test_sotto_l_85_per_cento_del_capitale_il_diritto_si_perde_finche_non_si_recupera():
    s = state_with()
    s["wallets"]["falco"]["cash"] = 8_400.0

    (event,) = run(s, order(convinzione=conviction()))
    (plain,) = run(s, order(risk=1.0))

    assert event["event"] == "respinto" and "85%" in event["reason"]
    assert plain["event"] == "aperta"  # ordinary orders are still allowed


def test_nei_giorni_di_allarme_la_convinzione_non_si_usa():
    s = state_with()
    s["market"] = {"day": DAY, "panic": True, "fragile": False}

    (event,) = run(s, order(convinzione=conviction()))

    assert event["event"] == "respinto" and "allarme" in event["reason"]


def test_senza_il_controllo_di_oggi_del_guardiano_la_convinzione_non_si_usa():
    s = state_with()
    s["market"] = {"day": "2026-11-25", "panic": False, "fragile": False}

    (event,) = run(s, order(convinzione=conviction()))

    assert event["event"] == "respinto" and "non ha ancora controllato" in event["reason"]


def test_se_il_preside_ha_abbassato_il_limite_la_convinzione_non_si_usa():
    s = state_with()
    judgment.set_limit(s, "falco", 1.0)

    (event,) = run(s, order(convinzione=conviction()))

    assert event["event"] == "respinto" and "Preside" in event["reason"]


# --- what is learnt from it ----------------------------------------------------------------------


def test_lo_stato_delle_convinzioni_dice_se_si_possono_usare_e_come_sono_andate():
    s = state_with()
    wallet = s["wallets"]["falco"]
    wallet["closed"] += [
        {"convinzione": True, "opened": "2026-11-28 06:00:00", "pnl": 300.0, "r": 0.6},
        {"convinzione": True, "opened": "2026-11-20 06:00:00", "pnl": -500.0, "r": -1.0},
        {"opened": "2026-11-29 06:00:00", "pnl": 50.0, "r": 0.5},
    ]

    record = judgment.conviction_status(s, wallet, DAY)

    assert record["disponibile"] is True
    assert record["rischio_massimo_pct"] == 10.0 and record["leva_massima"] == 20.0
    assert record["usate_ultimi_7_giorni"] == 1
    assert record["chiuse"] == 2 and record["risultato_usdt"] == -200.0
    assert record["r_totale"] == pytest.approx(-0.4)


def test_quando_non_si_puo_lo_stato_dice_perche():
    s = state_with()
    s["wallets"]["falco"]["cash"] = 8_000.0

    record = judgment.conviction_status(s, s["wallets"]["falco"], DAY)

    assert record["disponibile"] is False and "85%" in record["perche_no"]


def test_una_convinzione_chiusa_porta_con_se_motivo_e_leve():
    s = state_with()
    run(s, order(convinzione=conviction()))
    p = s["wallets"]["falco"]["positions"][0]

    trade = judgment.close_position(s["wallets"]["falco"], p, 104.0, "2026-12-03 06:00:00", "target")

    assert trade["convinzione"] is True and trade["leva_calcolata"] == 2.5
    assert trade["pnl"] > 0 and trade["r"] > 0
