"""Zone geometry for the 64x64 board, and the scaled root Group builder.

Every coordinate the renderers use lives here as a named constant -- no magic
numbers in departures.py / character.py.  All values are in *board* pixels
(0..63); the root Group's scale makes them fill whatever display we're given.
"""

import displayio

BOARD_W = 64
BOARD_H = 64

# --- Departures zone: rows 0..23 ------------------------------------------
DEPARTURES_TOP = 0
DEPARTURES_BOTTOM = 24          # exclusive
DEPARTURES_H = DEPARTURES_BOTTOM - DEPARTURES_TOP  # 24

# terminalio.FONT is a 6x12 cell, so two rows stack exactly into 24px.
ROW_H = 12
ROW0_Y = DEPARTURES_TOP          # 0
ROW1_Y = DEPARTURES_TOP + ROW_H  # 12

# --- Character zone: rows 24..63 (40px tall) ------------------------------
CHARACTER_TOP = DEPARTURES_BOTTOM        # 24
CHARACTER_BOTTOM = BOARD_H               # 64
CHARACTER_H = CHARACTER_BOTTOM - CHARACTER_TOP  # 40

# Sprite is 32x32, centered horizontally, bottom-aligned above a bit of floor.
SPRITE_W = 32
SPRITE_H = 32
FLOOR_H = 3
SPRITE_X = (BOARD_W - SPRITE_W) // 2               # 16
SPRITE_Y = CHARACTER_BOTTOM - FLOOR_H - SPRITE_H   # 29
FLOOR_Y = CHARACTER_BOTTOM - FLOOR_H               # 61


def scale_for(display):
    """Integer Group scale mapping the 64x64 board onto this display.

    Device panel is 64 wide -> scale 1.  An 8x sim window is 512 wide -> 8.
    """
    return max(1, display.width // BOARD_W)


def build_root(display):
    """An empty root Group at the right scale; zone groups append into it."""
    return displayio.Group(scale=scale_for(display))
