"""Bigdata.com news for the Cronista: one search a morning, saved as plain data.

Usage: python bigdata.py LAVORO/bigdata.json
The key never lives here: the environment's proxy adds it to the requests for mcp.bigdata.com.
When anything goes wrong no file is written and the meeting goes on with the web, as before.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request

URL = "https://mcp.bigdata.com/"
QUERY = "Bitcoin and crypto market news in the last 24 hours"
MAX_CHUNKS = 4  # a search is paid by the text it returns: about 4 credits a chunk on 6/12/2026
FLOOR_CREDITS = 100  # below this balance the school stops spending and goes back to the web
TIMEOUT_S = 90
AFTER_READS = 4  # Bigdata takes the credits a little after the search: read the balance up to 4 times
AFTER_WAIT_S = 20  # seconds between those reads, so at most about a minute in all
FIELDS = ("titolo", "fonte", "ora", "url", "testo")


class BigdataError(Exception):
    """Bigdata did not answer, or answered something the school cannot use."""


def parse(body: str) -> dict:
    """The JSON-RPC answer inside a server-sent-events body, or a plain JSON body."""
    lines = [line[6:] for line in body.splitlines() if line.startswith("data: ")]
    try:
        answer = json.loads(lines[-1] if lines else body)
    except (json.JSONDecodeError, IndexError) as error:
        raise BigdataError(f"risposta non leggibile: {body[:200]!r}") from error
    if "error" in answer or answer.get("result", {}).get("isError"):
        raise BigdataError(f"Bigdata ha risposto con un errore: {str(answer)[:300]}")
    content = answer.get("result", {}).get("structuredContent")
    if not isinstance(content, dict):
        raise BigdataError("risposta senza dati")
    return content


def call(tool: str, arguments: dict) -> dict:
    """One tool call to Bigdata's server; the proxy puts the real key in place of the dummy."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": tool, "arguments": arguments}}
    request = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers={
        "x-api-key": "set-by-the-proxy", "content-type": "application/json",
        "accept": "application/json, text/event-stream"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            return parse(response.read().decode())
    except (urllib.error.URLError, TimeoutError) as error:
        raise BigdataError(f"Bigdata non raggiungibile: {error}") from error


def news(found: dict) -> list[dict]:
    """The search results as the Cronista reads them; a result missing a field is left out."""
    items = []
    for result in found.get("results") or []:
        item = {"titolo": result.get("headline"), "fonte": (result.get("source") or {}).get("name"),
                "ora": result.get("timestamp"), "url": result.get("url"),
                "testo": "\n".join(c.get("text", "") for c in result.get("chunks") or []).strip()}
        if all(isinstance(item[field], str) and item[field] for field in FIELDS):
            items.append(item)
    return items


def credits(call=call) -> float:
    balance = (call("bigdata_help", {}).get("payg") or {}).get("balance")
    if not isinstance(balance, (int, float)) or isinstance(balance, bool):
        raise BigdataError("saldo dei crediti non leggibile")
    return float(balance)


def credits_after(before: float, call=call, sleep=time.sleep) -> float | None:
    """The balance once Bigdata has taken the search, or None if it has not yet after a minute.

    Read at once, the balance was still the one before the search (12/12/2026: 715 -> 715),
    so the verbale said the search was free when it was not.
    """
    for read in range(AFTER_READS):
        if read:
            sleep(AFTER_WAIT_S)
        balance = credits(call)
        if balance < before:
            return balance
    return None


def morning(call=call, sleep=time.sleep) -> dict | None:
    """Today's news with the balance before and after, or None when the balance is too low."""
    before = credits(call)
    if before < FLOOR_CREDITS:
        return None
    request = {"search_mode": "smart", "query": {"text": QUERY, "max_chunks": MAX_CHUNKS}}
    items = news(call("bigdata_search", {"request": request}))
    if not items:
        raise BigdataError("la ricerca non ha dato notizie utilizzabili")
    after = credits_after(before, call, sleep)
    return {"notizie": items, "crediti_prima": before, "crediti_dopo": after}


def main(path: str) -> int:
    try:
        today = morning()
    except BigdataError as error:
        print(f"Bigdata saltato: {error}", file=sys.stderr)
        return 1
    if today is None:
        print(f"Bigdata saltato: saldo sotto {FLOOR_CREDITS} crediti.", file=sys.stderr)
        return 1
    with open(path, "w", encoding="utf-8") as out:
        json.dump(today, out, ensure_ascii=False, indent=1)
    after = today["crediti_dopo"]
    after = "non ancora scalati da Bigdata" if after is None else f"{after:g}"
    print(f"{len(today['notizie'])} notizie, crediti {today['crediti_prima']:g} -> {after}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("uso: python bigdata.py <file di uscita>")
    sys.exit(main(sys.argv[1]))
