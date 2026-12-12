"""The desk's heartbeat: a sign of life for a service that alerts the owner's phone.

Every few minutes the desk calls a secret address at a monitoring service such as
healthchecks.io. The service expects the call. When it stops coming, the service alerts
the owner's phone. The call stops when:
- the PC is off or asleep;
- the desk stopped or froze;
- the connection dropped;
- the exchange could not price the open positions, so nobody is watching them.

Nothing goes out but the call itself, and nothing that comes back can change the desk.
The feature is optional. Without an address nothing is sent. The address is
DESK_HEARTBEAT_URL for the spot desk and DESK_PERPS_HEARTBEAT_URL for the perpetuals
desk, so that one desk cannot cover for the other.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from urllib.parse import urlparse

from desk.config import Settings

EVERY = 300.0  # seconds between two beats while all is well; the service waits for this
TIMEOUT = 10.0  # a call slower than this counts as failed: the desk must not wait on it


class Heartbeat:
    def __init__(self, url: str, timeout: float = TIMEOUT):
        parsed = urlparse(url)
        loopback = parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")
        if (parsed.scheme != "https" or not parsed.hostname) and not loopback:
            raise ValueError(
                "l'indirizzo del battito deve iniziare con https://, o il suo codice "
                "viaggerebbe in chiaro"
            )
        self.url = url
        self.host = parsed.hostname  # what may be shown: the rest of the address is secret
        self.timeout = timeout
        self.next_beat = 0.0
        self.failing = ""  # the last error, so the journal hears of trouble once

    @staticmethod
    def configured(cfg: Settings) -> bool:
        return bool(cfg.heartbeat_url)

    def beat(self, now: float) -> str:
        """Call the service, unless a beat went out less than EVERY seconds ago.
        Returns "" when all is well, otherwise what went wrong. A failed call is tried
        again at the desk's next pass."""
        if now < self.next_beat:
            return ""
        error = self._send()
        self.next_beat = 0.0 if error else now + EVERY
        return error

    def _send(self) -> str:
        try:
            with urllib.request.urlopen(self.url, timeout=self.timeout) as response:
                response.read()
        except urllib.error.HTTPError as e:
            detail = e.read()[:100].decode("utf-8", errors="replace")
            return f"risposta {e.code} dal servizio del battito: {detail}"
        except (urllib.error.URLError, OSError) as e:
            return f"servizio del battito non raggiungibile ({getattr(e, 'reason', e)})"
        return ""
