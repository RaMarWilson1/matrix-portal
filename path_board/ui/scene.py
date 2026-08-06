"""Cityscape scene, ported from cityscape/cityscape.ino to CircuitPython.

Black sky in every phase; a Manhattan skyline silhouette; day shows a weather
icon (sun/cloud/rain/snow/storm) + birds, night shows twinkling stars + a
crescent moon + lit windows, twilight shows a low sun + lit windows (no stars).

Built as layered displayio objects (skyline / windows / stars / icon), so most
frames only mutate a handful of pixels instead of repainting the whole board:
- skyline: 2-color bitmap, palette[1] swapped for day vs night (no repaint)
- windows: painted once, individual pixels toggled to flicker
- stars:   grayscale bitmap, per-star index nudged each frame to twinkle
- icon:    one small bitmap repainted only when phase/weather/anim changes
"""

import random

import displayio

from ui import layout

# Phases and weather conditions as plain strings (no enums on CircuitPython).
DAY = "day"
TWILIGHT = "twilight"
NIGHT = "night"

CLEAR = "clear"
CLOUDY = "cloudy"
RAIN = "rain"
SNOW = "snow"
STORM = "storm"

GROUND_Y = layout.BOARD_H - 1  # 63

TWILIGHT_MINS = 30  # dawn/dusk window each side of sunrise/sunset


def resolve_phase(now_min, sunrise_min, sunset_min):
    """day/twilight/night from minutes-since-midnight + sun times (AUTO mode)."""
    dawn_end = sunrise_min + TWILIGHT_MINS
    dusk_start = sunset_min - TWILIGHT_MINS
    if sunrise_min <= now_min < dawn_end:
        return TWILIGHT
    if dusk_start <= now_min < sunset_min:
        return TWILIGHT
    if dawn_end <= now_min < dusk_start:
        return DAY
    return NIGHT

# Per-column building top (y where each column's building starts). Straight
# from cityscape.ino; min 43 (tallest) .. max 53 (shortest).
BUILDING_TOP = (
    49, 49, 49, 53, 47, 47, 51, 51, 51, 45, 45, 49, 43, 43, 43, 47,
    47, 53, 53, 45, 45, 45, 51, 49, 49, 43, 43, 47, 47, 47, 53, 53,
    45, 45, 49, 49, 49, 43, 43, 51, 51, 51, 47, 47, 53, 45, 45, 45,
    49, 49, 43, 43, 51, 51, 51, 47, 47, 53, 53, 45, 45, 49, 49, 49,
)

BUILDING_NIGHT = 0x121219
BUILDING_DAY = 0x50505F
MOON = 0xFFF8C8
WINDOW_GOLD = 0xDCB43C
WINDOW_AMBER = 0xC8781E

# Stars live in the top strip only (2px above the tallest building at y=43).
SKY_MAX_Y = 40
NUM_STARS = 40
STAR_COLS = 8
STAR_ROWS = 5
STAR_LEVELS = 8  # gray ramp resolution for the twinkle

# Weather/celestial icon sits centered at board (52, 8); its bitmap covers a
# region big enough for the sun's rays and the rain/snow streaks below.
ICON_X = 42
ICON_Y = 0
ICON_W = 20
ICON_H = 24
_ICX = 52 - ICON_X  # 10  -> icon-local center x
_ICY = 8 - ICON_Y   # 8   -> icon-local center y

# Icon palette indices.
(IC_BG, IC_SUN_CORE, IC_SUN_RAY, IC_MOON, IC_TW_CORE, IC_TW_GLOW, IC_CLOUD,
 IC_RAIN_CLOUD, IC_DROP, IC_SNOW_CLOUD, IC_FLAKE, IC_STORM_CLOUD, IC_BOLT) = range(13)

_ICON_COLORS = {
    IC_SUN_CORE: 0xFFDC00, IC_SUN_RAY: 0xFFA000, IC_MOON: MOON,
    IC_TW_CORE: 0xFF8228, IC_TW_GLOW: 0xFF501E, IC_CLOUD: 0xBEC0C8,
    IC_RAIN_CLOUD: 0x6E6E7A, IC_DROP: 0x5AA0FF, IC_SNOW_CLOUD: 0xAAACB4,
    IC_FLAKE: 0xE6EBF5, IC_STORM_CLOUD: 0x4B4B55, IC_BOLT: 0xFFFFB4,
}


# --- tiny raster helpers (write palette indices into a Bitmap) --------------
def _pixel(bmp, x, y, v):
    if 0 <= x < bmp.width and 0 <= y < bmp.height:
        bmp[x, y] = v


def _fill_rect(bmp, x, y, w, h, v):
    for yy in range(y, y + h):
        if 0 <= yy < bmp.height:
            for xx in range(x, x + w):
                if 0 <= xx < bmp.width:
                    bmp[xx, yy] = v


def _fill_circle(bmp, cx, cy, r, v):
    rr = r * r
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= rr:
                _pixel(bmp, cx + dx, cy + dy, v)


def _hline(bmp, x, y, w, v):
    for xx in range(x, x + w):
        _pixel(bmp, xx, y, v)


def _in_text_zone(x, y):
    """Rough HUD block (top-left) so stars/icons don't land on the text."""
    if y > 36:
        return False
    return x <= (34 if y <= 12 else 20)


class SceneView:
    def __init__(self, debug=False):
        self.group = displayio.Group()
        self._debug = debug
        self._phase = None
        self._weather = CLEAR
        self._icon_key = None  # (phase, weather) currently painted, static part

        self._build_skyline()
        self._build_windows()
        self._build_stars()
        self._build_icon()

    # -- construction ------------------------------------------------------
    def _build_skyline(self):
        bmp = displayio.Bitmap(layout.BOARD_W, layout.BOARD_H, 2)
        for x in range(layout.BOARD_W):
            for y in range(BUILDING_TOP[x], GROUND_Y + 1):
                bmp[x, y] = 1
        pal = displayio.Palette(2)
        pal.make_transparent(0)
        pal[1] = BUILDING_NIGHT
        self._skyline_palette = pal
        self.group.append(displayio.TileGrid(bmp, pixel_shader=pal))

    def _build_windows(self):
        bmp = displayio.Bitmap(layout.BOARD_W, layout.BOARD_H, 3)
        pal = displayio.Palette(3)
        pal.make_transparent(0)
        pal[1] = WINDOW_GOLD
        pal[2] = WINDOW_AMBER
        rng = random.Random(4242) if hasattr(random, "Random") else random
        if rng is random:
            random.seed(4242)
        self._windows = []  # (x, y, color_index)
        placed = 0
        attempts = 0
        while placed < 100 and attempts < 4000:
            attempts += 1
            x = rng.randint(0, layout.BOARD_W - 1)
            top = BUILDING_TOP[x]
            if top + 1 > GROUND_Y - 1:
                continue
            y = rng.randint(top + 1, GROUND_Y - 1)
            ci = 1 + (y & 1)
            if rng.randint(0, 3) != 0:  # ~75% start lit
                bmp[x, y] = ci
            self._windows.append((x, y, ci))
            placed += 1
        self._window_bitmap = bmp
        self._window_tile = displayio.TileGrid(bmp, pixel_shader=pal)
        self.group.append(self._window_tile)

    def _build_stars(self):
        bmp = displayio.Bitmap(layout.BOARD_W, SKY_MAX_Y + 1, STAR_LEVELS + 1)
        pal = displayio.Palette(STAR_LEVELS + 1)
        pal.make_transparent(0)
        for i in range(1, STAR_LEVELS + 1):
            g = int(30 + (225 * (i - 1)) / (STAR_LEVELS - 1))
            pal[i] = (g << 16) | (g << 8) | g
        rng = random.Random(99) if hasattr(random, "Random") else random
        if rng is random:
            random.seed(99)
        self._stars = []  # [x, y, level, target, speed]
        cell_w = layout.BOARD_W // STAR_COLS
        cell_h = (SKY_MAX_Y + 1) // STAR_ROWS
        for row in range(STAR_ROWS):
            for col in range(STAR_COLS):
                if len(self._stars) >= NUM_STARS:
                    break
                sx = col * cell_w + rng.randint(0, cell_w - 1)
                sy = row * cell_h + rng.randint(0, cell_h - 1)
                tries = 0
                while _in_text_zone(sx, sy) and tries < 12:
                    sx = rng.randint(0, layout.BOARD_W - 1)
                    sy = rng.randint(0, SKY_MAX_Y)
                    tries += 1
                level = rng.randint(1, STAR_LEVELS)
                self._stars.append([sx, sy, level, rng.randint(1, STAR_LEVELS),
                                    rng.randint(1, 2)])
        self._star_bitmap = bmp
        self._star_tile = displayio.TileGrid(bmp, pixel_shader=pal)
        self.group.append(self._star_tile)

    def _build_icon(self):
        bmp = displayio.Bitmap(ICON_W, ICON_H, len(_ICON_COLORS) + 1)
        pal = displayio.Palette(len(_ICON_COLORS) + 1)
        pal.make_transparent(IC_BG)
        for idx, color in _ICON_COLORS.items():
            pal[idx] = color
        self._icon_bitmap = bmp
        self.group.append(displayio.TileGrid(bmp, pixel_shader=pal, x=ICON_X, y=ICON_Y))

    # -- per-frame update --------------------------------------------------
    def update(self, phase, weather, frame):
        if phase != self._phase:
            self._apply_phase(phase)
            self._phase = phase
        self._weather = weather

        if phase == NIGHT:
            self._twinkle()
        self._flicker(frame, phase)
        self._render_icon(phase, weather, frame)

    def _apply_phase(self, phase):
        day = phase == DAY
        self._skyline_palette[1] = BUILDING_DAY if day else BUILDING_NIGHT
        self._window_tile.hidden = day          # windows in night + twilight only
        self._star_tile.hidden = phase != NIGHT  # stars at night only

    def _twinkle(self):
        bmp = self._star_bitmap
        for s in self._stars:
            x, y, level, target, speed = s
            if level < target:
                level = min(level + speed, target)
            elif level > target:
                level = max(level - speed, target)
            else:
                target = STAR_LEVELS if target <= 1 else 1
            s[2] = level
            s[3] = target
            bmp[x, y] = level

    def _flicker(self, frame, phase):
        if phase == DAY or not self._windows:
            return
        if frame % 60 == 0:
            x, y, ci = self._windows[(frame // 60) % len(self._windows)]
            self._window_bitmap[x, y] = 0 if self._window_bitmap[x, y] else ci

    # -- weather / celestial icon -----------------------------------------
    def _render_icon(self, phase, weather, frame):
        animated = phase == DAY and weather in (RAIN, SNOW, STORM)
        key = (phase, weather)
        if key == self._icon_key and not animated:
            return  # static icon already painted
        self._icon_key = key

        bmp = self._icon_bitmap
        _fill_rect(bmp, 0, 0, ICON_W, ICON_H, IC_BG)
        if phase == NIGHT:
            self._draw_moon(bmp)
        elif phase == TWILIGHT:
            self._draw_twilight_sun(bmp)
        elif weather == CLOUDY:
            self._draw_cloud(bmp, IC_CLOUD)
        elif weather == RAIN:
            self._draw_cloud(bmp, IC_RAIN_CLOUD)
            self._draw_streaks(bmp, IC_DROP, frame, 2)
        elif weather == SNOW:
            self._draw_cloud(bmp, IC_SNOW_CLOUD)
            self._draw_streaks(bmp, IC_FLAKE, frame, 6)
        elif weather == STORM:
            self._draw_cloud(bmp, IC_STORM_CLOUD)
            if (frame % 90) < 4:
                self._draw_bolt(bmp)
        else:
            self._draw_sun(bmp)

    def _draw_sun(self, bmp):
        _fill_circle(bmp, _ICX, _ICY, 3, IC_SUN_CORE)
        dx = (0, 0, 0, 0, 7, -7, 7, -7, 5, -5, 5, -5, 6, 6, -6, -6)
        dy = (-7, -8, 7, 8, 0, 0, 0, 0, -5, -5, 5, 5, -6, 6, -6, 6)
        for i in range(16):
            _pixel(bmp, _ICX + dx[i], _ICY + dy[i], IC_SUN_RAY)

    def _draw_twilight_sun(self, bmp):
        _fill_circle(bmp, _ICX, _ICY, 4, IC_TW_CORE)
        _fill_rect(bmp, _ICX - 5, _ICY + 1, 11, 5, IC_BG)  # clip lower half
        _hline(bmp, _ICX - 6, _ICY + 1, 13, IC_TW_GLOW)    # horizon
        _hline(bmp, _ICX - 3, _ICY + 3, 7, IC_TW_GLOW)
        _hline(bmp, _ICX - 1, _ICY + 5, 3, IC_TW_GLOW)

    def _draw_moon(self, bmp):
        _fill_circle(bmp, _ICX, _ICY, 3, IC_MOON)
        _fill_circle(bmp, _ICX - 2, _ICY - 1, 2, IC_BG)  # crescent cut

    def _draw_cloud(self, bmp, color):
        _fill_circle(bmp, _ICX - 5, _ICY + 1, 2, color)
        _fill_circle(bmp, _ICX - 2, _ICY - 1, 3, color)
        _fill_circle(bmp, _ICX + 1, _ICY - 2, 3, color)
        _fill_circle(bmp, _ICX + 4, _ICY, 2, color)
        _fill_circle(bmp, _ICX + 6, _ICY + 1, 1, color)
        _fill_rect(bmp, _ICX - 7, _ICY, 15, 4, color)

    def _draw_streaks(self, bmp, color, frame, divisor):
        for i, sx in enumerate((-5, -1, 3, 6)):
            y = _ICY + 5 + ((frame // divisor + i * 3) % 8)
            _pixel(bmp, _ICX + sx, y, color)

    def _draw_bolt(self, bmp):
        for (x, y) in ((_ICX, _ICY + 4), (_ICX, _ICY + 5), (_ICX + 1, _ICY + 6),
                       (_ICX, _ICY + 7), (_ICX, _ICY + 8), (_ICX - 1, _ICY + 9)):
            _pixel(bmp, x, y, IC_BOLT)
