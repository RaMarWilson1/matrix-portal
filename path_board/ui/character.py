"""Street sprite animator -- art-agnostic characters that walk the cityscape.

Sheets are indexed-color BMPs loaded once with adafruit_imageload and drawn
through one TileGrid per character; animation just assigns grid[0]=frame_index
(no per-frame reload).  Characters are bottom-aligned to the street and stroll
across it; the PATH urgency state sets their gait -- idle strolls, run hurries,
dance stops and celebrates (a train is pulling in).  When one walks off the
right edge the next character enters from the left.

Loader prefers sprites/ then sprites_example/, and degrades to a plain block on
any missing or malformed art (SPEC "Sprites").
"""

import json

import displayio

try:
    import adafruit_imageload
except ImportError:  # off-board and package absent -- degrade, don't crash
    adafruit_imageload = None

from ui import layout

_DIRS = ("sprites", "sprites_example")
_MANIFEST = "sprites.json"

STATES = ("idle", "run", "dance")

# Walk speed (board px per frame) by state. dance = stop and celebrate.
_SPEED = {"idle": 0.12, "run": 0.4, "dance": 0.0}


def state_for_minutes(minutes):
    """Soonest-departure minutes -> sprite state (single source of truth).

    dance when arriving (0-1), run when it's time to move (2-5), else idle.
    Shares thresholds with ui.hud.path_color so mood and number color agree.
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
    states = {}
    for name, spec in raw.items():
        frames = tuple(spec.get("frames", [0])) or (0,)
        states[name] = (frames, int(spec.get("ms", 300)), bool(spec.get("loop", True)))
    if "idle" not in states:
        states["idle"] = ((0,), 500, True)
    return states


class Character:
    def __init__(self, name, tilegrid, states, frame_w, frame_h):
        self.name = name
        self.tilegrid = tilegrid
        self.frame_w = frame_w
        self.frame_h = frame_h
        self._states = states
        self._state = None
        self._frame_i = 0
        self._last_advance = None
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
        self.tilegrid[0] = frames[self._frame_i]

    def animate(self, now):
        frames, ms, loop = self._states[self._state]
        if len(frames) <= 1:
            return
        if self._last_advance is None:
            self._last_advance = now
            return
        if (now - self._last_advance) * 1000.0 >= ms:
            self._last_advance = now
            self._frame_i += 1
            if self._frame_i >= len(frames):
                self._frame_i = 0 if loop else len(frames) - 1
            self._apply_frame()


class CharacterView:
    """One character on the street at a time; the next enters as one exits."""

    def __init__(self, characters, debug=False):
        self.group = displayio.Group()
        self._debug = debug
        self._characters = characters
        self._i = 0
        self._forced_state = None

        first = characters[0]
        self._x = float(-first.frame_w)  # start just off the left edge
        first.tilegrid.x = int(self._x)
        first.tilegrid.y = layout.BOARD_H - first.frame_h
        self._slot = len(self.group)
        self.group.append(first.tilegrid)

    def force_state(self, state):
        self._forced_state = state
        _log(self._debug, "forced state ->", state)

    def cycle(self, delta=1):
        """Jump to the next/previous character, centered so it shows at once."""
        self._i = (self._i + delta) % len(self._characters)
        character = self._characters[self._i]
        self._x = float((layout.BOARD_W - character.frame_w) // 2)
        self.group[self._slot] = character.tilegrid
        character.tilegrid.x = int(self._x)
        character.tilegrid.y = layout.BOARD_H - character.frame_h
        _log(self._debug, "cycled to", character.name)

    def update(self, minutes, now):
        character = self._characters[self._i]
        state = self._forced_state or state_for_minutes(minutes)
        character.set_state(state)
        character.animate(now)

        self._x += _SPEED.get(state, 0.12)
        if self._x > layout.BOARD_W:  # walked off the right -> next enters left
            self._i = (self._i + 1) % len(self._characters)
            character = self._characters[self._i]
            self._x = float(-character.frame_w)
            self.group[self._slot] = character.tilegrid
            _log(self._debug, "next up:", character.name)
        character.tilegrid.x = int(self._x)
        character.tilegrid.y = layout.BOARD_H - character.frame_h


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

    frame_w = int(entry.get("frame_w", 16))
    frame_h = int(entry.get("frame_h", 16))
    tilegrid = displayio.TileGrid(
        bitmap, pixel_shader=sprite_palette,
        tile_width=frame_w, tile_height=frame_h, default_tile=0,
    )
    states = _parse_states(entry.get("states", {}))
    return Character(entry.get("name", "?"), tilegrid, states, frame_w, frame_h)


def _fallback_character():
    frame = 16
    bitmap = displayio.Bitmap(frame, frame, 1)
    block = displayio.Palette(1)
    block[0] = 0x2288FF
    tilegrid = displayio.TileGrid(bitmap, pixel_shader=block)
    return Character("fallback", tilegrid, {"idle": ((0,), 500, True)}, frame, frame)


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
        if isinstance(data, list):
            return data
        if "characters" in data:
            return data["characters"]
        return [data]
    _log(debug, "no manifest found in", _DIRS)
    return []


def load_view(debug=False):
    if adafruit_imageload is None:
        _log(debug, "adafruit_imageload unavailable; using fallback block")
        return CharacterView([_fallback_character()], debug=debug)
    characters = []
    for entry in _load_manifest(debug):
        character = _build_character(entry, debug)
        if character is not None:
            characters.append(character)
    if not characters:
        characters = [_fallback_character()]
    return CharacterView(characters, debug=debug)
