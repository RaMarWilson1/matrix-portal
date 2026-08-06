"""Laptop entrypoint: build a Pygame display + fake feeds, then run the app.

    python sim.py

Everything below run() is identical to what code.py does on hardware -- only
the display and the data feeds differ.
"""

from app import run
from data.clock import SystemClock
from data.fake import FakeSource
from data.feeds import Feeds
from data.weather import FakeWeather
from hal.display_sim import make_display
from ui import scene


def main():
    display = make_display(scale=8)
    feeds = Feeds(
        path=FakeSource(),
        weather=FakeWeather(temp_f=58, cond=scene.CLEAR),  # stable, clear
        clock=SystemClock(),  # real local time -> day/night follows the actual hour
    )
    # Calm and readable: real-time day/night (no forced cycling), PATH updates
    # every 10s. To preview all phases/weather instead, pass demo=True below.
    demo = False
    if demo:
        feeds.weather = FakeWeather(
            temp_f=58,
            cycle=[scene.CLEAR, scene.CLOUDY, scene.RAIN, scene.SNOW, scene.STORM],
            step_seconds=8,
        )
        run(display, feeds, debug=True, poll_seconds=5, phase_cycle_seconds=12)
    else:
        run(display, feeds, debug=True, poll_seconds=10)


if __name__ == "__main__":
    main()
