"""The perpetuals desk reading its volumes from Binance's spot market (exam E19): an option,
off unless the owner turns it on. No request to an exchange is made here."""

import io
import json
import urllib.error
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from desk import market as market_module
from desk.agents import scout
from desk.config import Settings
from desk.market import (
    MarketError,
    MarketUnavailable,
    PerpsMarket,
    SpotVolumePerps,
    binance_spot_klines,
    open_market,
)

SOL = "SOL/USDT:USDT"
NOW = 1_750_000_000_000
STEP = 4 * 3600 * 1000
LAST = (NOW // STEP - 1) * STEP  # the opening time of the newest closed candle


def exchange(rows, **methods):
    defaults = dict(
        parse_timeframe=lambda tf: STEP // 1000,
        milliseconds=lambda: NOW,
        fetch_ohlcv=lambda symbol, timeframe, **kwargs: rows,
    )
    return SimpleNamespace(**{**defaults, **methods})


def perp_rows(n: int, volume: float = 500.0) -> list[list]:
    """n closed candles and the one still forming, as an exchange gives them."""
    first = LAST - (n - 1) * STEP
    return [[first + k * STEP, 100 + k, 101 + k, 99 + k, 100.5 + k, volume] for k in range(n + 1)]


def spot_rows(n: int, volume: float = 7.0, skip: frozenset = frozenset()) -> list[list]:
    first = LAST - (n - 1) * STEP
    rows = [[first + k * STEP, "1", "1", "1", "1", str(volume + k)] for k in range(n + 1)]
    return [row for k, row in enumerate(rows) if k not in skip]


def on(pcfg) -> Settings:
    return pcfg.model_copy(update={"perps_volume_source": "binance_spot"})


def reader(rows):
    return lambda base, timeframe, limit: rows


# --- the option --------------------------------------------------------------------------------


def test_di_partenza_il_desk_legge_i_volumi_del_suo_exchange(pcfg):
    market = open_market(pcfg, exchange(perp_rows(3)))

    assert pcfg.perps_volume_source == "exchange"
    assert type(market) is PerpsMarket
    assert [c.volume for c in market.candles(SOL)] == [500.0, 500.0, 500.0]


def test_con_l_opzione_accesa_il_desk_dei_perpetui_legge_i_volumi_dello_spot_di_binance(pcfg):
    assert type(open_market(on(pcfg), exchange([]))) is SpotVolumePerps


def test_un_valore_sbagliato_nel_file_env_ferma_il_desk_invece_di_passare_inosservato():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, market="perps", perps_volume_source="binance")


def test_l_opzione_non_tocca_il_desk_spot():
    spot = Settings(_env_file=None, perps_volume_source="binance_spot")

    assert type(open_market(spot, exchange([]))).__name__ == "CcxtMarket"


# --- the candles -------------------------------------------------------------------------------


def test_i_prezzi_restano_dell_exchange_e_il_volume_e_quello_di_binance(pcfg):
    market = SpotVolumePerps(exchange(perp_rows(3)), on(pcfg), klines=reader(spot_rows(3)))

    candles = market.candles(SOL)

    assert [(c.open, c.high, c.low, c.close) for c in candles] == [
        (100, 101, 99, 100.5),
        (101, 102, 100, 101.5),
        (102, 103, 101, 102.5),
    ]
    assert [c.volume for c in candles] == [7.0, 8.0, 9.0]
    assert candles[-1].ts == LAST  # the candle still forming is left out, as before


def test_si_chiede_a_binance_la_moneta_del_contratto_contro_usdt(pcfg):
    asked = []

    def klines(base, timeframe, limit):
        asked.append((base, timeframe))
        return spot_rows(3)

    SpotVolumePerps(exchange(perp_rows(3)), on(pcfg), klines=klines).candles(SOL)

    assert asked == [("SOL", on(pcfg).timeframe)]


def test_una_candela_che_binance_non_ha_si_toglie(pcfg):
    rows = spot_rows(4, skip=frozenset({1}))
    market = SpotVolumePerps(exchange(perp_rows(4)), on(pcfg), klines=reader(rows))

    candles = market.candles(SOL)

    assert len(candles) == 3
    assert [c.volume for c in candles] == [7.0, 9.0, 10.0]


def test_se_a_binance_manca_l_ultima_candela_chiusa_il_desk_aspetta(pcfg):
    """Without it the signal would be read on an older candle as if it were the last."""
    rows = spot_rows(3, skip=frozenset({2, 3}))
    market = SpotVolumePerps(exchange(perp_rows(3)), on(pcfg), klines=reader(rows))

    with pytest.raises(MarketUnavailable):
        market.candles(SOL)


def test_una_moneta_che_binance_non_ha_non_da_candele_e_quindi_nessun_segnale(pcfg):
    market = SpotVolumePerps(exchange(perp_rows(120)), on(pcfg), klines=reader(None))

    candles = market.candles(SOL)

    assert candles == []
    assert scout.evaluate(SOL, candles, 1e9, on(pcfg)) is None


@pytest.mark.parametrize("bad", ["-1", "nan", "inf", "tanto", None])
def test_un_volume_impossibile_ferma_la_moneta_invece_di_essere_usato(pcfg, bad):
    rows = spot_rows(3)
    rows[1][5] = bad
    market = SpotVolumePerps(exchange(perp_rows(3)), on(pcfg), klines=reader(rows))

    with pytest.raises(MarketError):
        market.candles(SOL)


def test_una_riga_troppo_corta_e_un_errore(pcfg):
    market = SpotVolumePerps(exchange(perp_rows(3)), on(pcfg), klines=reader([[LAST, "1"]]))

    with pytest.raises(MarketError):
        market.candles(SOL)


def test_il_prezzo_e_il_funding_restano_quelli_dell_exchange(pcfg):
    ex = exchange(perp_rows(3), fetch_ticker=lambda symbol: {"last": 123.4})

    def never(*args):
        raise AssertionError("Binance non va chiesto per il prezzo")

    assert SpotVolumePerps(ex, on(pcfg), klines=never).price(SOL) == 123.4


# --- the request to Binance --------------------------------------------------------------------


def answer(body):
    return lambda url, timeout=None: io.BytesIO(json.dumps(body).encode())


def http_error(code: int, body: dict | None = None):
    def raise_it(url, timeout=None):
        raw = io.BytesIO(json.dumps(body or {}).encode())
        raise urllib.error.HTTPError(url, code, "errore", {}, raw)

    return raise_it


def test_le_candele_di_binance_si_chiedono_al_sito_dei_soli_dati(monkeypatch):
    seen = []

    def urlopen(url, timeout=None):
        seen.append(url)
        return io.BytesIO(json.dumps([[1, "1", "1", "1", "1", "5"]]).encode())

    monkeypatch.setattr(market_module.urllib.request, "urlopen", urlopen)

    rows = binance_spot_klines("SOL", "4h", 202)

    assert rows == [[1, "1", "1", "1", "1", "5"]]
    assert seen == [
        "https://data-api.binance.vision/api/v3/klines?symbol=SOLUSDT&interval=4h&limit=202"
    ]


def test_una_moneta_che_binance_non_conosce_non_e_un_errore(monkeypatch):
    body = {"code": -1121, "msg": "Invalid symbol."}
    monkeypatch.setattr(market_module.urllib.request, "urlopen", http_error(400, body))

    assert binance_spot_klines("HYPE", "4h", 10) is None


@pytest.mark.parametrize("code", [403, 418, 429, 451, 503])
def test_binance_che_rifiuta_o_non_regge_vuol_dire_aspettare(monkeypatch, code):
    monkeypatch.setattr(market_module.urllib.request, "urlopen", http_error(code))

    with pytest.raises(MarketUnavailable):
        binance_spot_klines("SOL", "4h", 10)


def test_senza_rete_si_aspetta(monkeypatch):
    def down(url, timeout=None):
        raise urllib.error.URLError("rete assente")

    monkeypatch.setattr(market_module.urllib.request, "urlopen", down)

    with pytest.raises(MarketUnavailable):
        binance_spot_klines("SOL", "4h", 10)


def test_una_risposta_che_non_e_una_lista_di_candele_e_un_errore(monkeypatch):
    monkeypatch.setattr(market_module.urllib.request, "urlopen", answer({"strano": True}))

    with pytest.raises(MarketError):
        binance_spot_klines("SOL", "4h", 10)


def test_un_altro_errore_400_resta_un_errore(monkeypatch):
    body = {"code": -1100, "msg": "Illegal characters."}
    monkeypatch.setattr(market_module.urllib.request, "urlopen", http_error(400, body))

    with pytest.raises(MarketError):
        binance_spot_klines("SOL", "4h", 10)


@pytest.mark.parametrize("name", ["SOL&x=1", "sol", "", "A" * 30, "SOL/USDT"])
def test_un_nome_di_moneta_strano_non_finisce_mai_in_un_indirizzo(monkeypatch, name):
    def never(url, timeout=None):
        raise AssertionError("nessuna richiesta con un nome strano")

    monkeypatch.setattr(market_module.urllib.request, "urlopen", never)

    with pytest.raises(MarketError):
        binance_spot_klines(name, "4h", 10)
