"""Shared colors, defined once so device and sim match. 0xRRGGBB."""

BLACK = 0x000000
WHITE = 0xFFFFFF
DIM = 0x666666       # stale departures text (palette swap, not a rebuild)

# Character zone
FLOOR = 0x1A1A1A     # thin floor the sprite stands on

# Sprite-state accent colors -- also used to tint the placeholder art so each
# state reads differently in the sim.
IDLE = 0x2288FF
RUN = 0xFFAA00
DANCE = 0xFF3366
