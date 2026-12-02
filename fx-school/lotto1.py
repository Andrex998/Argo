"""The «Lotto 1» account: every trade of the two students, copied at one standard lot.

The owner asked what the challenge would look like with 1 lot instead of the school's
1% risk. This account answers without changing the students' own accounts: it copies each
of their positions (same market, side, entry, stop and target, same exit) at one lot, on
10.000 fake USD, with the rules of a European retail broker:

- **One lot:** 100.000 units of the base currency, 100 ounces of gold, 100 shares of SLV.
- **Leverage (ESMA retail limits):** 1:30 on currencies, 1:20 on gold, 1:5 on SLV. A copy
  whose margin does not fit in the free margin is not opened, and says so.
- **Stop out at 50%:** when the equity falls under half the margin in use, every copy is
  closed at the current price.
- **No negative balance:** the balance never goes under zero.

The account is synchronised at every engine command (`mark`, `execute`): positions are
checked at the prices the engine read then, so a stop out between two commands shows at the
next one. Trades the students closed before the account existed are copied too, so it starts
from the first day of the challenge. Nothing here changes what the students do.
"""

from __future__ import annotations

from school import CAPITAL, MARKETS, equity, fill, notional, usd

NAME = "lotto1"
STUDENTS = ("macro", "tecnico")
LOT = {"XAU/USD": 100.0, "SLV": 100.0}  # every other market: 100.000 units of the base currency
FX_LOT = 100_000.0
LEVERAGE = {"XAU/USD": 20.0, "SLV": 5.0}  # every other market (the currencies): 30
FX_LEVERAGE = 30.0
STOP_OUT = 0.5  # margin level under which everything is closed


def new_account() -> dict:
    return {"cash": CAPITAL, "positions": [], "closed": [], "equity": [], "events": [], "skipped": []}


def lot(symbol: str) -> float:
    return LOT.get(symbol, FX_LOT)


def margin_of(symbol: str, units: float, price: float) -> float:
    return notional(symbol, units, price) / LEVERAGE.get(symbol, FX_LEVERAGE)


def margin_used(account: dict, prices: dict[str, float]) -> float:
    return sum(margin_of(p["symbol"], p["units"], prices.get(p["symbol"], p["entry"])) for p in account["positions"])


def _pnl(p: dict, exit_price: float) -> float:
    sign = 1 if p["side"] == "long" else -1
    return usd(p["symbol"], p["units"], sign * (exit_price - p["entry"]), exit_price)


def _close(account: dict, p: dict, exit_price: float, when: str, reason: str) -> dict:
    """Close a copy at an exit price already net of the spread."""
    pnl = _pnl(p, exit_price)
    account["cash"] += pnl
    account["positions"].remove(p)
    trade = {**p, "exit": round(exit_price, 6), "closed": when, "exit_reason": reason, "pnl": round(pnl, 2),
             "r": round(pnl / p["risk_usd"], 2) if p["risk_usd"] else None}  # fmt: skip
    account["closed"].append(trade)
    if account["cash"] < 0:  # negative balance protection
        account["events"].append({"when": when, "event": "saldo azzerato", "debt_forgiven": round(-account["cash"], 2)})
        account["cash"] = 0.0
    return trade


def _copy(origin: dict) -> dict:
    units = lot(origin["symbol"])
    sign = 1 if origin["side"] == "long" else -1
    risk = usd(origin["symbol"], units, sign * (origin["entry"] - origin["stop"]), origin["stop"])
    return {"id": f"{NAME}-{origin['id']}", "origin": origin["id"], "symbol": origin["symbol"], "side": origin["side"],
            "units": units, "entry": origin["entry"], "stop": origin["stop"], "target": origin.get("target"),
            "risk_usd": round(risk, 2), "opened": origin["opened"], "reason": origin.get("reason", "")}  # fmt: skip


def sync(state: dict, when: str) -> list[dict]:
    """Bring the «Lotto 1» account in line with the students' accounts; return what happened."""
    account = state.setdefault(NAME, new_account())
    prices = state.get("prices", {})
    events: list[dict] = []
    copied = {p["origin"] for p in account["positions"]} | {t["origin"] for t in account["closed"]}
    copied |= set(account.get("skipped", []))
    origins_closed, origins_open = [], []
    for name in STUDENTS:
        wallet = state["wallets"].get(name, {})
        origins_closed += wallet.get("closed", [])
        origins_open += wallet.get("positions", [])
    # 1. the students' trades closed before a copy existed: copied as closed, oldest first
    for t in sorted((t for t in origins_closed if t["id"] not in copied), key=lambda t: t["closed"]):
        trade = _close(account, _open_raw(account, _copy(t)), t["exit"], t["closed"], f"come l'allievo: {t['exit_reason']}")
        events.append({"event": "copiata chiusa", **trade})
        copied.add(t["id"])
    # 2. copies whose origin was closed since: closed at the same exit
    closed_by_id = {t["id"]: t for t in origins_closed}
    for p in list(account["positions"]):
        t = closed_by_id.get(p["origin"])
        if t:
            trade = _close(account, p, t["exit"], t["closed"], f"come l'allievo: {t['exit_reason']}")
            events.append({"event": "chiusa", **trade})
    # 3. new positions of the students: copied if the free margin allows it
    for origin in sorted((p for p in origins_open if p["id"] not in copied), key=lambda p: p["opened"]):
        copy = _copy(origin)
        value = equity(account, prices)
        need = margin_of(copy["symbol"], copy["units"], prices.get(copy["symbol"], copy["entry"]))
        free = value - margin_used(account, prices)
        if value <= 0 or need > free:
            account["skipped"].append(origin["id"])
            event = {"event": "non aperta", "origin": origin["id"], "symbol": copy["symbol"], "when": when,
                     "reason": f"margine insufficiente: servono {need:.2f} USD, liberi {free:.2f}"}  # fmt: skip
            account["events"].append(event)
            events.append(event)
            continue
        _open_raw(account, copy)
        events.append({"event": "aperta", **copy})
    # 4. stop out: margin level under 50% closes everything at the current price
    used = margin_used(account, prices)
    if used and equity(account, prices) / used < STOP_OUT:
        level = equity(account, prices) / used * 100
        for p in list(account["positions"]):
            price = prices.get(p["symbol"], p["entry"])
            exit_price = fill(p["symbol"], price, buying=p["side"] == "short")
            trade = _close(account, p, exit_price, when, f"stop out: livello margine al {level:.0f}%")
            events.append({"event": "stop out", **trade})
        account["events"].append({"when": when, "event": "stop out", "margin_level_pct": round(level, 1)})
    return events


def _open_raw(account: dict, copy: dict) -> dict:
    account["positions"].append(copy)
    return copy


def snapshot(state: dict, day: str) -> float:
    account = state.setdefault(NAME, new_account())
    value = round(equity(account, state.get("prices", {})), 2)
    account["equity"] = [e for e in account["equity"] if e["date"] != day] + [{"date": day, "value": value}]
    return value


assert set(LOT) <= set(MARKETS) and set(LEVERAGE) <= set(MARKETS)
