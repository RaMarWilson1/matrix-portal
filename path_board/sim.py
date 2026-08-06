"""Laptop entrypoint: build a Pygame display + fake source, then run the app.

    python sim.py

Everything below run() is identical to what code.py does on hardware -- only
the display and the data source differ.
"""

from app import run
from data.fake import FakeSource
from hal.display_sim import make_display


def main():
    display = make_display(scale=8)
    source = FakeSource()
    # Poll fast so the fake script visibly rotates (live uses 30s on-device).
    run(display, source, debug=True, poll_seconds=3)


if __name__ == "__main__":
    main()
