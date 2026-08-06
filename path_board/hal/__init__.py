"""Hardware-abstraction helpers shared by both display backends.

app.py talks to a display through these functions so it never needs to know
whether it's driving a real LED matrix or a Pygame window.
"""


def set_root_group(display, group):
    """Attach the root group, preferring the modern API.

    CircuitPython 9 and recent blinka use ``display.root_group``; older builds
    only have ``display.show()``.  Keep this shim here (not in ui/) so the
    renderers stay backend-agnostic.
    """
    try:
        display.root_group = group
    except (AttributeError, NotImplementedError):
        display.show(group)


def should_quit(display):
    """True when the user closed the sim window.

    The Pygame driver needs ``check_quit()`` called every frame or the close
    button does nothing.  Real hardware has no window, so this is a no-op there.
    """
    check = getattr(display, "check_quit", None)
    return bool(check()) if check else False
