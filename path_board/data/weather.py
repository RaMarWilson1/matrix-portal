"""Weather + sun-times source (Open-Meteo on device, canned in the sim).

Returns temperature, a scene weather condition string, and today's sunrise/sunset
minutes (for AUTO day/night). WMO weather codes are mapped to the scene's five
conditions the same way cityscape.ino did.
"""

from ui import scene

# Fallback sun times if a fetch never succeeds (6:00 / 18:00).
DEFAULT_SUNRISE_MIN = 6 * 60
DEFAULT_SUNSET_MIN = 18 * 60


def classify_wmo(code):
    """WMO weather code -> scene condition string."""
    if code in (95, 96, 99):
        return scene.STORM
    if code in (71, 73, 75, 77, 85, 86):
        return scene.SNOW
    if (51 <= code <= 67) or (80 <= code <= 82):
        return scene.RAIN
    if code in (2, 3, 45, 48):
        return scene.CLOUDY
    return scene.CLEAR  # 0, 1, or unrecognized


class FakeWeather:
    """Canned weather. With cycle=[...] it rotates conditions for the sim demo."""

    def __init__(self, temp_f=58, cond=scene.CLEAR, cycle=None,
                 sunrise_min=DEFAULT_SUNRISE_MIN, sunset_min=DEFAULT_SUNSET_MIN,
                 step_seconds=5):
        self._temp = temp_f
        self._cond = cond
        self._cycle = cycle
        self._sunrise = sunrise_min
        self._sunset = sunset_min
        self._step = step_seconds

    def get(self, now=0.0):
        cond = self._cond
        if self._cycle:
            cond = self._cycle[int(now / self._step) % len(self._cycle)]
        return {
            "temp_f": self._temp,
            "cond": cond,
            "sunrise_min": self._sunrise,
            "sunset_min": self._sunset,
        }
