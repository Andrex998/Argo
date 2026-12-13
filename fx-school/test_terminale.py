"""The terminal's numbers agree with the forex engine."""

from school import new_state
from terminale import build, lots, max_drawdown_pct


def state_with_short_yen() -> dict:
    s = new_state("2026-11-24")
    s["prices"], s["prices_at"] = {"USD/JPY": 159.55876, "EUR/USD": 1.09491}, "2026-11-29 07:24:22"
    s["wallets"]["macro"]["positions"].append({
        "id": "macro-1", "symbol": "USD/JPY", "side": "short", "units": 4304.924577, "entry": 159.03121,
        "stop": 160.9, "target": 156, "risk_usd": 50, "opened": "2026-11-24 01:03:40", "reason": "prova"})  # fmt: skip
    s["wallets"]["macro"]["equity"] = [{"date": "2026-11-24", "value": 9999.68}, {"date": "2026-11-28", "value": 9985.07}]
    return s


def test_conto_del_macro_come_il_motore():
    out = build(state_with_short_yen(), {"giorni": []}, {"quadro": {}})
    macro = next(r for r in out["conti"] if r["allievo"] == "Macro")
    assert macro["saldo"] == 10000
    assert macro["patrimonio"] == 9985.61  # the engine's own equity on 29/11
    assert macro["flottante"] == -14.39
    assert macro["margine"] == 430.49  # 4.304,92 USD of position at the school's 1:10
    assert macro["rischio_aperto"] == 50


def test_posizione_in_lotti_mt5():
    out = build(state_with_short_yen(), {"giorni": []}, {"quadro": {}})
    p = out["posizioni"][0]
    assert p["tipo"] == "sell" and p["volume"] == 0.043 and p["profitto"] == -14.39


def test_lotti_e_drawdown():
    assert lots("EUR/USD", 100_000) == 1 and lots("XAU/USD", 50) == 0.5 and lots("SLV", 10) == 0.1
    assert max_drawdown_pct([10_000, 10_500, 10_290]) == -2.0


def test_quotazioni_con_bid_e_ask_allo_spread():
    out = build(state_with_short_yen(), {"giorni": []}, {"quadro": {"EUR/USD": {"variazione_pct": {"1g": -0.1, "5g": 0.2}}}})
    eur = next(r for r in out["quotazioni"] if r["simbolo"] == "EUR/USD")
    assert eur["bid"] == 1.09486 and eur["ask"] == 1.09496 and eur["var_1g_pct"] == -0.1 and eur["var_5g_pct"] == 0.2


def test_il_conto_lotto_1_compare_come_terzo_conto():
    from lotto1 import sync

    s = state_with_short_yen()
    sync(s, "2026-11-29 07:24:22")
    out = build(s, {"giorni": []}, {"quadro": {}})
    acc = next(r for r in out["conti"] if r["allievo"] == "Lotto 1")
    pos = next(r for r in out["posizioni"] if r["allievo"] == "Lotto 1")
    assert pos["volume"] == 1 and pos["ticket"] == "lotto1-macro-1"
    assert round(pos["profitto"]) == round(-14.39 * 100_000 / 4304.924577)  # the same move, 23 times bigger
    assert acc["margine"] == round(100_000 / 30, 2)  # one lot of USD/JPY at 1:30
