"""Deterministic fake source: drives layout + sprite work with no network.

Cycles through a fixed script of departure sets so every render path -- normal,
stale, empty -- shows up without a proxy.  Also simulates failure modes on
demand via ``mode``.  Build against this first (SPEC "Data layer").
"""

from data.model import Departure
from data.source import Source

# A rotating script.  Minutes are chosen to exercise every sprite state:
# 0-1 -> dance, 2-5 -> run, else idle (see ui.character.state_for_minutes).
_SCRIPT = (
    [Departure("NWK-WTC", "E", 3), Departure("NWK-WTC", "E", 11)],
    [Departure("NWK-WTC", "E", 1), Departure("JSQ-33", "W", 6)],
    [Departure("NWK-WTC", "E", 0), Departure("NWK-WTC", "E", 8)],
    [Departure("JSQ-33", "W", 14), Departure("NWK-WTC", "E", 22)],
)


class FakeSource(Source):
    def __init__(self, mode="cycle"):
        """mode selects the behaviour to exercise:

        "cycle" - advance through _SCRIPT one set per fetch
        "empty" - always return [] (renders "no data")
        "stale" - like cycle, but every Departure flagged is_stale
        "raise" - raise on every fetch (to exercise the app's error handling)
        """
        self._mode = mode
        self._i = 0

    def get_departures(self):
        if self._mode == "raise":
            raise RuntimeError("simulated fetch failure")
        if self._mode == "empty":
            return []
        deps = _SCRIPT[self._i % len(_SCRIPT)]
        self._i += 1
        stale = self._mode == "stale"
        # Copy so callers can't mutate the script.
        return [Departure(d.line, d.direction, d.minutes, is_stale=stale) for d in deps]
