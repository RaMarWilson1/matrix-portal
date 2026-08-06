"""The app loop -- the one piece of code shared by device and sim.

``run(display, source)`` receives an already-built display and data source and
imports neither backend, so the identical loop drives the LED panel and the
Pygame window.
"""

import gc
import time

from hal import poll_key, set_root_group, should_quit
from ui import character, layout
from ui.departures import DeparturesView

DEFAULT_POLL_SECONDS = 30

# Sim keyboard -> forced sprite state (for eyeballing timing). "a"/space = auto.
_KEY_STATES = {"i": "idle", "r": "run", "d": "dance"}
_KEY_AUTO = ("a", "space")


def run(display, source, debug=False, max_frames=None, poll_seconds=None):
    """Drive the display forever (or ``max_frames`` passes for headless tests)."""
    root = layout.build_root(display)
    departures_view = DeparturesView()
    character_view = character.load_view(debug=debug)
    root.append(departures_view.group)
    root.append(character_view.group)
    set_root_group(display, root)

    interval = DEFAULT_POLL_SECONDS if poll_seconds is None else poll_seconds
    last_poll = None
    soonest = None
    frames = 0
    while True:
        # Pygame needs this every pass or the close button is ignored; on real
        # hardware there's no window and should_quit() is always False.
        if should_quit(display):
            break

        _handle_key(poll_key(display), character_view, debug)

        now = time.monotonic()
        if last_poll is None or (now - last_poll) >= interval:
            departures = _fetch(source, debug)
            departures_view.update(departures)
            soonest = departures[0].minutes if departures else None
            last_poll = now

        character_view.update(soonest, now)

        display.refresh()
        frames += 1
        if max_frames is not None and frames >= max_frames:
            break
        time.sleep(0.02)


def _handle_key(key, character_view, debug):
    if not key:
        return
    if key in _KEY_STATES:
        character_view.force_state(_KEY_STATES[key])
    elif key in _KEY_AUTO:
        character_view.force_state(None)
    if debug:
        print("key:", key)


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
