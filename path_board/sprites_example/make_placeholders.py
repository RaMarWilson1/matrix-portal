"""Generate the committed placeholder sprite sheets.

These are original, procedurally drawn characters -- no third-party art in the
repo (SPEC "Sprites").  Run with the sim venv (needs Pillow) to regenerate:

    python sprites_example/make_placeholders.py

Each sheet is a 6-frame horizontal strip of 32x32 indexed-color tiles:
    frames 0,1 = idle   2,3 = run   4,5 = dance
Palette index 0 is the transparent background (see ui/character.py).
"""

from PIL import Image, ImageDraw

FW = FH = 32
N_FRAMES = 6

# Shared palette layout: 0 bg (transparent), 1 body, 2 outline, 3 highlight,
# 4 accent.  Each character just supplies its own colors in that order.
BG, BODY, DARK, HI, ACC = 0, 1, 2, 3, 4

BLIP = [(0, 0, 0), (0x33, 0xAA, 0xFF), (0x1C, 0x5E, 0xA0), (0xFF, 0xFF, 0xFF), (0xFF, 0xCC, 0x33)]
SPARK = [(0, 0, 0), (0xFF, 0x66, 0x99), (0xB0, 0x33, 0x5E), (0xFF, 0xFF, 0xFF), (0x66, 0xFF, 0xCC)]


def _palette_bytes(colors):
    flat = []
    for c in colors:
        flat += list(c)
    flat += [0, 0, 0] * (256 - len(colors))
    return flat


def _pose(frame):
    """Per-frame pose knobs. Returns dict."""
    if frame == 0:      # idle up
        return dict(bob=0, blink=False, feet=(-4, 4), arms="down", tilt=0)
    if frame == 1:      # idle down + blink (breathing)
        return dict(bob=1, blink=True, feet=(-4, 4), arms="down", tilt=0)
    if frame == 2:      # run stride A
        return dict(bob=0, blink=False, feet=(-7, 2), arms="run_a", tilt=1)
    if frame == 3:      # run stride B
        return dict(bob=1, blink=False, feet=(-2, 7), arms="run_b", tilt=1)
    if frame == 4:      # dance left
        return dict(bob=0, blink=False, feet=(-5, 3), arms="up", tilt=-2)
    return dict(bob=1, blink=False, feet=(-3, 5), arms="up", tilt=2)  # dance right


def _draw_frame(d, ox, frame, round_head):
    p = _pose(frame)
    cx = ox + 16
    bob = p["bob"]
    tilt = p["tilt"]
    top = 7 + bob

    # legs / feet (draw first, behind body)
    fl, fr = p["feet"]
    d.rectangle([cx + fl - 1, 25 + bob, cx + fl + 2, 30 + bob], fill=DARK)
    d.rectangle([cx + fr - 1, 25 + bob, cx + fr + 2, 30 + bob], fill=DARK)

    # body
    if round_head:
        d.ellipse([cx - 9, top, cx + 9, top + 18], fill=BODY, outline=DARK)
    else:
        d.rectangle([cx - 9, top, cx + 9, top + 18], fill=BODY, outline=DARK)
        # little star accent on the chest for the second character
        d.rectangle([cx - 1, top + 8, cx + 1, top + 12], fill=ACC)
        d.rectangle([cx - 3, top + 10, cx + 3, top + 10], fill=ACC)

    # arms
    arms = p["arms"]
    if arms == "up":
        d.line([cx - 8, top + 6, cx - 12, top - 2], fill=BODY, width=2)
        d.line([cx + 8, top + 6, cx + 12, top - 2], fill=BODY, width=2)
    elif arms == "run_a":
        d.line([cx - 8, top + 6, cx - 12, top + 2], fill=BODY, width=2)
        d.line([cx + 8, top + 6, cx + 12, top + 11], fill=BODY, width=2)
    elif arms == "run_b":
        d.line([cx - 8, top + 6, cx - 12, top + 11], fill=BODY, width=2)
        d.line([cx + 8, top + 6, cx + 12, top + 2], fill=BODY, width=2)
    else:  # down
        d.line([cx - 8, top + 6, cx - 10, top + 12], fill=BODY, width=2)
        d.line([cx + 8, top + 6, cx + 10, top + 12], fill=BODY, width=2)

    # eyes (shift with tilt so the face "looks" into the motion)
    ex = cx + tilt
    ey = top + 6
    if p["blink"]:
        d.line([ex - 6, ey, ex - 2, ey], fill=DARK)
        d.line([ex + 2, ey, ex + 6, ey], fill=DARK)
    else:
        d.rectangle([ex - 6, ey - 1, ex - 3, ey + 2], fill=HI)
        d.rectangle([ex + 3, ey - 1, ex + 6, ey + 2], fill=HI)
        d.point((ex - 4, ey + 1), fill=DARK)
        d.point((ex + 5, ey + 1), fill=DARK)

    # antenna + tip
    d.line([cx + tilt, top, cx + tilt, top - 4], fill=DARK)
    d.rectangle([cx + tilt - 1, top - 6, cx + tilt + 1, top - 4], fill=ACC)


def make_sheet(path, colors, round_head):
    img = Image.new("P", (FW * N_FRAMES, FH), BG)
    img.putpalette(_palette_bytes(colors))
    d = ImageDraw.Draw(img)
    for f in range(N_FRAMES):
        _draw_frame(d, f * FW, f, round_head)
    img.save(path)
    print("wrote", path)


if __name__ == "__main__":
    import os

    here = os.path.dirname(os.path.abspath(__file__))
    make_sheet(os.path.join(here, "blip.bmp"), BLIP, round_head=True)
    make_sheet(os.path.join(here, "spark.bmp"), SPARK, round_head=False)
