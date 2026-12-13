"""Tests of exam E07-A: relative strength as a filter on the breakout's trades. No network."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "research"))

import relative  # noqa: E402

DAYS = [f"2025-01-{d:02d}" for d in range(1, 32)] + [f"2025-02-{d:02d}" for d in range(1, 21)]


def _closes(daily_pct: float) -> dict[str, float]:
    """A coin that moves `daily_pct` on even days and half of it on odd days, from 100."""
    out, price = {}, 100.0
    for i, d in enumerate(DAYS):
        price *= 1 + (daily_pct if i % 2 else daily_pct / 2) / 100
        out[d] = price
    return out


def test_il_punteggio_usa_la_chiusura_di_ieri_e_salta_il_giorno_dell_entrata():
    closes = {d: float(i + 1) for i, d in enumerate(DAYS)}  # 1, 2, 3...

    r = relative.momentum(closes, "2025-02-10", 21)

    # yesterday is 2025-02-09 (the 40th day), 21 days before is the 19th
    assert round(r, 9) == round(40 / 19 - 1, 9)


def test_senza_abbastanza_storia_non_c_e_punteggio():
    closes = _closes(1.0)

    assert relative.score(closes, "2025-01-10", 21) is None


def test_la_classifica_mette_in_alto_chi_e_salito_di_piu():
    table = {"UP": _closes(1.0), "FLAT": _closes(0.1), "DOWN": _closes(-1.0)}

    got = relative.thirds(table, "2025-02-15", 21)

    assert got == {"UP": "alto", "FLAT": "mezzo", "DOWN": "basso"}


def test_restano_i_long_sulle_forti_e_gli_short_sulle_deboli():
    thirds = {"UP": "alto", "FLAT": "mezzo", "DOWN": "basso"}

    assert relative.kept("long", thirds.get("UP")) is True
    assert relative.kept("short", thirds.get("DOWN")) is True
    assert relative.kept("long", thirds.get("DOWN")) is False
    assert relative.kept("short", thirds.get("FLAT")) is False
    assert relative.kept("long", None) is False  # a coin without a rank is not kept


def test_un_filtro_che_tiene_le_operazioni_migliori_batte_gli_scarti_a_caso():
    rows = [{"r": 2.0, "tenuta": True}] * 30 + [{"r": -1.0, "tenuta": False}] * 70

    got = relative.against_chance(rows, draws=300, seed=3)

    assert got["tenute"] == 30 and got["quota"] == 0.3
    assert got["media_tenute"] == 2.0 and got["media_tutte"] == -0.1
    assert got["percentile"] >= 99.0


def test_un_filtro_senza_informazione_non_batte_gli_scarti_a_caso():
    rows = [{"r": 1.0 if i % 2 else -1.0, "tenuta": i % 4 < 2} for i in range(200)]

    got = relative.against_chance(rows, draws=300, seed=3)

    assert abs(got["media_tenute"]) < 1e-9
    assert got["percentile"] < 95.0
