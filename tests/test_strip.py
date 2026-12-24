"""The film strip drawing must cope with whatever ends up on a roll. No Blender needed.

    uv run python tests/test_strip.py [OUT.png]
"""
import sys
import tempfile
from pathlib import Path

from PIL import Image

from blender_studio import strip


def roll(count, folder, size=(320, 200)):
    frames = []
    for number in range(1, count + 1):
        path = Path(folder) / f"frame-{number:02d}.png"
        Image.new("RGB", size, (40 + number * 9 % 200, 90, 120)).save(path)
        frames.append({"frame": number, "path": str(path), "note": "", "changes": ["lit it with softbox"]})
    return frames


def test_awkward_rolls_still_draw():
    with tempfile.TemporaryDirectory() as folder:
        frames = roll(5, folder)
        frames[1]["note"] = "word " * 60  # far too long
        frames[2]["note"] = "a" * 200  # nothing to break it at
        frames[3]["note"] = "把灯移到玻璃后面"  # not in the handwriting font
        frames[4]["path"] = "/nowhere.png"  # deleted by hand
        sheet = strip.draw_strip(frames, keeper=5)
        if len(sys.argv) > 1:
            sheet.save(sys.argv[1])
        for size in ((200, 900), (1600, 300)):
            strip.draw_strip(roll(1, folder, size), keeper=1)


def test_long_rolls_keep_the_first_the_newest_and_the_keeper():
    with tempfile.TemporaryDirectory() as folder:
        shown = [frame["frame"] for frame in strip.choose(roll(30, folder), keeper=7)]
    assert shown == [1, 7, *range(21, 31)], shown
    assert len(shown) == strip.MOST


def test_every_frame_says_something():
    assert strip.note_for({"frame": 1, "note": "", "changes": []}) == "First look"
    assert strip.note_for({"frame": 2, "note": "", "changes": []}) == "Same scene, rendered again"
    assert strip.note_for({"frame": 2, "note": "", "changes": ["a", "lit it"]}) == "Lit it, and 1 more"
    assert strip.note_for({"frame": 2, "note": "Warmer", "changes": ["a"]}) == "Warmer"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok   ", name)
