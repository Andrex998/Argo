"""The school's agenda: the dated events the agents prepare for before they happen.

agenda.json holds only events with an official date, read at the source. Every morning
this prints the events of the next days and the ones just passed; the agents write a
forecast before an important event and the engine scores it afterwards
(judgment.calibration keeps those forecasts apart). Nothing here reads the network or
touches an order.

    python agenda.py [agenda.json] [YYYY-MM-DD]
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

FILE = Path(__file__).parent / "agenda.json"
AHEAD_DAYS = 7  # how far ahead the agents look every morning
BEHIND_DAYS = 2  # an event stays in view this long after its day, to be commented
MIN_COVER_DAYS = 30  # with less calendar than this ahead, the agenda asks to be refreshed
WEIGHTS = ("alto", "medio")
NEEDED = ("id", "giorno", "evento", "peso", "fonte")


class AgendaError(Exception):
    """The agenda cannot be used as it is written."""


def check(events: object) -> list[dict]:
    """The events in order of day, or an error that says which one is wrong and why."""
    if not isinstance(events, list):
        raise AgendaError("agenda: `eventi` deve essere una lista")
    seen: set[str] = set()
    for n, e in enumerate(events, 1):
        if not isinstance(e, dict):
            raise AgendaError(f"agenda, evento {n}: non è un oggetto")
        missing = [k for k in NEEDED if not str(e.get(k) or "").strip()]
        if missing:
            raise AgendaError(f"agenda, evento {n}: manca {', '.join(missing)}")
        try:
            date.fromisoformat(e["giorno"])
        except (TypeError, ValueError) as error:
            raise AgendaError(f"agenda, {e['id']}: il giorno {e['giorno']!r} non è una data") from error
        if e["peso"] not in WEIGHTS:
            raise AgendaError(f"agenda, {e['id']}: il peso deve essere uno tra {', '.join(WEIGHTS)}")
        if not str(e["fonte"]).startswith("https://"):
            raise AgendaError(f"agenda, {e['id']}: la fonte deve cominciare con https://")
        if e["id"] in seen:
            raise AgendaError(f"agenda: l'evento {e['id']} c'è due volte")
        seen.add(e["id"])
    return sorted(events, key=lambda e: (e["giorno"], e["id"]))


def load(path: str = str(FILE)) -> list[dict]:
    try:
        body = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise AgendaError(f"agenda: non riesco a leggere {path} ({error})") from error
    return check(body.get("eventi") if isinstance(body, dict) else None)


def window(events: list[dict], today: str, ahead: int = AHEAD_DAYS, behind: int = BEHIND_DAYS) -> dict:
    """What the agents see on `today`: the events of the next days and the ones just passed."""
    events, now = check(events), date.fromisoformat(today)
    coming, passed = [], []
    for e in events:
        gap = (date.fromisoformat(e["giorno"]) - now).days
        if 0 <= gap <= ahead:
            coming.append({**e, "tra_giorni": gap})
        elif -behind <= gap < 0:
            passed.append({**e, "giorni_fa": -gap})
    last = events[-1]["giorno"] if events else None
    stale = last is None or date.fromisoformat(last) < now + timedelta(days=MIN_COVER_DAYS)
    return {"oggi": today, "prossimi": coming, "appena_passati": passed, "copre_fino_al": last,
            "da_aggiornare": stale}  # fmt: skip


def main(argv: list[str]) -> None:
    path = argv[1] if len(argv) > 1 else str(FILE)
    today = argv[2] if len(argv) > 2 else datetime.now(UTC).date().isoformat()
    try:
        print(json.dumps(window(load(path), today), ensure_ascii=False))
    except (AgendaError, ValueError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
