"""The app loop -- the one piece of code shared by device and sim.

``run(display, feeds)`` receives an already-built display and a Feeds bundle
(PATH + weather + clock) and imports neither backend, so the identical loop
drives the LED panel and the Pygame window.  It composes the cityscape scene,
the HUD (clock / temp / PATH countdown), and -- soon -- the street sprites.
"""

import gc
import time

from hal import poll_key, set_root_group, should_quit
from ui import character, layout, scene
from ui.hud import HudView
from ui.scene import SceneView

DEFAULT_POLL_SECONDS = 30
_PHASES = (scene.DAY, scene.TWILIGHT, scene.NIGHT)

# Sim keyboard: force a sprite state, cycle characters, or return to auto.
_KEY_STATES = {"i": "idle", "r": "run", "d": "dance"}
_KEY_AUTO = ("a", "space")
_KEY_NEXT = ("n", "right")   # next character
_KEY_PREV = ("p", "left")    # previous character


def run(display, feeds, debug=False, max_frames=None, poll_seconds=None,
        phase_cycle_seconds=None):
    """Drive the display forever (or ``max_frames`` passes for headless tests).

    phase_cycle_seconds forces day->twilight->night to rotate on a timer (sim
    demo); left None, the phase follows the real clock vs sunrise/sunset.
    """
    root = layout.build_root(display)
    scene_view = SceneView(debug=debug)
    character_view = character.load_view(debug=debug)
    hud_view = HudView()
    # z-order: scene behind, sprites on the street, HUD text on top.
    root.append(scene_view.group)
    root.append(character_view.group)
    root.append(hud_view.group)
    set_root_group(display, root)

    interval = DEFAULT_POLL_SECONDS if poll_seconds is None else poll_seconds
    last_poll = None
    soonest = None
    frame = 0
    while True:
        # Pygame needs this every pass or the close button is ignored; on real
        # hardware there's no window and should_quit() is always False.
        if should_quit(display):
            break
        _handle_key(poll_key(display), character_view, debug)

        now = time.monotonic()

        # PATH: poll on a timer, keep the soonest departure's minutes.
        if last_poll is None or (now - last_poll) >= interval:
            departures = _fetch(feeds.path, debug)
            soonest = departures[0].minutes if departures else None
            hud_view.set_path(soonest)
            last_poll = now

        # Weather + clock (cheap; sources cache their own network refreshes).
        wx = feeds.weather.get(now)
        hud_view.set_temp(wx["temp_f"])
        hh, mm = feeds.clock.hh_mm()
        hud_view.set_time(hh, mm)

        if phase_cycle_seconds:
            phase = _PHASES[int(now / phase_cycle_seconds) % len(_PHASES)]
        else:
            phase = scene.resolve_phase(
                feeds.clock.minutes_since_midnight(),
                wx["sunrise_min"], wx["sunset_min"],
            )
        scene_view.update(phase, wx["cond"], frame)
        character_view.update(soonest, now)

        display.refresh()
        frame += 1
        if max_frames is not None and frame >= max_frames:
            break
        time.sleep(0.02)


def _handle_key(key, character_view, debug):
    if not key:
        return
    if key in _KEY_STATES:
        character_view.force_state(_KEY_STATES[key])
    elif key in _KEY_AUTO:
        character_view.force_state(None)
    elif key in _KEY_NEXT:
        character_view.cycle(1)
    elif key in _KEY_PREV:
        character_view.cycle(-1)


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
