"""Tells whoever is waiting how far a render has got, using the status lines Blender prints about itself."""
import contextlib
import re
import time

import bpy

listener = None  # set by the bridge for the length of one command
_SAMPLES = re.compile(r"(\d+)\s*/\s*(\d+)")
_EVERY = 0.5  # seconds between updates


@contextlib.contextmanager
def watching(frames=1):
    """Report progress from 0 to 1 while rendering `frames` pictures in a row."""
    tell = listener
    if tell is None:
        yield
        return
    done = {"frames": 0, "share": 0.0, "at": 0.0}

    def report(share):
        # Some renderers count to the end more than once; never let the number go backwards.
        share = min(0.99, share)
        now = time.monotonic()
        if share > done["share"] and now - done["at"] >= _EVERY:
            done["share"], done["at"] = share, now
            tell(round(share, 3))

    def on_stats(*args):
        match = _SAMPLES.search(args[0]) if args and isinstance(args[0], str) and "ample" in args[0] else None
        if match and int(match[2]):
            report((done["frames"] + int(match[1]) / int(match[2])) / frames)

    def on_frame(*_):
        done["frames"] += 1
        report(done["frames"] / frames)

    handlers = bpy.app.handlers
    handlers.render_stats.append(on_stats)
    handlers.render_post.append(on_frame)
    try:
        yield
    finally:
        for group, handler in ((handlers.render_stats, on_stats), (handlers.render_post, on_frame)):
            if handler in group:
                group.remove(handler)
