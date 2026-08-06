"""Top-left HUD: 24h clock, temperature, and the PATH countdown.

Ports the cityscape.ino text block, with the Manhattan-bound M-train number
replaced by the next PATH departure -- a single minutes number, colored by
urgency with the SAME thresholds the sprite state machine uses, so the number's
color and the character's mood always agree:
    red   <= 1 min   (dance -- it's arriving)
    yellow 2..5 min  (run   -- time to move)
    green >= 6 min    (idle  -- relax)
"""

import displayio
import terminalio
import vectorio
from adafruit_display_text import label

from ui import layout

CLOCK_GOLD = 0xDCB43C
NEUTRAL = 0x8CC8FF  # unknown temp / no PATH data

# terminalio.FONT is a 6x12 cell; stack three rows down the left edge.
_CLOCK_Y = 1
_TEMP_Y = 13
_PATH_Y = 25
_LEFT_X = 2


def temp_color(f):
    if f < 50:
        return 0x2846E6   # deep blue
    if f < 65:
        return 0x78C8FF   # light blue
    if f < 75:
        return 0xFFDC3C   # yellow
    if f < 85:
        return 0xFF8C1E   # orange
    return 0xFF3C28       # red


def path_color(mins):
    if mins is None:
        return NEUTRAL
    if mins <= 1:
        return 0xFF3C28   # red  -> dance
    if mins <= 5:
        return 0xFFC83C   # yellow -> run
    return 0x50DC64       # green -> idle


class HudView:
    def __init__(self):
        self.group = displayio.Group()

        self._clock = self._label(CLOCK_GOLD, _CLOCK_Y)
        self._clock.text = "--:--"

        self._temp = self._label(NEUTRAL, _TEMP_Y)
        self._temp.text = "--"

        # Degree mark: a 2x2 square just past the temperature digits.
        self._deg_palette = displayio.Palette(1)
        self._deg_palette[0] = NEUTRAL
        self._deg = vectorio.Rectangle(
            pixel_shader=self._deg_palette, width=2, height=2, x=0, y=_TEMP_Y + 1
        )
        self.group.append(self._deg)
        self._position_degree()

        self._build_train_icon()
        self._path = self._label(NEUTRAL, _PATH_Y)
        self._path.anchored_position = (11, _PATH_Y)  # room for the train icon
        self._path.text = "--"

        # Remember last values so per-frame calls don't reflow labels needlessly.
        self._last_hhmm = None
        self._last_temp = "?"
        self._last_path = "?"

    def _label(self, color, y):
        lbl = label.Label(terminalio.FONT, text="", color=color)
        lbl.anchor_point = (0.0, 0.0)
        lbl.anchored_position = (_LEFT_X, y)
        self.group.append(lbl)
        return lbl

    def _build_train_icon(self):
        # A tiny 8x5 subway car so the PATH minutes read as "next train".
        rows = (
            " BBBBBB ",
            "BBBBBBBB",
            "BWWBBWWB",
            "BBBBBBBB",
            " D    D ",
        )
        bmp = displayio.Bitmap(8, 5, 4)
        pal = displayio.Palette(4)
        pal.make_transparent(0)
        pal[1] = 0x8890A0  # car body (neutral steel, so the colored number pops)
        pal[2] = 0xC8D8EC  # windows
        pal[3] = 0x20202A  # wheels
        code = {"B": 1, "W": 2, "D": 3}
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in code:
                    bmp[x, y] = code[ch]
        self.group.append(displayio.TileGrid(bmp, pixel_shader=pal, x=1, y=_PATH_Y + 4))

    def _position_degree(self):
        # 6px per glyph; sit the square one pixel past the last digit.
        self._deg.x = _LEFT_X + len(self._temp.text) * 6

    # -- setters (safe to call every frame; they no-op when unchanged) -----
    def set_time(self, hh, mm):
        if (hh, mm) == self._last_hhmm:
            return
        self._last_hhmm = (hh, mm)
        # 12-hour clock with a trailing a/p (not military time).
        h12 = hh % 12 or 12
        suffix = "a" if hh < 12 else "p"
        self._clock.text = "%d:%02d%s" % (h12, mm, suffix)

    def set_temp(self, temp_f):
        text = "--" if temp_f is None else "%d" % int(round(temp_f))
        if text == self._last_temp:
            return
        self._last_temp = text
        color = NEUTRAL if temp_f is None else temp_color(temp_f)
        self._temp.text = text
        self._temp.color = color
        self._deg_palette[0] = color
        self._position_degree()

    def set_path(self, mins):
        text = "--" if mins is None else "%d" % min(mins, 99)
        if text == self._last_path:
            return
        self._last_path = text
        self._path.text = text
        self._path.color = path_color(mins)
