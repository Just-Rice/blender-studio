"""Break it on purpose, the way it really goes wrong: Blender closing mid-scene and mid-render, the internet
dropping, undo with nothing to undo. Each time the work must survive and the message must say what to do next.
Run this before every release.

    uv run python tests/break_it.py
"""
import asyncio
import json
import os
import sys
import threading
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from blender_studio.launcher import Blender, BlenderError

failures = []


def check(what, passed, saw=""):
    print(("ok    " if passed else "FAIL  ") + what + ("" if passed else f"\n      saw: {saw}"), flush=True)
    if not passed:
        failures.append(what)


def error_from(blender, cmd, **args):
    try:
        return f"no error: {blender.call(cmd, **args)}"
    except BlenderError as exc:
        return str(exc)


def names(blender):
    return sorted(item["name"] for item in blender.call("scene_info")["objects"])


def small(blender):
    blender.call("run_python", code="r = bpy.context.scene.render; r.resolution_x, r.resolution_y = 240, 150")


def finding_blender():
    real = os.environ.get("BLENDER_PATH")
    os.environ["BLENDER_PATH"] = "/nowhere/blender"
    said = error_from(Blender(), "scene_info")
    check("a wrong BLENDER_PATH says how to fix it", "Remove BLENDER_PATH" in said, said)
    if real:
        os.environ["BLENDER_PATH"] = real
    else:
        del os.environ["BLENDER_PATH"]


def undo_and_redo():
    b = Blender()
    said = error_from(b, "undo")
    check("undo with nothing to undo says so", "Nothing to undo" in said, said)
    check("and leaves the scene empty, not Blender's default cube", names(b) == [], names(b))
    said = error_from(b, "render", quality="draft")
    check("rendering an empty scene says what to do", "no objects" in said, said)
    b.call("create_object", kind="cube", name="Box")
    b.call("apply_material", objects=["Box"], preset="ceramic")
    b.call("create_object", kind="sphere", name="Ball")
    result = b.call("undo", steps=2)
    check("undo names what it undid in plain words",
          result["undone"] == ["added a sphere named Ball", "made Box ceramic"], result)
    check("undo went back two steps", names(b) == ["Box"], names(b))
    result = b.call("redo", steps=5)
    check("redo brings both back", result["redone"] == ["made Box ceramic", "added a sphere named Ball"], result)
    check("and the scene has them", names(b) == ["Ball", "Box"], names(b))
    said = error_from(b, "redo")
    check("redo with nothing left says so", "Nothing to redo" in said, said)
    said = error_from(b, "apply_material", objects=["Box"], preset="velvetine")
    check("a failed change leaves the scene alone", names(b) == ["Ball", "Box"] and "velvetine" in said, said)
    b.call("undo")
    b.call("create_object", kind="cone", name="Hat")
    check("a new change after undo cannot be redone over", "Nothing to redo" in error_from(b, "redo"))
    for index in range(17):
        b.call("create_object", kind="cube", name=f"C{index}")
    result = b.call("undo", steps=99)
    check("undo stops at 15 and says older ones are gone",
          len(result["undone"]) == 15 and "no longer kept" in result.get("note", ""), result)
    b.close()


def frames():
    b = Blender()
    said = error_from(b, "go_to_frame", frame=1)
    check("going to a frame on a blank roll says what to do", "render_preview" in said, said)
    b.call("create_object", kind="cube", name="Box")
    small(b)
    first = b.call("render", quality="final", samples=1)
    b.call("create_object", kind="sphere", name="Ball", location=[2, 0, 0])
    second = b.call("render", quality="final", samples=1, note="Added a ball")
    check("renders are numbered, in the file name too",
          (first["frame"], second["frame"]) == (1, 2) and "frame-02" in second["path"], second)
    result = b.call("go_to_frame", frame=1)
    check("frame 1 brings back its own scene", names(b)[0] == "Box" and "Ball" not in names(b), names(b))
    check("and says frame 2 is still there", "Frame 2 is still on the roll" in result.get("still_on_the_roll", ""), result)
    b.call("undo")
    check("going to a frame can be undone", "Ball" in names(b), names(b))
    check("a frame that does not exist lists the ones that do", "1 to 2" in error_from(b, "go_to_frame", frame=9))
    third = b.call("render", quality="final", samples=1, path="/proc/nope/x.png")
    check("a picture that cannot be saved where asked is not lost",
          os.path.exists(third["path"]) and "could not be saved" in third.get("note", ""), third)

    # Close Blender between two steps.
    b.call("create_object", kind="cone", name="Hat")
    folder = b.session_dir
    b.process.kill()
    b.process.wait()
    result = b.call("scene_info")
    kept = [item["name"] for item in result["objects"]]
    check("closing Blender between steps loses nothing", {"Box", "Ball", "Hat"} <= set(kept), kept)
    check("and it says what happened", "added a cone named Hat" in result.get("recovered", "")
          and "Frames 1 to 3 are safe" in result["recovered"], result.get("recovered"))
    check("the session carries on in the same folder", b.session_dir == folder)
    check("undo still works after that", b.call("undo")["undone"] == ["added a cone named Hat"])
    check("so do the frames", b.call("go_to_frame", frame=1)["now_on_frame"] == 1)
    check("and the numbers carry on", b.call("render", quality="final", samples=1)["frame"] == 4)

    # Close Blender in the middle of a render.
    b.call("run_python", code="r = bpy.context.scene.render; r.resolution_x, r.resolution_y = 1600, 1000")
    threading.Timer(3, b.process.kill).start()
    said = error_from(b, "render", quality="final", samples=20000)
    check("closing Blender mid-render says the film snapped, what is safe and what to do",
          all(part in said for part in ("film snapped", "Frames 1 to 4 are safe", "Run the step again")), said)
    check("and the scene is already back", "Box" in names(b), names(b))
    b.close()

    # The newest saved scene is damaged as well.
    b.call("create_object", kind="cube", name="Last")
    b.process.kill()
    b.process.wait()
    newest = max((b.session_dir / "checkpoints").glob("*.blend"))
    newest.write_bytes(b"broken")
    result = b.call("scene_info")
    kept = [item["name"] for item in result["objects"]]
    check("a damaged save falls back one step and names what was lost",
          "Last" not in kept and "Box" in kept and "added a cube named Last" in result.get("recovered", ""), result)
    b.close()


def offline():
    blocked = {key: "http://127.0.0.1:9" for key in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")}
    before = {key: os.environ.get(key) for key in blocked}
    os.environ.update(blocked)
    b = Blender()
    b.call("create_object", kind="cube", name="Box")
    for cmd, args in (("search_assets", {"query": "wood"}), ("apply_texture", {"objects": "Box", "asset_id": "oak"})):
        said = error_from(b, cmd, **args)
        check(f"{cmd} without the internet says what still works", "Could not reach Poly Haven (no connection)" in said, said)
    check("and the scene is untouched", names(b) == ["Box"], names(b))
    b.close()
    for key, value in before.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


async def through_an_app():
    """The same things as an AI app sees them, over MCP."""
    params = StdioServerParameters(command=sys.executable, args=["-m", "blender_studio.server"], env=dict(os.environ))
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        blank = await session.call_tool("film_strip", {})
        check("a blank roll suggests a first thing to ask for", "ceramic mug" in blank.content[0].text, blank)
        await session.call_tool("create_object", {"kind": "monkey", "name": "Suzanne"})
        small_size = "r = bpy.context.scene.render; r.resolution_x, r.resolution_y = 960, 600"
        await session.call_tool("run_python", {"code": small_size})
        told = []

        async def listen(done, total, message):
            told.append((done, message))

        render = session.call_tool("render_final", {"samples": 400, "note": "First look"}, progress_callback=listen)
        # Another call while it renders must wait its turn, not jam everything.
        shot, other = await asyncio.wait_for(asyncio.gather(render, session.call_tool("scene_info", {})), 170)
        check("a render still answers with the picture first, then the facts",
              [part.type for part in shot.content] == ["image", "text"], shot)
        check("the facts give the frame number", json.loads(shot.content[1].text).get("frame") == 1, shot.content[1:])
        shares = [done for done, _ in told]
        check("a slow render reports its progress, never backwards", len(told) > 1 and shares == sorted(shares), told)
        check("another call during a render still gets its answer", not other.isError, other)
        await session.call_tool("studio_lighting", {"style": "softbox"})
        await session.call_tool("render_final", {"samples": 4})
        sheet = await session.call_tool("film_strip", {"keeper": 2})
        facts = json.loads(sheet.content[1].text)
        check("the film strip lists both frames, with a note even when none was given",
              [f["note"] for f in facts["frames"]] == ["First look", "Lit it with softbox"], facts)
        check("and circles the keeper", facts["keeper"] == 2 and os.path.exists(facts["saved_to"]), facts)
        print("      strip:", facts["saved_to"])


if __name__ == "__main__":
    parts = {"finding": finding_blender, "undo": undo_and_redo, "frames": frames, "offline": offline,
             "app": lambda: asyncio.run(through_an_app())}
    started = time.time()
    for name in sys.argv[1:] or parts:
        parts[name]()
    print(f"{len(failures)} failed, {time.time() - started:.0f} s")
    sys.exit(bool(failures))
