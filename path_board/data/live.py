"""Live departures from the proxy over HTTPS.

Never raises to the caller (SPEC constraint #5): on any wifi / HTTP / JSON
failure it returns the last good departures, flagging them stale once
STALE_SECONDS pass without a successful fetch, and backs off so a dead network
isn't hammered on every poll.

Wifi imports are lazy (inside _ensure_connected) so this module still imports
in the laptop sim, which lets the parse + stale + backoff logic be unit-tested
offline.  The board's poll timer (app.run's poll_seconds) is what limits how
often the blocking fetch runs -- accept one dropped animation frame per poll
(SPEC "Data layer").
"""

import time

from data.model import Departure
from data.source import Source

STALE_SECONDS = 90        # flag data stale after this long with no success
CONNECT_TIMEOUT = 8       # cap a single wifi connect attempt
HTTP_TIMEOUT = 10
_MAX_BACKOFF = 30


class LiveSource(Source):
    def __init__(self, proxy_url, station, ssid, password, debug=False):
        self._url = proxy_url
        self._station = station
        self._ssid = ssid
        self._password = password
        self._debug = debug
        self._session = None
        self._cache = []
        self._last_success = None
        self._backoff = 0
        self._retry_at = 0.0

    # -- Source API --------------------------------------------------------
    def get_departures(self):
        now = time.monotonic()
        if now < self._retry_at:            # still in a backoff window
            return self._stale_view(now)
        try:
            self._ensure_connected()
            departures = self._fetch()
            self._cache = departures
            self._last_success = now
            self._backoff = 0
            self._retry_at = 0.0
            return departures
        except Exception as err:            # noqa: BLE001 -- must never propagate
            self._backoff = min(self._backoff * 2 or 2, _MAX_BACKOFF)  # 2,4,8,16,30
            self._retry_at = now + self._backoff
            self._log("fetch failed; backing off", self._backoff, "s:", err)
            return self._stale_view(now)

    def close(self):
        self._session = None

    # -- internals ---------------------------------------------------------
    def _stale_view(self, now):
        if self._last_success is None:
            return []                       # never succeeded -> genuine no-data
        if (now - self._last_success) < STALE_SECONDS:
            return self._cache              # recent enough, still trust it
        return [
            Departure(d.line, d.direction, d.minutes, is_stale=True)
            for d in self._cache
        ]

    def _ensure_connected(self):
        if self._session is not None:
            return
        import ssl
        import socketpool
        import wifi
        import adafruit_requests

        self._log("connecting wifi:", self._ssid)
        wifi.radio.connect(self._ssid, self._password, timeout=CONNECT_TIMEOUT)
        pool = socketpool.SocketPool(wifi.radio)
        self._session = adafruit_requests.Session(pool, ssl.create_default_context())

    def _fetch(self):
        url = self._station_url()
        started = time.monotonic()
        response = self._session.get(url, timeout=HTTP_TIMEOUT)
        try:
            data = response.json()
        finally:
            response.close()
        self._log("fetched in %dms" % int((time.monotonic() - started) * 1000))
        return _parse(data)

    def _station_url(self):
        sep = "&" if "?" in self._url else "?"
        return "{}{}station={}".format(self._url, sep, self._station)

    def _log(self, *parts):
        if self._debug:
            print("[live]", *(str(p) for p in parts))


def _parse(data):
    """Proxy JSON -> sorted list[Departure]. Skips malformed rows, never raises."""
    if not isinstance(data, dict):
        return []
    departures = []
    for item in data.get("departures", []):
        try:
            departures.append(
                Departure(item["line"], item.get("dir", ""), int(item["min"]))
            )
        except (KeyError, TypeError, ValueError):
            continue  # tolerate a bad row without dropping the good ones
    departures.sort(key=lambda d: d.minutes)
    return departures
