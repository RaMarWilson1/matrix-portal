"""Bottom-zone sprite animator -- art-agnostic state machine.

Sheets are indexed-color BMPs loaded once with adafruit_imageload and drawn
through a single TileGrid; animation just assigns ``grid[0] = frame_index``, so
the bitmap is never reloaded per frame.  The loader prefers ``sprites/`` and
falls back to ``sprites_example/``; a missing or malformed sheet logs and falls
back rather than crashing (SPEC "Sprites").
"""

import json

import displayio

try:
    import adafruit_imageload
except ImportError:  # off-board and package absent -- degrade, don't crash
    adafruit_imageload = None

try:
    import vectorio

    _HAVE_VECTORIO = True
except ImportError:
    _HAVE_VECTORIO = False

from ui import layout, palette

# Search order for both the manifest and each sheet.
_DIRS = ("sprites", "sprites_example")
_MANIFEST = "sprites.json"

STATES = ("idle", "run", "dance")


def state_for_minutes(minutes):
    """Map the soonest departure's minutes to a sprite state.

    dance when it's arriving (0-1), run when it's time to move (2-5), else idle.
    This is the single place the thresholds live -- change them here without
    touching the animator (SPEC "Trigger rules").
    """
    if minutes is None:
        return "idle"
    if minutes <= 1:
        return "dance"
    if minutes <= 5:
        return "run"
    return "idle"


def _log(debug, *parts):
    if debug:
        print("[character]", *(str(p) for p in parts))


def _resolve(name):
    """First existing path for ``name`` across the search dirs, or None."""
    for d in _DIRS:
        path = d + "/" + name
        try:
            handle = open(path, "rb")
            handle.close()
            return path
        except OSError:
            continue
    return None


def _parse_states(raw):
    """{"idle": {"frames":[0,1],"ms":450,"loop":true}} -> {"idle": ((0,1),450,True)}."""
    states = {}
    for name, spec in raw.items():
        frames = tuple(spec.get("frames", [0])) or (0,)
        ms = int(spec.get("ms", 300))
        loop = bool(spec.get("loop", True))
        states[name] = (frames, ms, loop)
    if "idle" not in states:  # every character must at least idle
        states["idle"] = ((0,), 500, True)
    return states


class Character:
    """One loaded character: a positioned TileGrid plus its state timings."""

    def __init__(self, name, tilegrid, states):
        self.name = name
        self.tilegrid = tilegrid
        self._states = states
        self._state = None
        self._frame_i = 0
        self._last_advance = None  # set to `now` on first animate (clock is absolute)
        self.set_state("idle")

    def set_state(self, state):
        if state == self._state:
            return
        if state not in self._states:
            state = "idle"
        self._state = state
        self._frame_i = 0
        self._apply_frame()

    def _apply_frame(self):
        frames = self._states[self._state][0]
        self.tilegrid[0] = frames[self._frame_i]  # animate by index, no reload

    def animate(self, now):
        frames, ms, loop = self._states[self._state]
        if len(frames) <= 1:
            return
        if self._last_advance is None:  # first frame: baseline the clock
            self._last_advance = now
            return
        if (now - self._last_advance) * 1000.0 >= ms:
            self._last_advance = now
            self._frame_i += 1
            if self._frame_i >= len(frames):
                self._frame_i = 0 if loop else len(frames) - 1
            self._apply_frame()


class CharacterView:
    """Owns the character-zone Group: floor + the active character's sprite.

    Cycles through the loaded characters on a timer, drives their state from the
    departure minutes, and supports a forced state (sim keypress) for eyeballing.
    """

    def __init__(self, characters, cycle_ms=12000, debug=False):
        self.group = displayio.Group()
        self._debug = debug
        self._add_floor()

        self._characters = characters
        self._i = 0
        self._cycle_ms = cycle_ms
        self._last_cycle = None  # set to `now` on first update (clock is absolute)
        self._forced_state = None

        # The active sprite occupies a fixed slot in the group so cycling is a
        # single in-place swap (no group teardown).
        self._slot = len(self.group)
        self.group.append(characters[0].tilegrid)

    def _add_floor(self):
        if _HAVE_VECTORIO:
            floor_palette = displayio.Palette(1)
            floor_palette[0] = palette.FLOOR
            self.group.append(
                vectorio.Rectangle(
                    pixel_shader=floor_palette,
                    width=layout.BOARD_W,
                    height=layout.FLOOR_H,
                    x=0,
                    y=layout.FLOOR_Y,
                )
            )
        else:  # fallback: a 1-row bitmap stretched via a wide TileGrid
            bitmap = displayio.Bitmap(layout.BOARD_W, layout.FLOOR_H, 1)
            floor_palette = displayio.Palette(1)
            floor_palette[0] = palette.FLOOR
            self.group.append(
                displayio.TileGrid(bitmap, pixel_shader=floor_palette, y=layout.FLOOR_Y)
            )

    def force_state(self, state):
        """Override the data-driven state (sim only). None clears back to auto."""
        self._forced_state = state
        if self._debug:
            _log(True, "forced state ->", state)

    def update(self, minutes, now):
        if len(self._characters) > 1:
            if self._last_cycle is None:
                self._last_cycle = now  # baseline; first cycle is cycle_ms later
            elif (now - self._last_cycle) * 1000.0 >= self._cycle_ms:
                self._last_cycle = now
                self._i = (self._i + 1) % len(self._characters)
                self.group[self._slot] = self._characters[self._i].tilegrid
                _log(self._debug, "cycled to", self._characters[self._i].name)

        character = self._characters[self._i]
        character.set_state(self._forced_state or state_for_minutes(minutes))
        character.animate(now)


def _build_character(entry, debug):
    sheet = entry.get("sheet", "")
    path = _resolve(sheet)
    if path is None:
        _log(debug, "sheet not found:", sheet)
        return None
    try:
        bitmap, sprite_palette = adafruit_imageload.load(
            path, bitmap=displayio.Bitmap, palette=displayio.Palette
        )
    except Exception as err:  # noqa: BLE001 -- malformed art must not crash the board
        _log(debug, "load failed:", sheet, err)
        return None

    try:
        sprite_palette.make_transparent(0)  # index 0 is the background
    except (AttributeError, ValueError):
        pass

    frame_w = int(entry.get("frame_w", layout.SPRITE_W))
    frame_h = int(entry.get("frame_h", layout.SPRITE_H))
    tilegrid = displayio.TileGrid(
        bitmap,
        pixel_shader=sprite_palette,
        tile_width=frame_w,
        tile_height=frame_h,
        default_tile=0,
        x=layout.SPRITE_X,
        y=layout.SPRITE_Y,
    )
    return Character(entry.get("name", "?"), tilegrid, _parse_states(entry.get("states", {})))


def _fallback_character():
    """A plain 32x32 block so the zone still shows something if all art fails."""
    bitmap = displayio.Bitmap(layout.SPRITE_W, layout.SPRITE_H, 1)
    block_palette = displayio.Palette(1)
    block_palette[0] = palette.IDLE
    tilegrid = displayio.TileGrid(
        bitmap, pixel_shader=block_palette, x=layout.SPRITE_X, y=layout.SPRITE_Y
    )
    return Character("fallback", tilegrid, {"idle": ((0,), 500, True)})


def _load_manifest(debug):
    for d in _DIRS:
        path = d + "/" + _MANIFEST
        try:
            with open(path) as handle:
                data = json.load(handle)
        except OSError:
            continue
        except ValueError as err:
            _log(debug, "bad manifest json:", path, err)
            continue
        # Accept a bare list, a {"characters": [...]} wrapper, or a single entry.
        if isinstance(data, list):
            return data, 12000
        if "characters" in data:
            return data["characters"], int(data.get("cycle_ms", 12000))
        return [data], 12000
    _log(debug, "no manifest found in", _DIRS)
    return [], 12000


def load_view(debug=False):
    """Build the CharacterView, degrading gracefully at every step."""
    if adafruit_imageload is None:
        _log(debug, "adafruit_imageload unavailable; using fallback block")
        return CharacterView([_fallback_character()], debug=debug)

    entries, cycle_ms = _load_manifest(debug)
    characters = []
    for entry in entries:
        character = _build_character(entry, debug)
        if character is not None:
            characters.append(character)
    if not characters:
        characters = [_fallback_character()]
    return CharacterView(characters, cycle_ms=cycle_ms, debug=debug)
