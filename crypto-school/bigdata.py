"""The news of Bigdata.com for the Cronista: agency and newspaper articles of the last 24 hours.

The morning meeting runs it before the Cronista's briefing:
    python3 crypto-school/bigdata.py LAVORO/bigdata.json
It writes the list of the news to the file and prints one line of summary; when Bigdata.com
does not answer, or the credits are about to end, it writes nothing, prints {"error": ...}
and the Cronista works with the web as always.

The API key is not here and must never be: the cloud environment's network proxy adds it
(header x-api-key) to every request to mcp.bigdata.com. Each search costs credits of the
user's account: one search of 6 pieces took 32 credits (US$0.32) on 6/12/2026, charged in
two steps within a few minutes (24, then 8), so the balance read right after a search is not
yet the final one. Reading the balance is free. The searches are few, never repeated after
an error, and stop before the balance runs out.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

URL = "https://mcp.bigdata.com/"
# One theme per search, the most useful first: the meeting does the first SEARCHES of them.
THEMES = (
    "Bitcoin and crypto market news in the last 24 hours",
    "Federal Reserve, US dollar and Treasury yields news in the last 24 hours",
    "Cryptocurrency regulation and exchange news in the last 24 hours",
)
SEARCHES = 1  # searches of every morning
CHUNKS = 6  # pieces of text per search: the cost grows with the text that comes back
RESERVE = 40.0  # credits: under this balance no search is made (one search took 32)
LOW = 150.0  # credits: under this balance the summary carries a warning for the user
TIMEOUT = 90  # seconds

Post = Callable[[dict], str]


class BigdataError(Exception):
    """Bigdata.com did not answer, refused, or has no credits left: the meeting does without it."""


def _post(payload: dict) -> str:
    request = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-06-18",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read().decode()
    except (urllib.error.URLError, TimeoutError) as e:
        raise BigdataError(f"Bigdata.com non risponde: {e}") from e


def parse(raw: str) -> dict:
    """The structured content of a tool's answer, which comes as plain JSON or as one server-sent event."""
    events = [line[5:] for line in raw.splitlines() if line.startswith("data:")]
    try:
        body = json.loads(events[-1] if events else raw)
    except ValueError as e:
        raise BigdataError(f"Bigdata.com ha risposto senza JSON: {raw[:160]!r}") from e
    if "error" in body:
        raise BigdataError(f"Bigdata.com: {str(body['error'].get('message'))[:160]}")
    result = body.get("result") or {}
    if result.get("isError"):
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        raise BigdataError(f"Bigdata.com: {' '.join(texts)[:160]}")
    return result.get("structuredContent") or {}


def call(tool: str, arguments: dict, post: Post = _post) -> dict:
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    return parse(post(payload))


def news(found: dict) -> list[dict]:
    """The articles of one search, as the Cronista reads them. The source is the newspaper, not Bigdata."""
    return [
        {
            "titolo": article.get("headline", ""),
            "fonte": (article.get("source") or {}).get("name", ""),
            "ora": article.get("timestamp", ""),  # UTC
            "url": article.get("url", ""),
            "testo": "\n\n".join(chunk.get("text", "") for chunk in article.get("chunks", [])),
        }
        for article in found.get("results", [])
    ]


def collect(searches: int = SEARCHES, post: Post = _post) -> dict:
    """Checks the balance, then does the first `searches` themes; each article is kept once."""
    payg = call("bigdata_help", {}, post).get("payg") or {}
    balance = payg.get("balance")
    if not isinstance(balance, (int, float)) or payg.get("outOfCredits") or balance < RESERVE:
        raise BigdataError(f"Bigdata.com: crediti finiti o quasi (saldo {balance}), nessuna ricerca fatta")
    seen: dict[str, dict] = {}
    tokens = 0
    themes = THEMES[: max(0, searches)]
    for theme in themes:
        request = {"search_mode": "smart", "query": {"text": theme, "max_chunks": CHUNKS}}
        found = call("bigdata_search", {"request": request}, post)
        tokens += sum((found.get("metadata") or {}).get("usage", {}).values())
        for item in news(found):
            seen.setdefault(item["url"], item)
    warning = ""
    if balance < LOW:
        warning = f"Bigdata.com: prima delle ricerche di oggi restavano {int(balance)} crediti, stanno per finire."
    return {
        "notizie": list(seen.values()),
        "ricerche": len(themes),
        "crediti_prima": balance,
        "gettoni": tokens,
        "avviso": warning,
    }


def main(argv: list[str], post: Post = _post) -> int:
    out = Path(argv[0])
    searches = int(argv[1]) if len(argv) > 1 else SEARCHES
    try:
        got = collect(searches, post)
    except BigdataError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    out.write_text(json.dumps(got["notizie"], ensure_ascii=False, indent=1))
    print(json.dumps({**got, "notizie": len(got["notizie"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("uso: python3 bigdata.py <file di uscita> [quante ricerche]")
    sys.exit(main(sys.argv[1:]))
