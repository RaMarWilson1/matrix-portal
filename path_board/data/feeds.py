"""Bundle of everything the scene needs, so app.run keeps one data argument.

- path:    a data.source.Source (fake or live) -> list[Departure]
- weather: has get(now) -> {temp_f, cond, sunrise_min, sunset_min}
- clock:   has hh_mm() and minutes_since_midnight()
"""


class Feeds:
    def __init__(self, path, weather, clock):
        self.path = path
        self.weather = weather
        self.clock = clock
