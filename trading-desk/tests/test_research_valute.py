"""Exams E16, E17 and E18 (research/valute.py): the rules as the library writes them, on made-up
prices. No request to FRED, the CFTC or Twelve Data is made here."""

import io
import random
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import valute  # noqa: E402  research/valute.py

SPREAD_AUD = valute.school.MARKETS["AUD/USD"]["spread"]
SPREAD_GOLD = valute.school.MARKETS["XAU/USD"]["spread"]


def months(start_year: int, n: int, value: float) -> dict[str, float]:
    return {valute.month_back(f"{start_year}-01", -k): value for k in range(n)}


def flat_table(**by_ccy: float) -> dict:
    """Every currency at its rate for 2019-2021; the ones not named are at zero."""
    return {c: months(2019, 36, by_ccy.get(c, 0.0)) for c in valute.RATE_CODES}


def weekdays(start: str, n: int) -> list[str]:
    out, day = [], date.fromisoformat(start)
    while len(out) < n:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


# --- rates -----------------------------------------------------------------------------------


def test_il_tasso_noto_e_quello_di_due_mesi_prima():
    table = {"AUD": {"2020-01": 1.0, "2020-02": 2.0, "2020-03": 3.0}}

    assert valute.rate_at(table, "AUD", "2020-04-15") == 2.0
    assert valute.rate_at(table, "AUD", "2020-04-30") == 2.0


def test_se_il_mese_manca_vale_l_ultimo_precedente_ma_non_oltre_un_anno():
    table = {"AUD": {"2020-01": 1.0}}

    assert valute.rate_at(table, "AUD", "2020-06-10") == 1.0  # April is missing: back to January
    assert valute.rate_at(table, "AUD", "2021-03-10") == 1.0  # January 2021 minus 12 months
    assert valute.rate_at(table, "AUD", "2021-04-10") is None
    assert valute.rate_at(table, "NZD", "2020-06-10") is None


def test_un_csv_di_fred_salta_i_valori_mancanti():
    text = "observation_date,X\n2020-01-01,1.5\n2020-01-02,.\n2020-01-03,\n2020-01-06,1.7\n"

    assert valute.read_fred(text) == {"2020-01-01": 1.5, "2020-01-06": 1.7}


# --- E16 -------------------------------------------------------------------------------------


def test_carry_long_i_tre_tassi_piu_alti_e_short_i_tre_piu_bassi():
    known = {
        "AUD": 5.0,
        "NZD": 6.0,
        "GBP": 4.0,
        "USD": 3.0,
        "CAD": 2.0,
        "EUR": 1.0,
        "CHF": 0.0,
        "JPY": -0.1,
    }

    long, short = valute.carry_pick(known)

    assert long == ["NZD", "AUD", "GBP"]
    assert sorted(short) == ["CHF", "EUR", "JPY"]


def test_a_parita_di_tasso_decide_il_nome_cosi_il_conto_si_ripete():
    known = dict.fromkeys(valute.RATE_CODES, 1.0)

    long, short = valute.carry_pick(known)

    assert long == ["AUD", "CAD", "CHF"]
    assert short == ["JPY", "NZD", "USD"]


def test_il_dollaro_lascia_vuoto_il_suo_posto_e_le_coppie_rovesciate_cambiano_verso():
    weights = valute.pair_weights(["AUD", "USD", "NZD"], ["JPY", "CHF", "EUR"])

    assert weights["AUD/USD"] == pytest.approx(1 / 3)
    assert weights["NZD/USD"] == pytest.approx(1 / 3)
    assert weights["EUR/USD"] == pytest.approx(-1 / 3)
    assert weights["USD/JPY"] == pytest.approx(1 / 3)  # short the yen is long USD/JPY
    assert weights["USD/CHF"] == pytest.approx(1 / 3)
    assert weights["GBP/USD"] == 0.0 and weights["USD/CAD"] == 0.0


def test_il_carry_comincia_quando_tutte_le_valute_hanno_il_tasso():
    table = flat_table(AUD=5.0, NZD=6.0, GBP=4.0, JPY=-1.0, CHF=-0.5)
    del table["CHF"]["2019-01"]  # the franc has no rate for the first decision

    targets = valute.carry_targets(["2019-03-29", "2019-04-30"], table)

    assert list(targets) == ["2019-04-30"]
    assert targets["2019-04-30"]["NZD/USD"] == pytest.approx(1 / 3)


def test_il_placebo_del_carry_estrae_tre_long_e_tre_short_diversi():
    table = flat_table(AUD=5.0)

    targets = valute.carry_targets(["2020-06-30"], table, rng=random.Random(1))

    row = targets["2020-06-30"]
    assert sum(abs(w) for w in row.values()) <= 2.0 + 1e-9
    assert sum(1 for w in row.values() if w) in (5, 6)  # 6 currencies, one may be the dollar


# --- the portfolio: interest and costs -------------------------------------------------------


def test_un_long_incassa_la_differenza_dei_tassi_meno_il_ricarico():
    days = ["2020-01-02", "2020-12-27"]  # 360 days apart
    prices = {"AUD/USD": dict.fromkeys(days, 1.0)}
    table = flat_table(AUD=5.0, USD=1.0)

    run = valute.simulate(days, prices, {days[0]: {"AUD/USD": 1.0}}, table, markup=0.01)

    cost = 10_000 * 2 * SPREAD_AUD
    assert run["costs"] == pytest.approx(cost)
    assert run["interest"] == pytest.approx(10_000 * (0.05 - 0.01 - 0.01))
    assert run["curve"][-1][1] == pytest.approx(10_000 - cost + 300)


def test_uno_short_paga_la_differenza_dei_tassi_piu_il_ricarico():
    days = ["2020-01-02", "2020-12-27"]
    prices = {"AUD/USD": dict.fromkeys(days, 1.0)}
    table = flat_table(AUD=5.0, USD=1.0)

    run = valute.simulate(days, prices, {days[0]: {"AUD/USD": -1.0}}, table, markup=0.01)

    assert run["interest"] == pytest.approx(-10_000 * (0.04 + 0.01))


def test_un_long_sull_oro_paga_il_tasso_del_dollaro_piu_il_ricarico():
    days = ["2020-01-02", "2020-12-27"]
    prices = {"XAU/USD": dict.fromkeys(days, 2000.0)}
    table = flat_table(USD=4.0)

    run = valute.simulate(days, prices, {days[0]: {"XAU/USD": 0.5}}, table, markup=0.01)

    assert run["costs"] == pytest.approx(2.5 * 2 * SPREAD_GOLD)
    assert run["interest"] == pytest.approx(-5_000 * (0.04 + 0.01))


def test_senza_tassi_non_si_contano_interessi():
    days = ["2020-01-02", "2020-12-27"]
    prices = {"AUD/USD": dict.fromkeys(days, 1.0)}

    run = valute.simulate(days, prices, {days[0]: {"AUD/USD": 1.0}})

    assert run["interest"] == 0.0


def test_il_guadagno_segue_il_prezzo_e_i_costi_doppi_raddoppiano():
    days = ["2020-01-02", "2020-01-03"]
    prices = {"AUD/USD": {days[0]: 1.0, days[1]: 1.01}}
    targets = {days[0]: {"AUD/USD": 1.0}}

    once = valute.simulate(days, prices, targets)
    twice = valute.simulate(days, prices, targets, cost_mult=2.0)

    assert once["curve"][-1][1] == pytest.approx(10_000 + 100 - once["costs"])
    assert twice["costs"] == pytest.approx(2 * once["costs"])


def test_un_mercato_senza_prezzo_quel_giorno_tiene_la_posizione():
    days = ["2020-01-02", "2020-01-03", "2020-01-06"]
    prices = {"AUD/USD": {days[0]: 1.0, days[2]: 1.02}}
    targets = {days[0]: {"AUD/USD": 1.0}, days[1]: {"AUD/USD": 0.0}}

    run = valute.simulate(days, prices, targets)

    assert run["curve"][-1][1] == pytest.approx(10_000 + 200 - run["costs"])


def test_un_peso_cambia_solo_oltre_il_25_per_cento_di_quello_tenuto():
    assert not valute.changes(0.12, 0.10, valute.BAND)
    assert valute.changes(0.13, 0.10, valute.BAND)
    assert valute.changes(0.10, 0.0, valute.BAND)
    assert valute.changes(-0.10, 0.10, valute.BAND)
    assert not valute.changes(0.0, 0.0, valute.BAND)


# --- E17 -------------------------------------------------------------------------------------


def test_contro_gli_speculatori_quando_sono_al_massimo_e_con_loro_al_minimo():
    rising = [float(k) for k in range(156)]
    falling = rising[::-1]
    middle = rising[:-1] + [77.5]

    assert valute.cot_signal(rising, 155) == -1
    assert valute.cot_signal(falling, 155) == 1
    assert valute.cot_signal(middle, 155) == 0


def test_servono_156_settimane_e_conta_solo_la_finestra():
    values = [1000.0] + [float(k) for k in range(156)]  # an old peak, outside the window

    assert valute.cot_signal(values[:155], 154) == 0
    assert valute.cot_signal(values, 156) == -1


def test_si_opera_il_lunedi_dopo_la_pubblicazione_mai_prima():
    days = ["2024-01-05", "2024-01-08", "2024-01-09"]

    assert valute.action_day("2024-01-02", days) == "2024-01-08"  # a Tuesday report
    assert valute.action_day("2024-01-02", ["2024-01-05", "2024-01-09"]) == "2024-01-09"
    assert valute.action_day("2024-01-02", days, delay=13) is None


def test_un_rapporto_uscito_in_ritardo_non_da_posizione():
    rows = [((date(2010, 1, 5) + timedelta(weeks=k)).isoformat(), float(k)) for k in range(200)]
    late_ones = [r for r, _ in rows if valute.late(r)]
    days = weekdays("2010-01-01", 1200)

    signs = valute.cot_signs({"EUR/USD": rows}, days)

    assert late_ones  # the 2013 shutdown falls in these 200 weeks
    for report in late_ones:
        assert signs[valute.action_day(report, days)]["EUR/USD"] == 0
    assert signs[valute.action_day(rows[160][0], days)]["EUR/USD"] == -1


def test_per_yen_franco_e_canadese_la_coppia_va_rovesciata():
    assert valute.pair_sign("EUR/USD", -1) == -1
    assert valute.pair_sign("XAU/USD", 1) == 1
    assert valute.pair_sign("USD/JPY", -1) == 1


def test_il_peso_di_un_segnale_e_un_ottavo_del_dieci_per_cento_sulla_volatilita():
    days = weekdays("2020-01-01", 80)
    closes = [1.0 * (1.01 if k % 2 else 1.0) for k in range(80)]
    series = {"EUR/USD": valute.Series(dict(zip(days, closes, strict=True)))}

    targets = valute.cot_targets({days[-1]: {"EUR/USD": -1}}, series)

    vol = valute.vol60(closes, 79)
    assert targets[days[-1]]["EUR/USD"] == pytest.approx(-(0.10 / 8) / vol)


def test_il_placebo_tiene_gli_episodi_e_tira_una_moneta_per_ognuno():
    signs = {
        "d1": {"EUR/USD": -1, "XAU/USD": 0},
        "d2": {"EUR/USD": -1, "XAU/USD": 1},
        "d3": {"EUR/USD": 0, "XAU/USD": 1},
        "d4": {"EUR/USD": 1, "XAU/USD": 1},
    }

    found = valute.episodes(signs)
    drawn = valute.coin_episodes(signs, random.Random(3))

    assert found == [
        ("EUR/USD", ["d1", "d2"]),
        ("EUR/USD", ["d4"]),
        ("XAU/USD", ["d2", "d3", "d4"]),
    ]
    for day, row in signs.items():
        for symbol, sign in row.items():
            assert abs(drawn[day][symbol]) == abs(sign)
    assert drawn["d1"]["EUR/USD"] == drawn["d2"]["EUR/USD"]
    assert len({drawn[d]["XAU/USD"] for d in ("d2", "d3", "d4")}) == 1


def test_i_file_della_cftc_danno_long_meno_short_sull_open_interest(tmp_path):
    head = (
        '"Market and Exchange Names","As of Date in Form YYMMDD","As of Date in Form YYYY-MM-DD",'
        '"CFTC Contract Market Code","Open Interest (All)","Noncommercial Positions-Long (All)",'
        '"Noncommercial Positions-Short (All)"\n'
    )
    lines = []
    for k in range(valute.COT_WEEKS):
        day = (date(2000, 1, 4) + timedelta(weeks=k)).isoformat()
        for code in valute.COT_CODES.values():
            lines.append(f'"X",000000,{day},{code},  1000,  300,  100\n')
    lines.append('"OLD",000000,1990-01-02,099741,  1000,  900,  100\n')
    lines.append('"WHEAT",000000,2000-01-04,001602,  1000,  900,  100\n')
    path = tmp_path / "deacot.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("annual.txt", head + "".join(lines))

    reports = valute.read_cot([path])

    assert set(reports) == set(valute.COT_CODES)
    assert reports["EUR/USD"][0] == ("2000-01-04", pytest.approx(0.2))
    assert len(reports["EUR/USD"]) == valute.COT_WEEKS


def test_troppo_pochi_rapporti_e_un_errore_non_un_esame(tmp_path):
    path = tmp_path / "deacot.zip"
    head = (
        '"As of Date in Form YYYY-MM-DD","CFTC Contract Market Code","Open Interest (All)",'
        '"Noncommercial Positions-Long (All)","Noncommercial Positions-Short (All)"\n'
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("annual.txt", head + "2000-01-04,099741,1000,300,100\n")

    with pytest.raises(valute.DataError):
        valute.read_cot([path])


# --- E18 -------------------------------------------------------------------------------------


def trend_series(step: float, n: int = 300) -> tuple[list[str], valute.Series]:
    days = weekdays("2019-06-03", n)
    closes = [100.0 * (1 + step * k) * (1.002 if k % 2 else 1.0) for k in range(n)]
    return days, valute.Series(dict(zip(days, closes, strict=True)))


def test_il_trend_a_12_mesi_segue_il_segno_del_rendimento_di_252_giorni():
    days, up = trend_series(0.001)
    _, down = trend_series(-0.001)
    table = flat_table(USD=1.0)

    targets = valute.trend_targets([days[-1]], {"EUR/USD": up, "GBP/USD": down}, table)

    row = targets[days[-1]]
    assert row["EUR/USD"] > 0 > row["GBP/USD"]
    vol = valute.vol60(up.values, len(days) - 1)
    assert row["EUR/USD"] == pytest.approx(min(valute.CAP_MARKET, (0.10 / 2) / vol))


def test_un_mercato_entra_solo_con_252_giorni_di_storia():
    days, up = trend_series(0.001, n=252)  # needs 253 prices for a 252-day return
    table = flat_table(USD=1.0)

    assert valute.trend_targets([days[-1]], {"EUR/USD": up}, table) == {}
    assert valute.trend_targets([days[-1]], {"EUR/USD": up}, table, lookback=126)


def test_il_periodo_del_trend_parte_quando_tutte_le_valute_hanno_il_tasso():
    table = flat_table(USD=1.0)
    del table["JPY"]["2019-01"]  # the yen's first rate is February 2019

    ends = ["2019-03-29", "2019-04-30", "2019-05-31"]

    assert valute.all_rates_from(ends, table) == ["2019-04-30", "2019-05-31"]
    assert valute.all_rates_from(ends, {}) == []


def test_i_pesi_non_superano_mezzo_capitale_per_mercato_e_tre_volte_in_tutto():
    weights = valute.capped({s: 0.9 for s in ("a", "b", "c", "d", "e", "f", "g", "h")})

    assert all(w == pytest.approx(3.0 / 8) for w in weights.values())
    assert valute.capped({"a": -2.0}) == {"a": -0.5}


def test_il_placebo_del_trend_tiene_i_pesi_e_cambia_solo_i_segni():
    days, up = trend_series(0.001)
    table = flat_table(USD=1.0)

    real = valute.trend_targets([days[-1]], {"EUR/USD": up}, table)
    fake = valute.trend_targets([days[-1]], {"EUR/USD": up}, table, rng=random.Random(5))

    assert abs(fake[days[-1]]["EUR/USD"]) == pytest.approx(abs(real[days[-1]]["EUR/USD"]))


# --- measures --------------------------------------------------------------------------------


def test_le_fini_mese_lasciano_fuori_il_mese_non_finito():
    days = ["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-28", "2020-03-02", "2020-03-10"]

    assert valute.month_ends(days) == ["2020-01-31", "2020-02-28"]


def test_gli_anni_solari_contano_solo_se_completi():
    curve = [
        ("2019-07-01", 100.0),
        ("2019-12-31", 110.0),
        ("2020-12-31", 99.0),
        ("2021-06-30", 120.0),
    ]

    assert valute.calendar_years(curve) == {"2020": pytest.approx(-0.1)}


def test_calo_massimo_e_rendimento_da_una_data():
    curve = [
        ("2020-01-01", 100.0),
        ("2020-06-01", 120.0),
        ("2021-01-04", 90.0),
        ("2021-06-01", 108.0),
    ]

    assert valute.max_drop(curve) == pytest.approx(0.25)
    assert valute.since(curve, "2021-01-01") == pytest.approx(108 / 120 - 1)
    assert valute.years_before("2024-02-29", 5) == "2019-02-28"


def test_il_95_percentile_e_il_951esimo_di_mille():
    draws = [float(k) for k in range(1000)]

    assert valute.percentile(draws, 0.95) == 950.0
    assert valute.percentile(draws, 0.975) == 975.0
    assert valute.beaten(950.0, draws) == pytest.approx(0.95)


def test_i_criteri_di_base_sharpe_e_anni_positivi():
    good = {"sharpe": 0.31, "anni": {"2020": 0.1, "2021": 0.1, "2022": -0.1}, "anni_positivi": 2}
    weak = {"sharpe": 0.29, "anni": {"2020": 0.1, "2021": -0.1}, "anni_positivi": 1}

    assert valute.basics(good) == {"sharpe": True, "anni_positivi": True}
    assert valute.basics(weak) == {"sharpe": False, "anni_positivi": False}


def test_un_buffer_non_e_un_file_scaricato(tmp_path, monkeypatch):
    """fetch never calls the network when the file is already there."""

    def boom(*args, **kwargs):
        raise AssertionError("nessuna richiesta nei test")

    monkeypatch.setattr(valute.urllib.request, "urlopen", boom)
    path = tmp_path / "x.csv"
    path.write_text(io.StringIO("a,b\n").getvalue())

    assert valute.fetch("https://example.invalid/x", path) == path
