"""The heartbeat: a sign of life for a service that alerts the owner's phone when it stops.

A stand-in for the service runs on this PC; no request leaves it.
"""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from desk import cli, heartbeat
from desk.config import Settings
from desk.market import MarketError
from tests.conftest import breakout, quiet
from tests.test_perps import BTC, SOL, journal, perps_desk, rising


class Service:
    """A stand-in for healthchecks.io that counts the pings it receives."""

    def __init__(self, status=200):
        self.status = status
        self.paths: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                outer.paths.append(self.path)
                self.send_response(outer.status)
                self.end_headers()
                self.wfile.write(b"OK" if outer.status < 300 else b"not found")

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/codice-segreto"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def service():
    s = Service()
    yield s
    s.close()


class Recorder:
    """A heartbeat that only remembers when it was asked to beat."""

    failing = ""

    def __init__(self, answer=""):
        self.answer = answer
        self.beats: list[float] = []

    def beat(self, now):
        self.beats.append(now)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


# --- the settings --------------------------------------------------------------


def test_senza_indirizzo_il_battito_e_spento():
    assert not heartbeat.Heartbeat.configured(Settings(_env_file=None))
    assert heartbeat.Heartbeat.configured(
        Settings(_env_file=None, heartbeat_url="https://hc-ping.com/abc")
    )


def test_ogni_desk_ha_il_suo_indirizzo_cosi_uno_non_copre_l_altro():
    both = dict(
        heartbeat_url="https://hc-ping.com/spot", perps_heartbeat_url="https://hc-ping.com/p"
    )

    spot = Settings(_env_file=None, **both)
    perps = Settings(_env_file=None, market="perps", **both)
    perps_alone = Settings(_env_file=None, market="perps", heartbeat_url="https://hc-ping.com/spot")

    assert spot.heartbeat_url == "https://hc-ping.com/spot"
    assert perps.heartbeat_url == "https://hc-ping.com/p"
    assert perps_alone.heartbeat_url == ""  # the spot desk's address is never borrowed


def test_l_indirizzo_viaggia_solo_cifrato():
    with pytest.raises(ValueError, match="https"):
        heartbeat.Heartbeat("http://hc-ping.com/abc")
    heartbeat.Heartbeat("https://hc-ping.com/abc")
    heartbeat.Heartbeat("http://127.0.0.1:8000/abc")  # this PC only


def test_si_mostra_solo_il_servizio_non_il_codice_segreto():
    assert heartbeat.Heartbeat("https://hc-ping.com/abc-123").host == "hc-ping.com"


# --- sending -------------------------------------------------------------------


def test_un_battito_arriva_al_servizio(service):
    assert heartbeat.Heartbeat(service.url).beat(now=1000.0) == ""

    assert service.paths == ["/codice-segreto"]


def test_tra_due_battiti_passano_cinque_minuti(service):
    beat = heartbeat.Heartbeat(service.url)

    beat.beat(1000.0)
    beat.beat(1000.0 + 60)
    beat.beat(1000.0 + heartbeat.EVERY - 1)
    assert len(service.paths) == 1

    beat.beat(1000.0 + heartbeat.EVERY)
    assert len(service.paths) == 2


def test_dopo_un_errore_riprova_al_giro_dopo():
    refusing = Service(status=404)
    try:
        beat = heartbeat.Heartbeat(refusing.url)
        error = beat.beat(1000.0)
        assert error.startswith("risposta 404")
        refusing.status = 200
        assert beat.beat(1000.0 + 60) == ""  # one minute later, not five
        assert len(refusing.paths) == 2
    finally:
        refusing.close()


def test_un_servizio_irraggiungibile_si_dice_in_parole_senza_il_codice():
    dead = heartbeat.Heartbeat("http://127.0.0.1:9/codice-segreto", timeout=2)

    error = dead.beat(1000.0)

    assert error.startswith("servizio del battito non raggiungibile")
    assert "codice-segreto" not in error


# --- in the desk's loop --------------------------------------------------------


def unreachable(symbol):
    raise MarketError(f"{symbol}: exchange non raggiungibile")


def desk_with_a_position(pcfg):
    desk, market, clock = perps_desk(pcfg, {SOL: breakout(), BTC: rising()})
    desk.cycle()
    assert desk.store.perps_positions()
    return desk, market, clock


def test_il_desk_segna_quando_ha_letto_il_prezzo_di_ogni_posizione(pcfg):
    desk, market, clock = desk_with_a_position(pcfg)
    clock.advance(1 / 60)

    desk.monitor()
    assert desk.store.get_float("priced_at") == clock()

    clock.advance(1 / 60)
    market.price = unreachable
    desk.monitor()
    assert desk.store.get_float("priced_at") == clock() - 60  # the earlier pass, not this one
    assert desk.store.perps_positions()  # the position is still there, unwatched


def test_il_battito_parte_solo_se_le_posizioni_sono_state_controllate(pcfg):
    desk, market, clock = desk_with_a_position(pcfg)
    beat = Recorder()

    clock.advance(1 / 60)
    started = clock()
    desk.monitor()
    cli.beat(desk, beat, started)
    assert beat.beats == [clock()]

    clock.advance(1 / 60)
    market.price = unreachable
    started = clock()
    desk.monitor()
    cli.beat(desk, beat, started)
    assert len(beat.beats) == 1  # no sign of life: if this lasts, the phone hears of it


def test_senza_posizioni_aperte_basta_che_il_desk_giri(pcfg):
    desk, _, clock = perps_desk(pcfg, {SOL: quiet()})
    beat = Recorder()

    started = clock()
    desk.monitor()
    cli.beat(desk, beat, started)

    assert beat.beats == [clock()]


def test_il_diario_sente_il_problema_una_volta_e_la_ripresa(pcfg):
    desk, _, clock = perps_desk(pcfg, {SOL: quiet()})
    beat = Recorder()

    for answer in ["servizio del battito non raggiungibile (x)", "risposta 500 (y)", ""]:
        beat.answer = answer
        started = clock()
        desk.monitor()
        cli.beat(desk, beat, started)
        clock.advance(1 / 60)

    text = journal(desk)
    assert text.count("battito non inviato") == 1
    assert "battito di nuovo inviato" in text
    assert beat.failing == ""


def test_un_battito_rotto_non_ferma_mai_il_desk(pcfg):
    desk, _, clock = perps_desk(pcfg, {SOL: quiet()})
    beat = Recorder(answer=RuntimeError("rete strana"))

    started = clock()
    desk.monitor()
    cli.beat(desk, beat, started)

    assert "battito non inviato: battito non riuscito (rete strana)" in journal(desk)
