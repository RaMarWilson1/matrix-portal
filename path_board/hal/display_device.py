"""Device display backend: the MatrixPortal S3 driving the RGB panel.

Imported only by code.py on real hardware -- never by the sim, since the
adafruit_matrixportal libraries aren't present off-device.
"""

BOARD = 64


def make_display(bit_depth=4):
    """Build the 64x64 panel display.

    64 rows needs the E address line -- that's a hardware jumper, see README.
    Start at bit_depth=4 per SPEC; raise only if color banding looks bad and
    memory still allows.
    """
    import displayio
    from adafruit_matrixportal.matrix import Matrix

    displayio.release_displays()  # idempotent; safe on soft-reload
    matrix = Matrix(width=BOARD, height=BOARD, bit_depth=bit_depth)
    return matrix.display
