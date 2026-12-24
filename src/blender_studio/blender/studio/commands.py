"""Command registry. Each command is a plain function taking JSON-friendly keyword arguments."""
import importlib

from . import state, words

_registry = {}


def command(mutates=True):
    def wrap(fn):
        _registry[fn.__name__] = (fn, mutates)
        return fn
    return wrap


def load_all():
    for name in ("scene", "lighting", "materials", "camera", "polish", "look", "render", "check", "assets",
                 "sculpt", "character", "human", "animate", "raw"):
        importlib.import_module(f".ops.{name}", __package__)


def dispatch(name, args):
    if name not in _registry:
        raise ValueError(f"Unknown command '{name}'. Available: {', '.join(sorted(_registry))}")
    fn, mutates = _registry[name]
    if not mutates:
        return fn(**args)
    state.catch_up()
    try:
        result = fn(**args)
    except Exception:
        # A failed change must not leave a half-built scene behind.
        state.roll_back()
        raise
    state.record(words.describe(name, args, result))
    return result


@command(mutates=False)
def undo(steps=1):
    return state.undo(steps)


@command(mutates=False)
def redo(steps=1):
    return state.redo(steps)


@command(mutates=False)
def go_to_frame(frame):
    return state.go_to_frame(frame)


@command(mutates=False)
def roll(keeper=None):
    return state.roll(keeper)
