"""Condition 3 of the pact for real money: does the perpetuals desk do what the rule says?

The paper perpetuals desk is compared with research/perps.py, the replay its rules come
from. The replay runs on the exchange's public data for the same days, with the desk's own
settings from .env. The two lists of operations are matched by coin, side and the 4-hour
candle of the entry:
- the same on both sides, with their exits side by side;
- only in the desk: why the rule did not enter, from its own state or from what the
  exchange's history shows at that close;
- only in the rule: why the desk did not, from its state and its own journal.
A difference with a reason is reported with it. A difference without one is marked to be
looked at by hand: the pact wants every difference explained.

It runs on the office PC, where the desk's database is and Bybit answers. From trading-desk:
    uv run --frozen python research/desk_contro_regola.py [--dal 2026-11-27]
It reads public market data and the desk's database, read-only: it changes nothing in the
desk and places no orders. The report goes to data/desk-contro-regola.md.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bybit_esame  # noqa: E402  research/bybit_esame.py: the exchange's pages, in windows
import derivs  # noqa: E402  research/derivs.py: rule C, the open interest filter
import perps  # noqa: E402  research/perps.py: the replay the desk's rules come from

from desk import cli  # noqa: E402
from desk import perps as desk_perps  # noqa: E402
from desk.agents import scout  # noqa: E402
from desk.config import Settings  # noqa: E402
from desk.market import make_exchange  # noqa: E402
from desk.models import SIGN, Candle  # noqa: E402
from desk.store import Store  # noqa: E402

H4 = perps.CANDLE_MS
HOUR_MS = 3_600_000
LEADER = "BTC/USDT"  # the replay's name for the contract whose trend picks the side
OI_PAGE = 200  # open interest readings in one answer
OI_BEFORE_MS = 25 * HOUR_MS  # rule C compares with the reading 24 hours before the close
REPORT = Path("data") / "desk-contro-regola.md"
QUOTED = 3  # journal lines quoted for one difference
# The desk's settings the replay must share: entries, stops, exits and limits.
RULES = (
    "rvol_min", "atr_stop_mult", "min_stop_pct", "max_stop_pct", "reward_risk", "rsi_max",
    "breakout_lookback", "risk_per_trade_pct", "max_open_positions", "max_daily_loss_pct",
    "min_notional", "max_cost_r", "cooldown_hours", "max_hold_hours", "slippage_bps",
)  # fmt: skip
SIDE = {1: "long", -1: "short"}
TREND = {
    1: "saliva: si aprivano solo long",
    -1: "scendeva: si aprivano solo short",
    0: "non aveva una direzione: né long né short",
}


@dataclass(frozen=True)
class Operation:
    """One operation of the desk or of the rule. Times in seconds; no exit while open."""

    coin: str
    side: int  # +1 long, -1 short
    entry_ts: float
    entry: float
    exit_ts: float | None = None
    exit: float | None = None
    reason: str = ""
    pnl: float | None = None
    r: float | None = None

    @property
    def candle(self) -> int:
        """The 4-hour candle the entry belongs to (its opening time in ms): the one right
        after the close that decided it."""
        return candle_of(self.entry_ts)


@dataclass(frozen=True)
class Difference:
    operation: Operation
    why: str
    explained: bool  # False: no reason found, to be looked at by hand


# --- time --------------------------------------------------------------------------------


def candle_of(seconds: float) -> int:
    """The opening time, in ms, of the 4-hour candle a moment falls in."""
    ms = int(seconds * 1000)
    return ms - ms % H4


def _last_sunday(year: int, month: int) -> datetime:
    """01:00 UTC of the month's last Sunday: when Europe changes the clocks."""
    last = datetime(year + month // 12, month % 12 + 1, 1, 1, tzinfo=UTC) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() + 1) % 7)


def when(seconds: float, year: bool = False) -> str:
    """A moment in Italian time: UTC+2 from the last Sunday of March to the last Sunday of
    October, UTC+1 otherwise. Worked out here: Windows has no time zone tables."""
    t = datetime.fromtimestamp(seconds, UTC)
    summer = _last_sunday(t.year, 3) <= t < _last_sunday(t.year, 10)
    local = t + timedelta(hours=2 if summer else 1)
    return local.strftime("%d/%m/%Y %H:%M" if year else "%d/%m %H:%M")


# --- the two lists -----------------------------------------------------------------------


def coin_of(symbol: str) -> str:
    return symbol.split("/")[0]


def desk_operations(store: Store) -> list[Operation]:
    """The desk's operations, closed and still open, in the order they were opened."""
    closed = [
        Operation(coin_of(t.symbol), SIGN[t.side], t.entry_ts, t.entry_price, t.exit_ts,
                  t.exit_price, t.reason, t.pnl, t.r_multiple)
        for t in store.perps_trades()
    ]  # fmt: skip
    still_open = [
        Operation(coin_of(p.symbol), SIGN[p.side], p.entry_ts, p.entry_price)
        for p in store.perps_positions()
    ]
    return sorted(closed + still_open, key=lambda o: o.entry_ts)


def rule_operations(result: dict) -> list[Operation]:
    """The replay's operations, closed and still open at the end."""
    closed = [
        Operation(coin_of(t["symbol"]), t["side"], t["entry_ts"], t["entry"], t["exit_ts"],
                  t["exit"], t["reason"], t["pnl"], t["r"])
        for t in result["trade_list"]
    ]  # fmt: skip
    still_open = [
        Operation(coin_of(p["symbol"]), p["side"], p["entry_ts"], p["entry"])
        for p in result["open_list"]
    ]
    return sorted(closed + still_open, key=lambda o: o.entry_ts)


def pair_up(
    desk: list[Operation], rule: list[Operation]
) -> tuple[list[tuple[Operation, Operation]], list[Operation], list[Operation]]:
    """The operations with the same coin, side and entry candle on both sides; then those
    only in the desk, and those only in the rule."""
    theirs = {(o.coin, o.side, o.candle): o for o in rule}
    pairs, desk_only = [], []
    for mine in desk:
        match = theirs.pop((mine.coin, mine.side, mine.candle), None)
        if match is None:
            desk_only.append(mine)
        else:
            pairs.append((mine, match))
    return pairs, desk_only, sorted(theirs.values(), key=lambda o: o.entry_ts)


# --- state at a moment -------------------------------------------------------------------


def holding(ops: list[Operation], coin: str, moment: float) -> Operation | None:
    """The position on `coin` that was open at `moment`, if any."""
    return next(
        (o for o in ops if o.coin == coin and o.entry_ts < moment
         and (o.exit_ts is None or o.exit_ts > moment)),
        None,
    )  # fmt: skip


def open_at(ops: list[Operation], moment: float) -> int:
    return sum(o.entry_ts < moment and (o.exit_ts is None or o.exit_ts > moment) for o in ops)


def pausing(ops: list[Operation], coin: str, moment: float, hours: float) -> Operation | None:
    """The losing exit on `coin` whose pause was still running at `moment`, if any."""
    return next(
        (o for o in ops if o.coin == coin and o.exit_ts is not None and (o.pnl or 0.0) < 0
         and o.exit_ts <= moment < o.exit_ts + hours * 3600),
        None,
    )  # fmt: skip


def _state(ops: list[Operation], who: str, coin: str, moment: float, cfg: Settings) -> str:
    """Why `who` could not enter on `coin` at `moment` by its own limits, or ''."""
    if held := holding(ops, coin, moment):
        return f"{who} era già dentro su {coin} dal {when(held.entry_ts)}"
    if paused := pausing(ops, coin, moment, cfg.cooldown_hours):
        return f"{who} era in pausa su {coin} dopo la perdita del {when(paused.exit_ts)}"
    if (n := open_at(ops, moment)) >= cfg.max_open_positions:
        return f"{who} aveva già {n} posizioni aperte, il massimo"
    return ""


# --- why one side did not enter ----------------------------------------------------------


def why_not_desk(
    op: Operation, desk: list[Operation], journal: list[dict], cfg: Settings
) -> Difference:
    """The rule entered and the desk did not: why, from the desk's state and journal in
    the candle after the close that decided it."""
    start, end = op.candle / 1000, (op.candle + H4) / 1000
    window = [e for e in journal if start <= e["ts"] < end]
    scans = [e for e in window if e["agent"] == "SCOUT" and e["data"].get("kind") == "scan"]
    if not scans:
        why = "il desk non ha guardato i mercati in quella candela: era fermo, o non li leggeva"
        return Difference(op, why, True)
    if why := _state(desk, "il desk", op.coin, scans[0]["ts"], cfg):
        return Difference(op, why, True)
    said = [
        e["message"]
        for e in window
        if coin_of(e["symbol"] or "") == op.coin or e["data"].get("kind") == "blocked"
    ]
    if said:
        quoted = " · ".join(f"«{m}»" for m in said[:QUOTED])
        return Difference(op, f"il desk ha scritto: {quoted}", True)
    unread = {coin_of(u.get("symbol", "")) for e in scans for u in e["data"].get("unread", [])}
    if op.coin in unread:
        return Difference(op, f"il desk non è riuscito a leggere le candele di {op.coin}", True)
    why = "lo Scout del desk non l'ha segnalata: dal vivo i dati erano diversi da quelli di adesso"
    return Difference(op, why, False)


def why_not_rule(
    op: Operation, rule: list[Operation], view: Callable[[Operation], str], cfg: Settings
) -> Difference:
    """The desk entered and the rule did not: why, from the rule's state or else from what
    the exchange's history shows at that close."""
    if why := _state(rule, "la regola", op.coin, op.candle / 1000, cfg):
        return Difference(op, why, True)
    return Difference(op, view(op), False)


def rule_view(
    klines: dict[str, list[Candle]], entry_filter: Callable | None, cfg: Settings
) -> Callable[[Operation], str]:
    """What the exchange's history shows at the close that decided an operation: the first
    of the rule's steps that says no."""
    loose = cfg.model_copy(update={"rvol_min": 0.0})  # to tell how big the volume was

    def view(op: Operation) -> str:
        symbol, decided = f"{op.coin}/USDT", op.candle
        candles = [c for c in klines.get(symbol, []) if c.ts < decided][-200:]
        btc = [c for c in klines.get(LEADER, []) if c.ts < decided][-200:]
        if len(candles) < scout.MIN_CANDLES:
            return f"nei dati di adesso mancano le candele di {op.coin} prima di quella chiusura"
        if (side := desk_perps.regime(btc)) != op.side:
            return f"nei dati di adesso, a quella chiusura, BTC {TREND[side]}"
        flagged = desk_perps.signal(symbol, candles, 0.0, cfg)
        if flagged is None or SIGN[flagged.side] != op.side:
            seen = scout.evaluate(symbol, candles, 0.0, loose, side=SIDE[op.side])
            if seen is None:
                return "nei dati di adesso il prezzo delle ultime 3 candele andava dall'altra parte"
            return (
                f"nei dati di adesso il volume delle ultime 3 candele è {seen.rvol:.1f} volte "
                f"il solito: ne servono {cfg.rvol_min:g}"
            )
        plan = desk_perps.plan(flagged, candles, cfg)
        if not plan.valid:
            return f"nei dati di adesso il piano è scartato: {'; '.join(plan.reasons)}"
        if entry_filter and not entry_filter(symbol, op.side, decided):
            return "nei dati di adesso le posizioni aperte sul mercato non crescevano da 24 ore"
        return (
            "nei dati di adesso il segnale c'è: la regola l'ha lasciato per un suo limite "
            "(commissioni, esposizione o perdita del giorno)"
        )

    return view


def exits(mine: Operation, theirs: Operation) -> tuple[str, bool]:
    """The two exits side by side, and whether they are the same: the same reason, with
    the desk out within the 4-hour candle the rule left in."""
    if mine.exit_ts is None and theirs.exit_ts is None:
        return "aperta in tutti e due", True
    if mine.exit_ts is None:
        text = f"aperta nel desk; la regola è uscita ({theirs.reason}) il {when(theirs.exit_ts)}"
        return text, False
    if theirs.exit_ts is None:
        text = f"il desk è uscito ({mine.reason}) il {when(mine.exit_ts)}; la regola no"
        return text, False
    inside = theirs.exit_ts - H4 / 1000 <= mine.exit_ts <= theirs.exit_ts
    if mine.reason == theirs.reason and inside:
        text = f"stessa uscita ({mine.reason}): {mine.r:+.1f}R nel desk, {theirs.r:+.1f}R regola"
        return text, True
    return (
        f"il desk: {mine.reason} il {when(mine.exit_ts)}, {mine.r:+.1f}R; la regola: "
        f"{theirs.reason} nella candela chiusa il {when(theirs.exit_ts)}, {theirs.r:+.1f}R"
    ), False  # fmt: skip


# --- the replay ----------------------------------------------------------------------------


def setup_for(cfg: Settings, entry_filter: Callable | None) -> perps.Setup:
    """The replay on the desk's own rules: the same sizing, caps, costs and filter."""
    return perps.Setup(
        sides="both",
        leverage=cfg.perps_max_leverage,
        cap_pos=cfg.perps_cap_position_pct / 100,
        cap_total=cfg.perps_cap_total_pct / 100,
        fee=cfg.perps_fee_rate,
        maintenance=cfg.maintenance_margin,
        entry_filter=entry_filter,
        rules={name: getattr(cfg, name) for name in RULES},
        keep_trades=True,
    )


def download(ex, coins: list[str], start: int, end: int) -> tuple[dict, dict, list[str]]:
    """The exchange's 4-hour candles, funding and hourly open interest of the desk's coins,
    from the warm-up before `start` to `end` (ms), in the research's format. Also the
    coins the exchange does not list."""
    klines, funding, metrics, missing = {}, {}, {}, []
    for coin in coins:
        symbol, key = f"{coin}/USDT:USDT", f"{coin}/USDT"
        if symbol not in ex.markets:
            missing.append(coin)
            continue

        def candles(since: int, until: int, symbol: str = symbol) -> list:
            return ex.fetch_ohlcv(symbol, "4h", since, bybit_esame.PAGE, {"until": until})

        def rates(since: int, until: int, symbol: str = symbol) -> list:
            return ex.fetch_funding_rate_history(
                symbol, since, bybit_esame.FUNDING_PAGE, {"until": until}
            )

        def interest(since: int, until: int, symbol: str = symbol) -> list:
            return ex.fetch_open_interest_history(symbol, "1h", since, OI_PAGE, {"until": until})

        warm = start - perps.WARMUP * H4
        rows = bybit_esame.windows(
            candles, warm, end, (bybit_esame.PAGE - 1) * H4, bybit_esame.PAGE + 1
        )
        by_ts = {c.ts: c for c in bybit_esame.to_candles(rows)}
        klines[key] = [by_ts[t] for t in sorted(by_ts)]
        funding[key] = bybit_esame.settlements(
            bybit_esame.windows(
                rates, start, end, bybit_esame.FUNDING_WINDOW_MS, bybit_esame.FUNDING_PAGE
            )
        )
        readings = bybit_esame.windows(
            interest, start - OI_BEFORE_MS, end, (OI_PAGE - 1) * HOUR_MS, OI_PAGE
        )
        metrics[key] = _open_interest(readings)
        print(f"{coin}: {len(klines[key])} candele, {len(metrics[key])} letture", flush=True)
    return {"klines": klines, "funding": funding}, metrics, missing


def _open_interest(rows: list[dict]) -> dict[int, tuple[float]]:
    """Each reading's amount of contracts by its time, oldest first, as research/derivs.py
    keeps them. A reading that is not a positive number is left out."""
    out = {}
    for row in rows:
        try:
            ts, amount = int(row["timestamp"]), float(row["openInterestAmount"])
        except (KeyError, TypeError, ValueError):
            continue
        if amount > 0:
            out[ts] = (amount,)
    return dict(sorted(out.items()))


# --- the report ---------------------------------------------------------------------------


def _side(op: Operation) -> str:
    return f"{op.coin} {SIDE[op.side]}"


def report(
    pairs: list[tuple[Operation, Operation]],
    desk_only: list[Difference],
    rule_only: list[Difference],
    cfg: Settings,
    start: int,
    end: int,
    notes: list[str],
) -> str:
    """The comparison in words, for the owner and for the pact's register."""
    differences = desk_only + rule_only
    unexplained = sum(not d.explained for d in differences)
    exit_lines = [(mine, theirs, *exits(mine, theirs)) for mine, theirs in pairs]
    other_exits = sum(not same for *_, same in exit_lines)
    if not differences and not other_exits:
        verdict = "il desk ha fatto esattamente quello che dice la regola."
    elif not unexplained:
        verdict = "ogni differenza ha un motivo: vanno lette una per una."
    else:
        verdict = (
            f"{unexplained} da guardare a mano: senza un motivo, la condizione 3 non è "
            "soddisfatta finché non si spiegano."
        )
    filtro = "acceso" if cfg.perps_oi_filter else "spento"
    lines = [
        "# Desk contro regola",
        "",
        f"Dal {when(start / 1000, year=True)} al {when(end / 1000, year=True)}, ora italiana. "
        f"Candele a 4 ore di {cfg.perps_exchange}.",
        "",
        f"La regola rifatta è `research/perps.py` con le regole del desk: rischio "
        f"{cfg.risk_per_trade_pct:g}% a operazione, stop al massimo al {cfg.max_stop_pct:g}%, "
        f"leva al massimo {cfg.perps_max_leverage:g}, filtro sulle posizioni aperte {filtro}.",
        *(f"- {note}" for note in notes),
        "",
        f"**Esito:** {len(pairs) + len(desk_only)} operazioni del desk e "
        f"{len(pairs) + len(rule_only)} della regola; {len(pairs)} uguali. Differenze: "
        f"{len(differences)}, di cui {unexplained} da guardare a mano. Uscite diverse: "
        f"{other_exits}. In breve: {verdict}",
        "",
        f"## Uguali ({len(pairs)})",
        "",
    ]
    for mine, theirs, text, _ in exit_lines:
        lines.append(
            f"- {when(mine.entry_ts)} · {_side(mine)} · entrata a {mine.entry:g} nel desk, "
            f"{theirs.entry:g} nella regola · {text}"
        )
    for title, items in (("Solo nel desk", desk_only), ("Solo nella regola", rule_only)):
        lines += ["", f"## {title} ({len(items)})", ""]
        for d in items:
            mark = "" if d.explained else " **(da guardare)**"
            lines.append(
                f"- {when(d.operation.entry_ts)} · {_side(d.operation)} a "
                f"{d.operation.entry:g}: {d.why}{mark}"
            )
    return "\n".join(lines) + "\n"


def _notes(cfg: Settings, missing: list[str], recent: int) -> list[str]:
    notes = []
    if cfg.perps_volume_source != "exchange":
        notes.append(
            "Il desk legge i volumi dallo spot di Binance, la regola qui quelli dell'exchange: "
            "differenze nei segnali sono attese."
        )
    if cfg.perps_analysts:
        notes.append("Sul desk sono accesi gli analisti: possono dire di no a un segnale.")
    if missing:
        notes.append(f"Monete che l'exchange non ha: {', '.join(missing)}.")
    if recent:
        notes.append(f"{recent} operazioni del desk nella candela in corso: al prossimo controllo.")
    return notes


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Condizione 3 del patto: il desk dei perpetui contro la regola rifatta."
    )
    parser.add_argument("--dal", help="primo giorno, AAAA-MM-GG (di solito: il primo del desk)")
    parser.add_argument("--uscita", type=Path, default=REPORT, help="dove scrivere il resoconto")
    args = parser.parse_args(argv)

    cfg = Settings(market="perps", mode="paper")
    if cfg.timeframe != "4h":
        raise SystemExit(f"Il confronto vale per le candele a 4 ore, il desk usa {cfg.timeframe}.")
    if not cfg.db_path.exists():
        raise SystemExit(f"Non trovo {cfg.db_path}: lancia il comando dalla cartella trading-desk.")
    store = Store(cfg.db_path, readonly=True)
    desk, journal = desk_operations(store), store.events_after(0, limit=-1)  # -1: all of it
    store.close()
    if not journal:
        raise SystemExit("Il diario del desk dei perpetui è vuoto: non c'è niente da confrontare.")
    if args.dal:
        day = datetime.fromisoformat(args.dal).replace(tzinfo=UTC)
        start = candle_of(day.timestamp())
    else:
        start = candle_of(journal[0]["ts"])
    end = candle_of(time.time())  # the candle still forming is left for the next time
    if end <= start:
        raise SystemExit("Troppo presto: non c'è ancora una candela chiusa da confrontare.")

    cli._use_system_certificates()
    ex = make_exchange(cfg)
    ex.load_markets()
    data, metrics, missing = download(ex, cfg.leverage_bases, start, end)
    entry_filter = derivs.make_filter("C", metrics) if cfg.perps_oi_filter else None
    result = perps.replay(data, setup_for(cfg, entry_filter), start, end)

    mine = [o for o in desk if start <= o.candle < end]
    recent = sum(o.candle >= end for o in desk)
    pairs, desk_only, rule_only = pair_up(mine, rule_operations(result))
    view = rule_view(data["klines"], entry_filter, cfg)
    text = report(
        pairs,
        [why_not_rule(o, rule_operations(result), view, cfg) for o in desk_only],
        [why_not_desk(o, desk, journal, cfg) for o in rule_only],
        cfg,
        start,
        end,
        _notes(cfg, missing, recent),
    )
    args.uscita.parent.mkdir(parents=True, exist_ok=True)
    args.uscita.write_text(text, encoding="utf-8")
    esito = next(line for line in text.splitlines() if line.startswith("**Esito:**"))
    print(f"\n{esito.replace('**', '')}\nIl resoconto completo è in {args.uscita}")


if __name__ == "__main__":
    main()
