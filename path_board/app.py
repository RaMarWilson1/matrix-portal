"""The app loop -- the one piece of code shared by device and sim.

``run(display, source)`` receives an already-built display and data source and
imports neither backend, so the identical loop drives the LED panel and the
Pygame window.
"""

import gc
import time

from hal import set_root_group, should_quit
from ui import layout
from ui.departures import DeparturesView

DEFAULT_POLL_SECONDS = 30


def run(display, source, debug=False, max_frames=None, poll_seconds=None):
    """Drive the display forever (or ``max_frames`` passes for headless tests)."""
    root = layout.build_root(display)
    departures_view = DeparturesView()
    root.append(departures_view.group)
    set_root_group(display, root)

    interval = DEFAULT_POLL_SECONDS if poll_seconds is None else poll_seconds
    last_poll = None
    frames = 0
    while True:
        # Pygame needs this every pass or the close button is ignored; on real
        # hardware there's no window and should_quit() is always False.
        if should_quit(display):
            break

        now = time.monotonic()
        if last_poll is None or (now - last_poll) >= interval:
            departures_view.update(_fetch(source, debug))
            last_poll = now

        display.refresh()
        frames += 1
        if max_frames is not None and frames >= max_frames:
            break
        time.sleep(0.02)


def _fetch(source, debug):
    """Fetch departures without ever hard-failing (SPEC constraint #5).

    Frees the fetch's working memory before returning and, in debug mode, logs
    free RAM so memory regressions show up on-device (SPEC memory rule).
    """
    try:
        departures = source.get_departures()
    except Exception as err:  # noqa: BLE001 -- board must survive any failure
        if debug:
            print("fetch failed:", err)
        departures = []
    gc.collect()
    if debug:
        mem_free = getattr(gc, "mem_free", None)
        if mem_free:  # CircuitPython only; CPython's gc has no mem_free
            print("mem_free:", mem_free())
    return departures
