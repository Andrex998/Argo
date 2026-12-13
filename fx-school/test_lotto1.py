"""The «Lotto 1» account copies the students' trades at one lot, with a retail broker's limits."""

from lotto1 import new_account, snapshot, sync
from school import close_position, new_state


def state_with(positions: list[dict], prices: dict[str, float]) -> dict:
    s = new_state("2026-11-24")
    s["prices"] = prices
    s["wallets"]["macro"]["positions"] = positions
    return s


def short_yen(entry: float = 159.03121) -> dict:
    return {"id": "macro-1", "symbol": "USD/JPY", "side": "short", "units": 4304.92, "entry": entry, "stop": 160.9,
            "target": 156.0, "risk_usd": 50, "opened": "2026-11-24 01:03:40", "checked": "2026-11-24 01:03:40",
            "reason": "prova"}  # fmt: skip


def test_copia_la_posizione_a_un_lotto_con_stesso_stop_e_target():
    s = state_with([short_yen()], {"USD/JPY": 159.03121})
    events = sync(s, "2026-11-29 07:24:22")
    copy = s["lotto1"]["positions"][0]
    assert events[0]["event"] == "aperta"
    assert copy["units"] == 100_000 and copy["stop"] == 160.9 and copy["target"] == 156.0
    assert copy["origin"] == "macro-1" and copy["entry"] == 159.03121
    assert round(copy["risk_usd"]) == 1161  # 1 lot to the stop: 11,6% of the account, against the student's 50 USD


def test_chiude_quando_chiude_l_allievo_allo_stesso_prezzo():
    s = state_with([short_yen()], {"USD/JPY": 159.0})
    sync(s, "2026-11-29 07:24:22")
    wallet = s["wallets"]["macro"]
    close_position(wallet, wallet["positions"][0], 156.0, "2026-12-01 10:00:00", "target")
    sync(s, "2026-12-01 10:05:00")
    trade = s["lotto1"]["closed"][0]
    assert not s["lotto1"]["positions"]
    assert trade["exit"] == wallet["closed"][0]["exit"]
    expected = 100_000 * (159.03121 - trade["exit"]) / trade["exit"]
    assert trade["pnl"] == round(expected, 2) and round(s["lotto1"]["cash"], 2) == round(10_000 + expected, 2)


def test_non_apre_se_il_margine_non_basta():
    yen = short_yen()
    gold = {**short_yen(), "id": "macro-2", "symbol": "XAU/USD", "side": "long", "entry": 3654.0, "stop": 3600.0,
            "target": 3800.0, "opened": "2026-11-25 08:00:00"}  # fmt: skip
    euro = {**short_yen(), "id": "macro-3", "symbol": "EUR/USD", "side": "long", "entry": 1.09, "stop": 1.08,
            "target": 1.12, "opened": "2026-11-26 08:00:00"}  # fmt: skip
    s = state_with([yen, gold, euro], {"USD/JPY": 159.03121, "XAU/USD": 3654.0, "EUR/USD": 1.09})
    events = sync(s, "2026-11-29 07:24:22")
    # yen: 3.333 USD of margin, gold: 18.270 at 1:20, more than the 6.667 still free
    assert [e["event"] for e in events] == ["aperta", "non aperta", "aperta"]
    assert "margine insufficiente" in events[1]["reason"]
    assert sync(s, "2026-11-30 07:24:22") == []  # a refused copy is not tried again


def test_stop_out_sotto_il_50_per_cento_chiude_tutto():
    s = state_with([short_yen()], {"USD/JPY": 159.03121})
    sync(s, "2026-11-29 07:24:22")
    s["wallets"]["macro"]["positions"][0]["stop"] = 999  # the student's stop is far: only the broker can close
    s["prices"]["USD/JPY"] = 175.0  # the yen loses 10%: about -9.100 USD on one lot
    events = sync(s, "2026-12-02 07:24:22")
    assert events and events[-1]["event"] == "stop out"
    assert not s["lotto1"]["positions"] and s["lotto1"]["cash"] >= 0


def test_il_saldo_non_va_mai_sotto_zero():
    s = state_with([], {"USD/JPY": 200.0})
    account = s["lotto1"] = new_account()
    account["cash"] = 500.0
    account["positions"].append({**short_yen(), "id": "lotto1-macro-1", "origin": "macro-1", "units": 100_000})
    s["wallets"]["macro"]["closed"].append({**short_yen(), "exit": 200.0, "closed": "2026-12-02 08:00:00",
                                            "exit_reason": "stop", "pnl": -880.0})  # fmt: skip
    sync(s, "2026-12-02 08:05:00")
    assert account["cash"] == 0.0 and account["events"][-1]["event"] == "saldo azzerato"


def test_copia_anche_le_operazioni_chiuse_prima_che_il_conto_esistesse():
    s = state_with([], {"EUR/USD": 1.10})
    s["wallets"]["tecnico"]["closed"].append({"id": "tecnico-1", "symbol": "EUR/USD", "side": "long", "units": 50_000,
        "entry": 1.09, "stop": 1.08, "target": 1.10, "risk_usd": 500, "opened": "2026-11-25 08:00:00",
        "exit": 1.10, "closed": "2026-11-27 12:00:00", "exit_reason": "target", "pnl": 500.0})  # fmt: skip
    events = sync(s, "2026-11-29 07:24:22")
    assert events[0]["event"] == "copiata chiusa" and round(s["lotto1"]["cash"], 2) == 11_000.0
    assert snapshot(s, "2026-11-29") == 11_000.0
