"""The check of condition 3 of the pact (research/desk_contro_regola.py): the desk's
operations against the rule's, on made-up data. No request to an exchange is made here."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import desk_contro_regola as regola  # noqa: E402  research/desk_contro_regola.py

from desk.config import Settings  # noqa: E402
from desk.models import PerpPosition  # noqa: E402
from desk.store import PerpTrade, Store  # noqa: E402
from tests.conftest import series, zigzag  # noqa: E402
from tests.test_perps_replay import BARS, START, T0, Replay, history, live  # noqa: E402

H4 = regola.H4
DAY = 1_764_547_200  # 1/12/2026 00:00 UTC, in seconds
CFG = Settings(_env_file=None, market="perps")


def op(coin="SOL", side=1, entry_ts=DAY + 60, exit_ts=None, reason="", pnl=None, r=None):
    exit_ = None if exit_ts is None else 110.0
    return regola.Operation(coin, side, entry_ts, 100.0, exit_ts, exit_, reason, pnl, r)


def scan(ts, flagged=(), unread=()):
    return {
        "ts": ts,
        "agent": "SCOUT",
        "symbol": "",
        "message": "40 mercati analizzati",
        "data": {
            "kind": "scan",
            "flagged": [{"symbol": f"{c}/USDT:USDT"} for c in flagged],
            "unread": [{"symbol": f"{c}/USDT:USDT", "error": "x"} for c in unread],
        },
    }


def line(ts, coin, message, agent="RISK", kind="risk_rejected"):
    symbol = f"{coin}/USDT:USDT" if coin else ""
    return {"ts": ts, "agent": agent, "symbol": symbol, "message": message, "data": {"kind": kind}}


# --- time ------------------------------------------------------------------------


def test_un_entrata_appartiene_alla_candela_da_4_ore_in_cui_cade():
    assert regola.candle_of(DAY) == DAY * 1000
    assert regola.candle_of(DAY + 4 * 3600 - 1) == DAY * 1000
    assert regola.candle_of(DAY + 4 * 3600) == DAY * 1000 + H4


def test_le_ore_sono_italiane_con_l_ora_legale():
    assert regola.when(DAY) == "01/12 01:00"  # winter: UTC+1
    assert regola.when(1_782_907_200) == "01/07 14:00"  # 1/7/2026 12:00 UTC, summer: UTC+2


# --- matching --------------------------------------------------------------------


def test_si_abbinano_moneta_lato_e_candela_d_entrata():
    desk = [op("SOL", 1, DAY + 75), op("ETH", -1, DAY + 90), op("BTC", 1, DAY + 4 * 3600 + 30)]
    rule = [op("SOL", 1, DAY), op("ETH", 1, DAY), op("BTC", 1, DAY)]

    pairs, desk_only, rule_only = regola.pair_up(desk, rule)

    assert [(m.coin, t.coin) for m, t in pairs] == [("SOL", "SOL")]
    assert [o.coin for o in desk_only] == ["ETH", "BTC"]  # the other side; a candle later
    assert sorted(o.coin for o in rule_only) == ["BTC", "ETH"]


def test_le_operazioni_del_desk_si_leggono_dal_suo_database():
    store = Store(":memory:")
    store.add_perps_trade(PerpTrade(
        "SOL/USDT:USDT", "short", 1.0, 100.0, 95.0, DAY, DAY + 3600, 4.8, 1.2, "trailing-stop",
        3.0, 33.0, 0.1, 0.1,
    ))  # fmt: skip
    store.save_perps_position(PerpPosition(
        "ETH/USDT:USDT", "long", 1.0, 50.0, DAY + 7200, 48.0, 48.0, 56.0, 50.0, 16.0, 3.0, 34.0,
        0.03,
    ))  # fmt: skip

    closed, still_open = regola.desk_operations(store)

    assert (closed.coin, closed.side, closed.reason, closed.r) == ("SOL", -1, "trailing-stop", 1.2)
    assert (still_open.coin, still_open.side, still_open.exit_ts) == ("ETH", 1, None)


# --- why the desk did not enter ------------------------------------------------------


def test_senza_scansione_in_quella_candela_il_desk_era_fermo():
    why = regola.why_not_desk(op(entry_ts=DAY), [], [], CFG)

    assert "non ha guardato i mercati" in why.why and why.explained


def test_il_desk_era_gia_dentro_o_in_pausa_o_al_completo():
    journal = [scan(DAY + 20)]
    inside = regola.why_not_desk(op(entry_ts=DAY), [op(entry_ts=DAY - 3600)], journal, CFG)
    loss = op(entry_ts=DAY - 9 * 3600, exit_ts=DAY - 3600, reason="stop-loss", pnl=-15.0)
    paused = regola.why_not_desk(op(entry_ts=DAY), [loss], journal, CFG)
    five = [op(coin, entry_ts=DAY - 3600) for coin in ("A", "B", "C", "D", "E")]
    full = regola.why_not_desk(op(entry_ts=DAY), five, journal, CFG)

    assert "era già dentro su SOL" in inside.why
    assert "in pausa su SOL" in paused.why
    assert "5 posizioni aperte" in full.why
    assert inside.explained and paused.explained and full.explained


def test_il_motivo_scritto_dal_desk_viene_citato():
    journal = [
        scan(DAY + 20, flagged=["SOL"]),
        line(DAY + 25, "SOL", "scartato: posizioni aperte sul mercato in calo (-0.4%)"),
        line(DAY + 26, "ETH", "respinto: non c'entra"),
    ]

    why = regola.why_not_desk(op(entry_ts=DAY), [], journal, CFG)

    assert why.why == "il desk ha scritto: «scartato: posizioni aperte sul mercato in calo (-0.4%)»"
    assert why.explained


def test_un_blocco_di_tutto_il_desk_vale_per_ogni_moneta():
    halt = line(DAY + 21, "", "nessuna nuova entrata: calo del 25%", kind="blocked")
    journal = [scan(DAY + 20), halt]

    why = regola.why_not_desk(op(entry_ts=DAY), [], journal, CFG)

    assert "nessuna nuova entrata" in why.why and why.explained


def test_una_moneta_non_letta_o_non_vista_dallo_scout():
    unread = regola.why_not_desk(op(entry_ts=DAY), [], [scan(DAY + 20, unread=["SOL"])], CFG)
    unseen = regola.why_not_desk(op(entry_ts=DAY), [], [scan(DAY + 20, flagged=["ETH"])], CFG)

    assert "non è riuscito a leggere" in unread.why and unread.explained
    assert "non l'ha segnalata" in unseen.why and not unseen.explained


# --- why the rule did not enter --------------------------------------------------------


def test_la_regola_era_gia_dentro_o_altrimenti_si_guardano_i_dati():
    inside = regola.why_not_rule(op(entry_ts=DAY + 60), [op(entry_ts=DAY - 4 * 3600)], str, CFG)
    looked = regola.why_not_rule(op(entry_ts=DAY + 60), [], lambda o: "nei dati di adesso: no", CFG)

    assert "la regola era già dentro su SOL" in inside.why and inside.explained
    assert looked.why == "nei dati di adesso: no" and not looked.explained


def test_nei_dati_si_dice_quale_passo_della_regola_dice_di_no():
    hour = 3_600_000
    # 1h candles ending right before a 4-hour close, rising over the last three
    rising = series(zigzag(121, 100.0, 0.005, -0.003), [1000.0] * 121, start_ts=3 * hour)
    falling = series(zigzag(120, 100.0, 0.005, -0.003), [1000.0] * 120, start_ts=4 * hour)
    decided = 124 * hour / 1000

    calm = regola.rule_view({"SOL/USDT": rising, "BTC/USDT": rising}, None, CFG)
    turned = regola.rule_view({"SOL/USDT": falling, "BTC/USDT": rising}, None, CFG)

    assert "1.0 volte il solito: ne servono 2" in calm(op(entry_ts=decided))
    assert "andava dall'altra parte" in turned(op(entry_ts=decided))


# --- exits --------------------------------------------------------------------------------


def test_le_uscite_si_confrontano_sulla_stessa_candela():
    rule = op(entry_ts=DAY, exit_ts=DAY + 8 * 3600, reason="stop-loss", pnl=-15.0, r=-1.0)
    inside = op(entry_ts=DAY + 60, exit_ts=DAY + 5 * 3600, reason="stop-loss", pnl=-15.5, r=-1.1)
    later = op(entry_ts=DAY + 60, exit_ts=DAY + 9 * 3600, reason="stop-loss", pnl=-15.5, r=-1.1)
    other = op(entry_ts=DAY + 60, exit_ts=DAY + 5 * 3600, reason="pareggio", pnl=-0.1, r=0.0)

    assert regola.exits(inside, rule)[1]
    assert not regola.exits(later, rule)[1]
    assert not regola.exits(other, rule)[1]
    assert regola.exits(op(), op())[0] == "aperta in tutti e due"


# --- the whole check, on a desk that follows the rule ------------------------------------


def test_il_desk_che_segue_la_regola_non_ha_differenze():
    data, growth = history(4)
    desk = live(Replay(data, growth))

    def entry_filter(symbol, side, ts):
        return (g := growth[symbol, ts]) is None or g > 0

    result = regola.perps.replay(
        data, regola.setup_for(desk.cfg, entry_filter), START, T0 + BARS * H4
    )
    pairs, desk_only, rule_only = regola.pair_up(
        regola.desk_operations(desk.store), regola.rule_operations(result)
    )

    assert len(pairs) > 20
    assert desk_only == [] and rule_only == []
    assert all(regola.exits(mine, theirs)[1] for mine, theirs in pairs)


def test_il_resoconto_dice_l_esito_e_ogni_differenza():
    pairs = [(op(entry_ts=DAY + 60), op(entry_ts=DAY))]
    desk_only = [regola.Difference(op("ETH", entry_ts=DAY + 60), "nei dati di adesso: no", False)]
    rule_only = [regola.Difference(op("BTC", entry_ts=DAY), "il desk era fermo", True)]

    text = regola.report(pairs, desk_only, rule_only, CFG, DAY * 1000, DAY * 1000 + 6 * H4, [])

    assert "1 da guardare a mano" in text
    assert "ETH" in text and "nei dati di adesso: no" in text
    assert "BTC" in text and "il desk era fermo" in text


# --- the download, with a stand-in for the exchange -------------------------------------


class Exchange:
    """Answers like ccxt's Bybit, from made-up rows, page by page."""

    markets = {"SOL/USDT:USDT": {}, "BTC/USDT:USDT": {}}

    def __init__(self, first: int, last: int):
        hour = 3_600_000
        self.candles = [[t, 100, 101, 99, 100.5, 7] for t in range(first, last, H4)]
        settled = range(first, last, 8 * hour)
        self.rates = [{"timestamp": t + 3, "fundingRate": 0.0001} for t in settled]
        self.readings = [
            {"timestamp": t, "openInterestAmount": 1000 + (t - first) / hour}
            for t in range(first, last, hour)
        ]

    @staticmethod
    def _page(rows, since, limit, until, ts=lambda r: r["timestamp"]):
        return [r for r in rows if since <= ts(r) <= until][:limit]

    def fetch_ohlcv(self, symbol, timeframe, since, limit, params):
        return self._page(self.candles, since, limit, params["until"], ts=lambda r: r[0])

    def fetch_funding_rate_history(self, symbol, since, limit, params):
        return self._page(self.rates, since, limit, params["until"])

    def fetch_open_interest_history(self, symbol, timeframe, since, limit, params):
        return self._page(self.readings, since, limit, params["until"])


def test_il_download_legge_tutto_a_pagine_e_dice_le_monete_che_mancano():
    start, end = DAY * 1000, DAY * 1000 + 30 * H4
    ex = Exchange(start - 400 * H4, end + H4)
    broken = {"timestamp": start + 1_800_000, "openInterestAmount": None}
    ex.readings = sorted([*ex.readings, broken], key=lambda r: r["timestamp"])

    data, metrics, missing = regola.download(ex, ["SOL", "BTC", "ETH"], start, end)

    sol = data["klines"]["SOL/USDT"]
    assert missing == ["ETH"]
    assert sol[0].ts == start - regola.perps.WARMUP * H4 and sol[-1].ts == end - H4
    assert len(sol) == regola.perps.WARMUP + 30  # 1000 per page: read in one window here
    assert all(ts % 3_600_000 == 0 for ts in data["funding"]["SOL/USDT"])
    readings = metrics["SOL/USDT"]
    assert min(readings) == start - regola.OI_BEFORE_MS
    assert max(readings) == end - 3_600_000  # the candle still forming is not read
    assert broken["timestamp"] not in readings  # a reading without a number is left out
    entry_filter = regola.derivs.make_filter("C", metrics)
    assert entry_filter("SOL/USDT", 1, start + 5 * H4)  # the open interest kept growing
