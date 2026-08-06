"""The app loop -- the one piece of code shared by device and sim.

``run(display, source)`` receives an already-built display and data source and
imports neither backend, so the identical loop drives the LED panel and the
Pygame window.

Phase 1 only proves the harness: it fills the board green and quits cleanly.
Later phases replace the body with the real layout, data, and sprite engine.
"""

import time

import displayio

from hal import set_root_group, should_quit

BOARD = 64


def run(display, source, debug=False, max_frames=None):
    """Drive the display forever (or ``max_frames`` passes for headless tests)."""
    scale = max(1, display.width // BOARD)

    root = displayio.Group(scale=scale)
    bitmap = displayio.Bitmap(BOARD, BOARD, 1)
    palette = displayio.Palette(1)
    palette[0] = 0x00AA00  # green
    root.append(displayio.TileGrid(bitmap, pixel_shader=palette))
    set_root_group(display, root)

    frames = 0
    while True:
        # Pygame needs this every pass or the close button is ignored; on real
        # hardware there's no window and should_quit() is always False.
        if should_quit(display):
            break
        display.refresh()
        frames += 1
        if max_frames is not None and frames >= max_frames:
            break
        time.sleep(0.02)
