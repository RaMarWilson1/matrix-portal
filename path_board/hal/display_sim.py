"""Laptop display backend: a Pygame window standing in for the LED panel."""

import displayio

from blinka_displayio_pygamedisplay import PyGameDisplay

BOARD = 64  # logical panel is 64x64; the app always draws in that space.


def make_display(scale=8, caption="PATH Board"):
    """A 64x64 board scaled up so it's visible on a laptop.

    PyGameDisplay renders one displayio pixel per window pixel, so the window
    is ``BOARD * scale`` on a side.  layout.py reads ``display.width`` back out
    to choose a matching Group scale, which keeps every zone constant in 64x64
    units regardless of backend.
    """
    displayio.release_displays()  # so a re-run doesn't hit "Too many displays"
    return PyGameDisplay(width=BOARD * scale, height=BOARD * scale, caption=caption)
