"""Wall-clock abstraction.

SystemClock reads the local time, which works on both the laptop (host clock)
and the board once CircuitPython's RTC has been set from NTP (see code.py).
The scene only needs hour/minute and minutes-since-midnight.
"""

import time


class SystemClock:
    def hh_mm(self):
        t = time.localtime()
        return t.tm_hour, t.tm_min

    def minutes_since_midnight(self):
        t = time.localtime()
        return t.tm_hour * 60 + t.tm_min


class FixedClock:
    """Deterministic clock for tests/sim: a fixed hour:minute."""

    def __init__(self, hh, mm):
        self._hh = hh
        self._mm = mm

    def hh_mm(self):
        return self._hh, self._mm

    def minutes_since_midnight(self):
        return self._hh * 60 + self._mm
