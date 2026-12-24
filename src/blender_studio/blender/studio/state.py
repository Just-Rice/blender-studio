"""The session on disk: every step of the scene (for undo, redo and crash recovery) and the roll of
numbered frames. Works the same with or without a window.

`_steps` is a line of saved scenes and `_at` is where we are on it. `_steps[_at]` is always the scene as it
stands after the last finished change, so undo moves back, redo moves forward, and a restarted Blender
opens it to carry on. `roll.json` keeps all of this, so none of it dies with the process.
"""
import json
import os
import shutil
import tempfile
import time

import bpy

MAX_UNDO = 15
MAX_FRAME_SCENES = 36  # frames whose scene is kept, as many as a roll of 35 mm film

session_dir = ""
_steps = []  # [{"path", "did"}]: the scene after each change, and the change in plain words
_at = -1
_forgotten = 0  # steps dropped from the start of the line to save space
_counter = 0
_frames = []  # [{"frame", "path", "scene", "note", "changes", "quality", ...}]
_since = []  # what changed since the last frame, in plain words
_current = None  # the frame the scene was last rendered as, or taken back to
_keeper = None


def init(path):
    global session_dir
    session_dir = path or tempfile.mkdtemp(prefix="blender-studio-")
    for sub in ("renders", "checkpoints", "frames", "cache"):
        os.makedirs(os.path.join(session_dir, sub), exist_ok=True)


def subdir(name):
    return os.path.join(session_dir, name)


def cache_dir():
    path = os.path.expanduser("~/.cache/blender-studio")
    os.makedirs(path, exist_ok=True)
    return path


def render_path(label, ext="png"):
    stamp = time.strftime("%H%M%S")
    return os.path.join(subdir("renders"), f"{stamp}-{label}.{ext}")


# --- saving ----------------------------------------------------------------

def _remove(path):
    for stale in (path, path + "1"):  # Blender keeps the file it replaced as .blend1
        if os.path.exists(stale):
            os.remove(stale)


def _save_scene(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, check_existing=False)
    if os.path.exists(path + "1"):
        os.remove(path + "1")


def _open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)


def _write_roll():
    data = {"steps": _steps, "at": _at, "forgotten": _forgotten, "counter": _counter, "frames": _frames,
            "since": _since, "current": _current, "keeper": _keeper}
    path = os.path.join(session_dir, "roll.json")
    with open(path + ".part", "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)
    os.replace(path + ".part", path)


def _add_step(did):
    global _counter, _at, _forgotten
    path = os.path.join(subdir("checkpoints"), f"{_counter + 1:05d}.blend")
    _save_scene(path)
    _counter += 1
    for step in _steps[_at + 1:]:  # a new change replaces whatever had been undone
        _remove(step["path"])
    del _steps[_at + 1:]
    _steps.append({"path": path, "did": did})
    while len(_steps) > MAX_UNDO + 1:
        _remove(_steps.pop(0)["path"])
        _forgotten += 1
    _at = len(_steps) - 1


# --- changes ---------------------------------------------------------------

def begin():
    """Call once at the start, with the scene as it should be when everything is undone."""
    _add_step("started the scene")
    _write_roll()


def resume(back=0):
    """Pick up a session whose Blender went away. `back` skips that many steps if the newest will not open."""
    global _steps, _at, _forgotten, _counter, _frames, _since, _current, _keeper
    with open(os.path.join(session_dir, "roll.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    at = data["at"] - back
    if at < 0:
        raise ValueError("There is no older step to go back to.")
    _open_scene(data["steps"][at]["path"])
    _steps, _at = data["steps"][:at + 1] if back else data["steps"], at
    _forgotten, _counter = data["forgotten"], data["counter"]
    _frames, _since, _current, _keeper = data["frames"], data["since"], data["current"], data["keeper"]
    _write_roll()


def catch_up():
    """With a window open the person can edit by hand between commands; put that into the current step
    so undoing the next change does not lose it."""
    if not bpy.app.background and _steps:
        refresh()


def refresh():
    """Save over the current step, for a change too small to be a step of its own."""
    _save_scene(_steps[_at]["path"])


def record(did):
    """A change went through: remember the scene as it is now."""
    _add_step(did)
    _since.append(did)
    _write_roll()


def roll_back():
    """A change failed part-way: put the scene back as it was."""
    _open_scene(_steps[_at]["path"])


def undo(steps=1):
    global _at
    steps = max(1, int(steps))
    if _at <= 0:
        if _forgotten:
            raise ValueError(f"Undo goes back {MAX_UNDO} changes and this is the oldest one kept. "
                             + ("go_to_frame can go back further." if _frames else ""))
        raise ValueError("Nothing to undo: the scene is as it was at the start.")
    catch_up()
    target = max(0, _at - steps)
    undone = [step["did"] for step in reversed(_steps[target + 1:_at + 1])]
    _open_scene(_steps[target]["path"])
    _at = target
    del _since[max(0, len(_since) - len(undone)):]
    _write_roll()
    result = {"undone": undone, "can_undo": _at, "can_redo": len(_steps) - 1 - _at,
              "next": "redo brings this back, until you change something else."}
    if len(undone) < steps:
        result["note"] = f"Only {len(undone)} could be undone. " + (
            "Older changes are no longer kept." if _forgotten else "That is the start of the scene.")
    return result


def redo(steps=1):
    global _at
    available = len(_steps) - 1 - _at
    if available <= 0:
        raise ValueError("Nothing to redo: no change has been undone since the last new one.")
    target = _at + min(max(1, int(steps)), available)
    redone = [step["did"] for step in _steps[_at + 1:target + 1]]
    _open_scene(_steps[target]["path"])
    _at = target
    _since.extend(redone)
    _write_roll()
    return {"redone": redone, "can_undo": _at, "can_redo": len(_steps) - 1 - _at}


# --- frames ----------------------------------------------------------------

def next_frame():
    """The number the next render gets."""
    return _frames[-1]["frame"] + 1 if _frames else 1


def frame_path(quality, ext="png"):
    return os.path.join(subdir("renders"), f"frame-{next_frame():02d}-{quality}.{ext}")


def _keep_scene(path):
    """Keep the scene as it is now. It is usually the current step's file already, so share that."""
    catch_up()
    try:
        os.link(_steps[_at]["path"], path)
    except OSError:
        shutil.copyfile(_steps[_at]["path"], path)


def add_frame(path, quality, note=None, **details):
    """Number a finished render and keep the scene it was made from."""
    global _current
    number = next_frame()
    scene = os.path.join(subdir("frames"), f"frame-{number:02d}.blend")
    _keep_scene(scene)
    _frames.append({"frame": number, "path": path, "scene": scene, "quality": quality,
                    "note": (note or "").strip(), "changes": list(_since), **details})
    _since.clear()
    _current = number
    with_scene = [frame for frame in _frames if frame["scene"] and frame["frame"] != _keeper]
    for frame in with_scene[:max(0, len(with_scene) - MAX_FRAME_SCENES)]:
        _remove(frame["scene"])
        frame["scene"] = None
    _write_roll()
    return number


def _find(number):
    if not _frames:
        raise ValueError("The roll is blank: nothing has been rendered yet. Build something, then call render_preview.")
    for frame in _frames:
        if frame["frame"] == int(number):
            return frame
    last = _frames[-1]["frame"]
    raise ValueError(f"There is no frame {number}. The roll has {'only frame 1' if last == 1 else f'frames 1 to {last}'}.")


def go_to_frame(number):
    global _current
    frame = _find(number)
    if not frame["scene"] or not os.path.exists(frame["scene"]):
        kept = [str(f["frame"]) for f in _frames if f["scene"] and os.path.exists(f["scene"])]
        raise ValueError(f"Frame {number}'s picture is still saved at {frame['path']}, but its scene is not. "
                         f"Frames you can go back to: {', '.join(kept) or 'none'}.")
    catch_up()
    _open_scene(frame["scene"])
    _add_step(f"went back to frame {frame['frame']}")
    _since.clear()
    _current = frame["frame"]
    _write_roll()
    later = [f["frame"] for f in _frames if f["frame"] > frame["frame"]]
    result = {"now_on_frame": frame["frame"], "picture": frame["path"]}
    if later:
        span = f"Frame {later[0]} is" if len(later) == 1 else f"Frames {later[0]} to {later[-1]} are"
        result["still_on_the_roll"] = f"{span} still on the roll. go_to_frame({later[-1]}) returns to the newest."
    result["next"] = f"The next render will be frame {next_frame()}. undo returns to the scene you just left."
    return result


def roll(keeper=None):
    """Every frame so far. `keeper` circles one as the chosen picture; 0 removes the circle."""
    global _keeper
    if keeper is not None:
        _keeper = _find(keeper)["frame"] if int(keeper) else None
        _write_roll()
    return {"frames": [dict(frame, can_go_back=bool(frame["scene"])) for frame in _frames],
            "current": _current, "keeper": _keeper, "session_dir": session_dir}
