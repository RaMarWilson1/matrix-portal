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
        # Rotate weather so the demo shows every icon.
        weather=FakeWeather(
            temp_f=58,
            cycle=[scene.CLEAR, scene.CLOUDY, scene.RAIN, scene.SNOW, scene.STORM],
            step_seconds=5,
        ),
        clock=SystemClock(),  # real local time
    )
    # Poll fast so the fake PATH script rotates; cycle day/twilight/night so all
    # scene phases are visible without waiting for real sunrise/sunset.
    run(display, feeds, debug=True, poll_seconds=3, phase_cycle_seconds=6)


if __name__ == "__main__":
    main()
