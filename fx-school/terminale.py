"""The data of the «Terminale Mini Scuola Forex» dashboard, in the shape of a MetaTrader 5 terminal.

Usage: python terminale.py MOTORE_STATO SCUOLA_STATO DIARIO > terminale.json

The three inputs are the school's own documents, as the daily session saves them: the engine's
state (`motore/stato`), the school's state (`scuola/stato`) and the latest diary (`diario/<day>`,
for the picture of each market). The output is one JSON object with a list of rows for each part
of the terminal: the accounts, the open positions, the history, the equity curves, the market
watch and the school days. Every number is worked out with the engine's own functions (fills at
the spread, dollars per move), so the terminal and the school agree to the cent.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import lotto1
from school import CAPITAL, MARKETS, MAX_LEVERAGE, equity, fill, notional, usd

STUDENTS = ("macro", "tecnico")


def lots(symbol: str, units: float) -> float:
    """The volume in MT5 lots, with the lot sizes of the «Lotto 1» account (100 shares for SLV)."""
    return round(units / lotto1.lot(symbol), 4)


def school_margin(positions: list[dict], prices: dict[str, float]) -> float:
    """The students' margin: the value of their positions at the school's leverage, 1:10."""
    return sum(notional(p["symbol"], p["units"], prices.get(p["symbol"], p["entry"])) for p in positions) / MAX_LEVERAGE


def books(state: dict) -> list[tuple[str, dict, object]]:
    """Each account shown: its label, its wallet and how its margin is worked out."""
    out = [(n.capitalize(), state["wallets"][n], school_margin) for n in STUDENTS]
    if state.get(lotto1.NAME):
        out.append(("Lotto 1", state[lotto1.NAME], lambda ps, prices: lotto1.margin_used({"positions": ps}, prices)))
    return out


def open_profit(p: dict, price: float) -> float:
    exit_price = fill(p["symbol"], price, buying=p["side"] == "short")
    sign = 1 if p["side"] == "long" else -1
    return usd(p["symbol"], p["units"], sign * (exit_price - p["entry"]), exit_price)


def max_drawdown_pct(values: list[float]) -> float:
    peak, worst = CAPITAL, 0.0
    for v in values:
        peak = max(peak, v)
        worst = min(worst, (v / peak - 1) * 100)
    return round(worst, 2)


def accounts(state: dict) -> list[dict]:
    rows = []
    prices = state.get("prices", {})
    for label, w, margin_of in books(state):
        value = equity(w, prices)
        margin = margin_of(w["positions"], prices)
        curve = [e["value"] for e in w.get("equity", [])] + [value]
        rows.append({
            "allievo": label,
            "saldo": round(w["cash"], 2),
            "patrimonio": round(value, 2),
            "flottante": round(value - w["cash"], 2),
            "margine": round(margin, 2),
            "margine_libero": round(value - margin, 2),
            "livello_margine_pct": round(value / margin * 100, 1) if margin else None,
            "rischio_aperto": round(sum(p.get("risk_usd", 0) for p in w["positions"]), 2),
            "posizioni": len(w["positions"]),
            "chiuse": len(w["closed"]),
            "rendimento_pct": round((value / CAPITAL - 1) * 100, 2),
            "max_drawdown_pct": max_drawdown_pct(curve),
        })
    return rows


def positions(state: dict) -> list[dict]:
    rows = []
    prices = state.get("prices", {})
    for label, w, _ in books(state):
        for p in w["positions"]:
            price = prices.get(p["symbol"], p["entry"])
            rows.append({
                "ticket": p["id"],
                "allievo": label,
                "simbolo": p["symbol"],
                "tipo": "sell" if p["side"] == "short" else "buy",
                "volume": lots(p["symbol"], p["units"]),
                "unita": round(p["units"], 2),
                "aperta": p["opened"],
                "prezzo_apertura": p["entry"],
                "sl": p.get("stop"),
                "tp": p.get("target"),
                "prezzo": price,
                "profitto": round(open_profit(p, price), 2),
                "rischio": p.get("risk_usd"),
                "motivo": p.get("reason", ""),
            })
    return rows


def history(state: dict) -> list[dict]:
    rows = []
    for label, w, _ in books(state):
        for t in w["closed"]:
            rows.append({
                "ticket": t["id"],
                "allievo": label,
                "simbolo": t["symbol"],
                "tipo": "sell" if t["side"] == "short" else "buy",
                "volume": lots(t["symbol"], t["units"]),
                "aperta": t["opened"],
                "chiusa": t["closed"],
                "prezzo_apertura": t["entry"],
                "prezzo_chiusura": t["exit"],
                "uscita": t.get("exit_reason", ""),
                "profitto": t["pnl"],
                "r": t.get("r"),
            })
    return sorted(rows, key=lambda r: r["chiusa"], reverse=True)


def curves(state: dict) -> list[dict]:
    """The equity at the end of each school day, as the engine saved it."""
    rows = [{"data": e["date"], "allievo": label, "patrimonio": e["value"]}
            for label, w, _ in books(state) for e in w.get("equity", [])]  # fmt: skip
    return sorted(rows, key=lambda r: (r["data"], r["allievo"]))


def market_watch(state: dict, diary: dict) -> list[dict]:
    picture = diary.get("quadro") or {}
    rows = []
    for symbol, spec in MARKETS.items():
        price = state.get("prices", {}).get(symbol)
        q = picture.get(symbol) or {}
        change = q.get("variazione_pct") if isinstance(q.get("variazione_pct"), dict) else {}
        rows.append({
            "simbolo": symbol,
            "bid": round(fill(symbol, price, buying=False), 6) if price else None,
            "ask": round(fill(symbol, price, buying=True), 6) if price else None,
            "spread": spec["spread"],
            "var_1g_pct": change.get("1g"),
            "var_5g_pct": change.get("5g"),
            "var_20g_pct": change.get("20g"),
            "atr_pct": q.get("atr14_pct"),
            "max_20g": q.get("max_20g"),
            "min_20g": q.get("min_20g"),
            "dist_media50_pct": q.get("distanza_media50_pct"),
            "ultima_candela": q.get("ultima_candela"),
        })
    return rows


def days(school: dict) -> list[dict]:
    rows = []
    for g in school.get("giorni", []):
        votes, capital = g.get("voti") or {}, g.get("capitale") or {}
        row = {"data": g["data"], "giorno": g.get("giorno"), "tipo": g.get("tipo"), "titolo": g.get("titolo", ""),
               "stato": g.get("stato")}  # fmt: skip
        for n in STUDENTS:
            v = votes.get(n) or {}
            row[f"{n}_ragionamento"] = v.get("ragionamento")
            row[f"{n}_disciplina"] = v.get("disciplina")
            row[f"{n}_capitale"] = capital.get(n)
        rows.append(row)
    return sorted(rows, key=lambda r: r["data"], reverse=True)


def build(state: dict, school: dict, diary: dict) -> dict:
    code = Path(__file__).read_text(encoding="utf-8")
    return {
        "aggiornato": state.get("prices_at", ""),
        "giorno_scuola": school.get("data", ""),
        "conti": accounts(state),
        "posizioni": positions(state),
        "storico": history(state),
        "equity": curves(state),
        "quotazioni": market_watch(state, diary),
        "giornate": days(school),
        "meta": [
            {"label": "terminale.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Input", "value": "motore/stato, scuola/stato e l'ultimo diario della Mini Scuola Forex"},
            {"label": "Prezzi", "value": state.get("prices_at", "") + " UTC"},
        ],
    }


def main(argv: list[str]) -> None:
    if len(argv) != 4:
        raise SystemExit(__doc__.split("\n\n")[1])
    state, school, diary = (json.loads(Path(p).read_text(encoding="utf-8")) for p in argv[1:])
    json.dump(build(state, school, diary), sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)
