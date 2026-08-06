"""Abstract data source. Subclasses return a list of Departure."""


class Source:
    def get_departures(self):
        """Return a list of Departure, soonest first.

        Must not raise for *expected* failure modes (no network, API error,
        bad JSON) -- return an empty list or stale-flagged data instead so the
        app keeps animating.  See SPEC "Hard constraints" #5.
        """
        raise NotImplementedError

    def close(self):
        """Release any held resources (sockets, sessions). Optional."""
