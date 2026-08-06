"""Departure: a plain value object (no dataclasses on CircuitPython)."""


class Departure:
    __slots__ = ("line", "direction", "minutes", "is_stale")

    def __init__(self, line, direction, minutes, is_stale=False):
        self.line = line            # e.g. "NWK-WTC"
        self.direction = direction  # "E" / "W"
        self.minutes = minutes      # whole minutes until departure
        self.is_stale = is_stale    # True when the data is old / unreliable

    def __repr__(self):
        return "Departure({!r}, {!r}, {!r}, stale={!r})".format(
            self.line, self.direction, self.minutes, self.is_stale
        )
