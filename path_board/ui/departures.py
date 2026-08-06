"""Top-zone renderer: two departure rows with right-aligned minutes.

Owns one Group and mutates labels in place.  update() never rebuilds the group:
- stale data swaps the text color (palette index), it does not re-lay-out;
- an empty list toggles a centered "no data" label.
That keeps per-poll allocation minimal (SPEC memory rule).
"""

import displayio
import terminalio
from adafruit_display_text import label

from ui import layout, palette

_ROW_Y = (layout.ROW0_Y, layout.ROW1_Y)
MAX_ROWS = len(_ROW_Y)


class DeparturesView:
    def __init__(self):
        self.group = displayio.Group()
        self._line_labels = []
        self._mins_labels = []
        for y in _ROW_Y:
            line_lbl = label.Label(terminalio.FONT, text="", color=palette.WHITE)
            line_lbl.anchor_point = (0.0, 0.0)          # top-left
            line_lbl.anchored_position = (0, y)

            mins_lbl = label.Label(terminalio.FONT, text="", color=palette.WHITE)
            mins_lbl.anchor_point = (1.0, 0.0)          # top-right -> right-align
            mins_lbl.anchored_position = (layout.BOARD_W, y)

            self.group.append(line_lbl)
            self.group.append(mins_lbl)
            self._line_labels.append(line_lbl)
            self._mins_labels.append(mins_lbl)

        # Reused for the empty state; blank the rest of the time.
        self._status = label.Label(terminalio.FONT, text="", color=palette.DIM)
        self._status.anchor_point = (0.5, 0.5)
        self._status.anchored_position = (layout.BOARD_W // 2, layout.DEPARTURES_H // 2)
        self.group.append(self._status)

    def update(self, departures):
        """Point at the current departures. Safe with [] (renders 'no data')."""
        if not departures:
            self._blank_rows()
            self._status.text = "no data"
            return
        self._status.text = ""
        for i in range(MAX_ROWS):
            line_lbl = self._line_labels[i]
            mins_lbl = self._mins_labels[i]
            if i < len(departures):
                dep = departures[i]
                color = palette.DIM if dep.is_stale else palette.WHITE
                line_lbl.text = dep.line
                mins_lbl.text = "{}m".format(dep.minutes)
                line_lbl.color = color
                mins_lbl.color = color
            else:
                line_lbl.text = ""
                mins_lbl.text = ""

    def _blank_rows(self):
        for line_lbl, mins_lbl in zip(self._line_labels, self._mins_labels):
            line_lbl.text = ""
            mins_lbl.text = ""
