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
    run(display, source, debug=True)


if __name__ == "__main__":
    main()
