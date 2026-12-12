"""The desk's protections: the drawdown halt that waits for `desk resume`, the open-interest
filter that does not open on a failed read, and entries at the price of now, not of the
candle's close. Fake markets only: no exchange is ever called."""

import argparse
from types import SimpleNamespace

import pytest

from desk import cli, risk
from desk.agents import charts
from desk.broker import PaperBroker
from desk.desk import Desk
from desk.market import CcxtMarket, MarketError, MarketUnavailable
from desk.store import Store
from tests.conftest import Clock, FakeLLM, FakeMarket, breakout, dump
from tests.test_desk import SYMBOL, make_desk
from tests.test_desk import journal as spot_journal
from tests.test_desk import llm as spot_llm
from tests.test_perps import BTC, ETH, SOL, falling, perps_desk
from tests.test_perps import journal as perps_journal
from tests.test_perps_analysts import Recording
from tests.test_perps_analysts import llm as perps_llm
from tests.test_perps_analysts import perps_desk as perps_desk_llm

# --- the drawdown halt ------------------------------------------------------------------------


def test_il_drawdown_oltre_il_limite_ferma_il_desk_e_lo_scrive(cfg):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.store.set("peak_equity", 1000.0 / 0.8)  # 20% sotto il picco, oltre il 15%

    desk.cycle()

    assert desk.store.positions() == []
    assert "drawdown 20.0% oltre il limite 15.0%" in desk.store.get("halted")
    assert "fermo fino a `desk resume`" in spot_journal(desk)


def test_il_desk_resta_fermo_anche_se_il_conto_risale(cfg):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.store.set("peak_equity", 1000.0 / 0.8)
    desk.cycle()

    desk.store.set("peak_equity", 1000.0)  # il conto è tornato al picco
    desk.cycle()

    assert desk.store.positions() == []
    assert desk.store.get("halted")  # serve ancora `desk resume`


def test_un_prezzo_vecchio_non_fa_scattare_il_blocco(cfg):
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.cycle()
    (pos,) = desk.store.positions()
    desk.store.set_json("prices", {SYMBOL: pos.entry_price * 0.01})  # l'ultima valutazione
    desk.store.set("peak_equity", 1000.0 / 0.8)

    def unreadable(symbol):
        raise MarketError("timeout")

    market.price = unreadable
    desk.cycle()

    assert desk.store.get("halted") == ""  # senza prezzi veri il conto non si giudica


def test_il_blocco_non_cancella_un_fermo_messo_a_mano(cfg):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.store.set("halted", "fermato a mano")
    desk.store.set("peak_equity", 1000.0 / 0.8)

    desk.cycle()

    assert desk.store.get("halted") == "fermato a mano"


def test_il_blocco_si_scrive_nel_diario_una_volta_sola(cfg):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.store.set("peak_equity", 1000.0 / 0.8)

    desk.cycle()
    desk.cycle()

    assert spot_journal(desk).count("fermo fino a") == 1


def test_un_calo_dentro_la_candela_non_ferma_il_desk_lo_giudica_la_chiusura(cfg):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    desk.store.set("peak_equity", 1000.0 / 0.8)

    desk.monitor()  # i controlli tra una chiusura e l'altra, come nella ricerca
    assert desk.store.get("halted") == ""

    desk.cycle()  # la chiusura della candela
    assert "drawdown" in desk.store.get("halted")


def test_anche_il_desk_dei_perpetui_resta_fermo_dopo_il_drawdown(pcfg):
    desk, _, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    desk.store.set("peak_equity", 1000.0 / 0.8)  # 20%, oltre il 15% di questi test
    desk.cycle()
    desk.store.set("peak_equity", 1000.0)

    desk.cycle()

    assert desk.store.perps_positions() == []
    assert "drawdown 20.0% oltre il limite 15.0%" in desk.store.get("halted")


def test_ogni_desk_indica_il_suo_comando_per_ripartire(cfg, pcfg):
    spot, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    perpetui, _, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    for desk in (spot, perpetui):
        desk.store.set("peak_equity", 1000.0 / 0.8)
        desk.cycle()

    assert "fermo fino a `desk resume`" in spot_journal(spot)
    assert "fermo fino a `desk resume --market perps`" in perps_journal(perpetui)


def test_desk_resume_non_viene_annullato_da_una_valutazione_in_corso(cfg, monkeypatch):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    store = desk.store
    store.set("peak_equity", 1000.0 / 0.8)
    store.set("halted", "drawdown 20.0% oltre il limite 15.0%")
    read = store.get_float
    resumed = []

    def resume_meanwhile(key, default=0.0):
        value = read(key, default)
        if key == "peak_equity" and not resumed:  # `desk resume` arriva subito dopo
            resumed.append(True)
            store.set("peak_equity", 1000.0)
            store.set("halted", "")
        return value

    monkeypatch.setattr(store, "get_float", resume_meanwhile)
    desk.cycle()

    assert store.get("halted") == ""
    assert read("peak_equity") == pytest.approx(1000.0)


@pytest.mark.parametrize("halted", ["drawdown 20.0% oltre il limite 15.0%", ""])
def test_desk_resume_mentre_il_desk_giudica_il_drawdown_vale(cfg, monkeypatch, halted):
    desk, _, _ = make_desk(cfg, {SYMBOL: breakout()})
    store = desk.store
    store.set("peak_equity", 1000.0 / 0.8)  # 20% sotto il picco
    store.set("halted", halted)  # già fermo, oppure non ancora
    read = store.get_float

    def resume_meanwhile(key, default=0.0):
        value = read(key, default)
        if key == "peak_equity":  # `desk resume` arriva mentre il desk giudica
            monkeypatch.setattr(store, "get_float", read)
            store.set("peak_equity", 1000.0)
            store.set("halted", "")
        return value

    monkeypatch.setattr(store, "get_float", resume_meanwhile)
    desk._halt_on_drawdown()

    assert store.get("halted") == ""
    assert "fermo fino a" not in spot_journal(desk)


def test_un_nuovo_tentativo_dentro_la_stessa_candela_non_giudica_il_drawdown(cfg):
    desk, market, clock = make_desk(cfg, {SYMBOL: breakout()})
    market.candle_ms = 3_600_000
    desk.cycle()  # la chiusura: il conto va bene
    desk.store.set("peak_equity", 1000.0 / 0.8)  # poi un calo dentro la candela

    clock.advance(5 / 60)  # il desk riprova 5 minuti dopo, nella stessa candela
    desk.cycle()
    assert desk.store.get("halted") == ""

    clock.advance(1)  # la chiusura dopo
    desk.cycle()
    assert "drawdown" in desk.store.get("halted")


def resume(cfg, market, monkeypatch, capsys) -> str:
    monkeypatch.setattr(cli, "open_market", lambda cfg, exchange=None: market)
    cli.cmd_resume(cfg, argparse.Namespace())
    return capsys.readouterr().out


def test_desk_resume_toglie_il_blocco_e_misura_il_drawdown_da_adesso(
    cfg, tmp_path, monkeypatch, capsys
):
    cfg.data_dir = tmp_path
    market = FakeMarket({SYMBOL: breakout()})
    desk = Desk(cfg, market, PaperBroker(cfg), Store(cfg.db_path), clock=Clock())
    desk.store.set("peak_equity", 1000.0 / 0.8)
    desk.cycle()

    out = resume(cfg, market, monkeypatch, capsys)

    assert desk.store.get("halted") == ""
    assert desk.store.get_float("peak_equity") == pytest.approx(desk.book().equity)
    assert "Desk spot riattivato" in out
    desk.cycle()
    assert [p.symbol for p in desk.store.positions()] == [SYMBOL]


def test_desk_resume_su_un_desk_non_fermo_non_cambia_niente(cfg, tmp_path, monkeypatch, capsys):
    cfg.data_dir = tmp_path
    market = FakeMarket({SYMBOL: breakout()})
    desk = Desk(cfg, market, PaperBroker(cfg), Store(cfg.db_path), clock=Clock())
    desk.cycle()
    peak = 1000.0 / 0.9  # 10% sotto il picco: il desk lavora ancora
    desk.store.set("peak_equity", peak)

    out = resume(cfg, market, monkeypatch, capsys)

    assert desk.store.get_float("peak_equity") == pytest.approx(peak)
    assert "non era fermo" in out and "--market perps" in out


def resumable_desk(cfg, tmp_path, peak: float, halted: str):
    cfg.data_dir = tmp_path
    market = FakeMarket({SYMBOL: breakout()})
    desk = Desk(cfg, market, PaperBroker(cfg), Store(cfg.db_path), clock=Clock())
    desk.store.set("peak_equity", peak)
    desk.store.set("halted", halted)
    return desk, market


def test_desk_resume_toglie_anche_un_fermo_messo_a_mano(cfg, tmp_path, monkeypatch, capsys):
    desk, market = resumable_desk(cfg, tmp_path, 1000.0, "fermato a mano")

    out = resume(cfg, market, monkeypatch, capsys)

    assert desk.store.get("halted") == ""
    assert "riattivato" in out


def test_desk_resume_azzera_un_drawdown_non_ancora_bloccato(cfg, tmp_path, monkeypatch, capsys):
    desk, market = resumable_desk(cfg, tmp_path, 1000.0 / 0.8, "")

    resume(cfg, market, monkeypatch, capsys)
    desk.cycle()

    assert desk.store.get_float("peak_equity") < 1000.0 / 0.8
    assert desk.store.get("halted") == ""


def test_desk_resume_scrive_il_picco_prima_di_togliere_il_fermo(cfg, tmp_path, monkeypatch, capsys):
    _, market = resumable_desk(cfg, tmp_path, 1000.0 / 0.8, "drawdown 20.0%")
    writes = []

    class Recorded(Store):
        def set(self, key, value):
            writes.append(key)
            super().set(key, value)

    monkeypatch.setattr(cli, "Store", Recorded)
    resume(cfg, market, monkeypatch, capsys)

    assert writes.index("peak_equity") < writes.index("halted")


def test_un_drawdown_durante_la_discussione_ferma_l_acquisto_in_corso(cfg):
    fake = spot_llm()
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout(), "ETH/USDC": breakout()}, fake)
    asked = []

    def ask(system, prompt, schema, **kwargs):
        asked.append(schema.__name__)
        if schema.__name__ == "NewsReport" and asked.count("NewsReport") == 2:
            desk.store.set("peak_equity", 1000.0 / 0.8)  # il conto scende mentre si discute
        return FakeLLM.ask(fake, system, prompt, schema, **kwargs)

    fake.ask = ask
    desk.cycle()

    assert len(desk.store.positions()) == 1  # il primo acquisto, non il secondo
    assert "respinto: drawdown" in spot_journal(desk)


def test_un_drawdown_durante_la_discussione_ferma_lo_short_in_corso(pcfg):
    fake = perps_llm()
    desk, market, _ = perps_desk_llm(pcfg, {SOL: dump(), ETH: dump(), BTC: falling()}, fake)
    asked = []

    def ask(system, prompt, schema, **kwargs):
        asked.append(schema.__name__)
        if schema.__name__ == "NewsReport" and asked.count("NewsReport") == 2:
            desk.store.set("peak_equity", 1000.0 / 0.8)
        return Recording.ask(fake, system, prompt, schema, **kwargs)

    fake.ask = ask
    desk.cycle()

    assert len(desk.store.perps_positions()) == 1
    assert "respinto: drawdown" in perps_journal(desk)


# --- the open-interest filter -----------------------------------------------------------------


@pytest.mark.parametrize(
    "error", [MarketUnavailable("bybit: timeout"), MarketError("bybit: risposta non valida")]
)
def test_se_l_open_interest_non_si_legge_non_entra(pcfg, error):
    desk, market, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    market.growth[SOL] = error

    desk.cycle()

    assert desk.store.perps_positions() == []
    assert "posizioni aperte sul mercato non leggibili" in perps_journal(desk)
    assert "entrata saltata" in perps_journal(desk)


def test_con_uno_storico_troppo_corto_si_entra_come_nella_ricerca(pcfg):
    desk, market, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    market.growth[SOL] = None

    desk.cycle()

    assert [p.symbol for p in desk.store.perps_positions()] == [SOL]
    assert "storico troppo corto" in perps_journal(desk)


# --- entries at the price of now --------------------------------------------------------------


def spot_plan(cfg, market):
    return charts.plan(SYMBOL, market.data[SYMBOL], cfg)


def test_senza_analisti_si_compra_al_prezzo_di_adesso(cfg):
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout()})
    plan = spot_plan(cfg, market)
    now = plan.entry + 0.5 * plan.risk_per_unit  # il prezzo è salito dopo la chiusura
    market.prices[SYMBOL] = now

    desk.cycle()

    (pos,) = desk.store.positions()
    assert pos.entry_price == pytest.approx(now * (1 + cfg.slippage))
    assert pos.initial_stop == pytest.approx(pos.entry_price - plan.risk_per_unit)


def test_senza_analisti_se_il_prezzo_e_scappato_oltre_1r_non_compra(cfg):
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout()})
    plan = spot_plan(cfg, market)
    market.prices[SYMBOL] = plan.entry + 1.5 * plan.risk_per_unit

    desk.cycle()

    assert desk.store.positions() == []
    assert "più di 1R" in spot_journal(desk)


def test_senza_analisti_se_il_prezzo_non_si_legge_non_compra(cfg):
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout()})

    def unreadable(symbol):
        raise MarketError("timeout")

    market.price = unreadable

    desk.cycle()

    assert desk.store.positions() == []
    assert "prezzo non leggibile" in spot_journal(desk)


@pytest.mark.parametrize("price", [float("nan"), float("inf"), 0.0, -5.0])
def test_un_prezzo_assurdo_non_fa_comprare(cfg, price):
    desk, market, _ = make_desk(cfg, {SYMBOL: breakout()})
    market.prices[SYMBOL] = price

    desk.cycle()

    assert desk.store.positions() == []
    assert "prezzo non valido" in spot_journal(desk)


@pytest.mark.parametrize("notional", [float("nan"), float("inf")])
def test_il_risk_gate_rifiuta_una_size_non_calcolabile(cfg, notional):
    decision = risk.sized(notional, [], 1.0, cfg)

    assert not decision.approved


@pytest.mark.parametrize("last", [None, 0, -1.0, float("nan"), "abc"])
def test_l_exchange_che_da_un_prezzo_assurdo_e_un_errore(last):
    exchange = SimpleNamespace(fetch_ticker=lambda symbol: {"last": last})
    market = CcxtMarket.__new__(CcxtMarket)
    market.ex = exchange

    with pytest.raises(MarketError):
        market.price(SYMBOL)


def test_i_perpetui_senza_analisti_aprono_al_prezzo_di_adesso(pcfg):
    desk, market, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    close = market.data[SOL][-1].close
    now = close * 0.995  # il prezzo è sceso ancora dopo la chiusura

    market.prices[SOL] = now
    desk.cycle()

    (pos,) = desk.store.perps_positions()
    assert pos.entry_price == pytest.approx(now * (1 - pcfg.slippage))


def test_i_perpetui_senza_analisti_non_aprono_se_il_prezzo_e_scappato(pcfg):
    desk, market, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    close = market.data[SOL][-1].close
    market.prices[SOL] = close * 0.5  # crollato di molto più di 1R

    desk.cycle()

    assert desk.store.perps_positions() == []
    assert "più di 1R" in perps_journal(desk)


def test_i_perpetui_ridimensionano_la_posizione_al_prezzo_di_adesso(pcfg):
    desk, market, _ = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    close = market.data[SOL][-1].close
    market.prices[SOL] = close * 1.015  # risalito dopo la chiusura, sotto 1R

    desk.cycle()

    (pos,) = desk.store.perps_positions()
    cap = 1000.0 * pcfg.perps_cap_position_pct / 100  # il tetto per posizione, al prezzo nuovo
    assert pos.qty * pos.entry_price == pytest.approx(cap, rel=1e-3)


# --- a gap in the checks that cannot be read -------------------------------------------------


def test_un_buco_non_letto_si_rilegge_al_giro_dopo_e_liquida(pcfg):
    desk, market, clock = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    desk.cycle()
    [pos] = desk.store.perps_positions()
    clock.advance(8)  # il PC ha dormito e intanto il prezzo è passato dalla liquidazione

    def unreadable(symbol, since):
        raise MarketUnavailable("bybit: connessione assente")

    market.highest_since = unreadable
    desk.monitor()
    desk.monitor()  # anche un secondo giro senza lettura non chiude il buco

    assert desk.store.perps_positions()  # al prezzo di adesso la posizione è viva
    said = perps_journal(desk)
    assert said.count("non riesco a leggere i prezzi del periodo senza controlli") == 1

    del market.highest_since  # la lettura torna a funzionare
    market.highs[SOL] = pos.liquidation * 1.01
    clock.advance(1 / 60)
    desk.monitor()

    assert desk.store.perps_positions() == []
    [trade] = desk.store.perps_trades()
    assert trade.reason == "liquidazione"
    assert "mentre il desk non controllava" in perps_journal(desk)


def test_una_leva_simulata_con_il_buco_non_letto_si_liquida_al_giro_dopo(cfg):
    from tests.test_leverage import live_desk

    desk, market, clock, symbol = live_desk(cfg)
    desk.cycle()
    x3, x20 = desk.shadows
    clock.advance(8)

    def unreadable(symbol, since):
        raise MarketUnavailable("kraken: connessione assente")

    market.lowest_since = unreadable
    desk.monitor()
    assert symbol in x20.legs and x20.legs[symbol].funding > 0  # il funding si paga lo stesso
    said = "\n".join(e.message for e in desk.store.events(50))
    assert said.count("non riesco a leggere i prezzi del periodo senza controlli") == 1

    del market.lowest_since
    market.lows[symbol] = x20.legs[symbol].liquidation * 0.99  # toccato durante il buco
    clock.advance(1 / 60)
    desk.monitor()

    assert symbol not in x20.legs and x20.liquidations == 1
    assert symbol in x3.legs


def test_un_buco_non_letto_di_una_vecchia_posizione_non_vale_per_la_nuova(pcfg):
    desk, market, clock = perps_desk(pcfg, {SOL: dump(), BTC: falling()})
    desk.cycle()
    [pos] = desk.store.perps_positions()
    desk.unread_gaps[SOL] = pos.entry_ts - 3600  # rimasto da una posizione già chiusa
    market.highs[SOL] = pos.liquidation * 1.01  # toccato prima che questa si aprisse
    clock.advance(1 / 60)

    desk.monitor()

    assert desk.store.perps_positions()  # i prezzi di prima dell'apertura non contano
    assert SOL not in desk.unread_gaps
