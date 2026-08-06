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


def poll_key(display):
    """Name of a key pressed since the last call in the sim (e.g. "i"), else None.

    No-op on hardware, which has no keyboard.  Only pulls KEYDOWN events, which
    the Pygame driver's check_quit() leaves untouched, so the two don't fight
    over the event queue.
    """
    if not hasattr(display, "check_quit"):  # not the sim display
        return None
    try:
        import pygame
    except ImportError:
        return None
    key = None
    for event in pygame.event.get(pygame.KEYDOWN):
        key = pygame.key.name(event.key)  # keep the most recent this frame
    return key
