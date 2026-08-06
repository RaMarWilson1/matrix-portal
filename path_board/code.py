"""Device entrypoint: build the panel + live source, run the app.

CircuitPython runs this automatically on the MatrixPortal S3.  Copy the
contents of path_board/ to CIRCUITPY so this sits at the drive root next to
settings.toml (see settings.toml.example).  Everything below is identical in
shape to sim.py -- only the display and data source differ.
"""

import os

from app import run
from data.live import LiveSource
from hal.display_device import make_display

DEBUG = True

display = make_display(bit_depth=4)
source = LiveSource(
    os.getenv("PROXY_URL"),
    os.getenv("STATION") or "NWK",
    os.getenv("CIRCUITPY_WIFI_SSID"),
    os.getenv("CIRCUITPY_WIFI_PASSWORD"),
    debug=DEBUG,
)
run(display, source, debug=DEBUG, poll_seconds=int(os.getenv("POLL_SECONDS") or "30"))
