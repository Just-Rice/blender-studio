"""Draws the film strip: every frame in order on black film, a red pencil note under each saying what changed,
and a circle round the chosen one. The red is used for nothing else."""
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TABLE, FILM, HOLE, PRINT = "#e9edea", "#121212", "#e9edea", "#e8b04a"  # light table, film, sprocket holes, edge print
PENCIL, RING = "#c8201b", "#ff3b2e"
WIDTH, MARGIN, GAP, EDGE = 1440, 36, 14, 34
NOTE_SIZE, NOTE_LINE, NOTE_LINES = 25, 29, 3
MOST = 12
FONTS = Path(__file__).parent / "fonts"


@lru_cache
def _font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def _drawable(text, font):
    """False if the handwriting font has no letters for some of this text (Chinese or Arabic, say)."""
    blank = bytes(font.getmask("\uffff"))
    return all(char.isspace() or bytes(font.getmask(char)) != blank for char in set(text))


def _wrap(text, font, width):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.getlength(longer) > width:
            lines.append(word)
        else:
            lines[-1] = longer
        while font.getlength(lines[-1]) > width:  # one very long word
            cut = max(1, next(i for i in range(len(lines[-1]), -1, -1) if font.getlength(lines[-1][:i]) <= width))
            lines[-1:] = [lines[-1][:cut], lines[-1][cut:]]
    if len(lines) > NOTE_LINES:
        lines = lines[:NOTE_LINES]
        while lines[-1] and font.getlength(lines[-1] + "...") > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip(" ,.") + "..."
    return lines


def note_for(frame):
    """The AI's own note, or failing that what it did since the frame before."""
    if frame["note"]:
        return frame["note"]
    changes = frame["changes"]
    if not changes:
        return "First look" if frame["frame"] == 1 else "Same scene, rendered again"
    note = changes[-1][0].upper() + changes[-1][1:]
    return note + (f", and {len(changes) - 1} more" if len(changes) > 1 else "")


def choose(frames, keeper=None):
    """At most MOST frames: the first, the newest ones, and the chosen one."""
    if len(frames) <= MOST:
        return frames
    picked = {frames[0]["frame"], keeper or frames[0]["frame"]}
    newest = [frame["frame"] for frame in reversed(frames) if frame["frame"] not in picked]
    picked.update(newest[:MOST - len(picked)])
    return [f for f in frames if f["frame"] in picked]


def _picture(path):
    try:
        with Image.open(path) as image:
            return image.convert("RGB")
    except OSError:
        return None


def _circle(draw, box, scale):
    """A pencil ring drawn by hand: a little off true, and the end overshoots the start."""
    left, top, right, bottom = box
    cx, cy, rx, ry = (left + right) / 2, (top + bottom) / 2, (right - left) / 2, (bottom - top) / 2
    points = []
    for step in range(0, 391, 3):
        angle = math.radians(step - 115)
        drift = 1 + 0.018 * math.sin(2.3 * angle) + 0.05 * (step / 390)
        # Between an ellipse and a rounded box, so the ring clears the picture's corners.
        x, y = math.cos(angle), math.sin(angle)
        points.append((cx + rx * drift * math.copysign(abs(x) ** 0.62, x),
                       cy + ry * drift * math.copysign(abs(y) ** 0.62, y)))
    draw.line(points, fill=RING, width=round(6 * scale), joint="curve")
    for x, y in (points[0], points[-1]):
        draw.ellipse((x - 3 * scale, y - 3 * scale, x + 3 * scale, y + 3 * scale), fill=RING)


def draw_strip(frames, keeper=None):
    """A picture of the roll. `frames` are entries from the session's roll, oldest first."""
    pictures = [_picture(frame["path"]) for frame in frames]
    shapes = [p.width / p.height for p in pictures if p]
    aspect = min(2.0, max(0.7, shapes[-1])) if shapes else 1.6
    columns = min(len(frames), 5 if aspect < 1 else 4)
    # One or two frames would be huge at full width, so there is a limit.
    cell_w = min((WIDTH - 2 * MARGIN - GAP * (columns + 1)) // columns, 440)
    cell_h = round(cell_w / aspect)
    hand, edge = _font("Kalam-Bold.ttf", NOTE_SIZE), _font("Barlow-Medium.ttf", 22)
    labels = [f"{frame['frame']}" + ("  video" if frame.get("video") else "") for frame in frames]
    strip_h = cell_h + 2 * EDGE
    notes = [note_for(frame) for frame in frames]
    notes = [_wrap(note, hand, cell_w - 4) if _drawable(note, hand) else [] for note in notes]
    row_h = strip_h + 18 + NOTE_LINE * max(map(len, notes)) + 30
    rows = -(-len(frames) // columns)
    width = 2 * MARGIN + columns * (cell_w + GAP) + GAP
    sheet = Image.new("RGB", (width, MARGIN + rows * row_h), TABLE)
    draw = ImageDraw.Draw(sheet)
    rings = []
    for index, (frame, picture) in enumerate(zip(frames, pictures)):
        row, column = divmod(index, columns)
        top = MARGIN + row * row_h
        if column == 0:
            in_row = min(columns, len(frames) - index)
            right = MARGIN + in_row * (cell_w + GAP) + GAP
            draw.rectangle((MARGIN, top, right, top + strip_h), fill=FILM)
            # The frame numbers are printed along the lower edge, so leave out the holes under them.
            printed = [(MARGIN + GAP + n * (cell_w + GAP) - 5, edge.getlength(label) + 12)
                       for n, label in enumerate(labels[index:index + in_row])]
            for x in range(MARGIN + 9, right - 16, 27):
                draw.rounded_rectangle((x, top + 8, x + 14, top + 18), 3, fill=HOLE)
                if not any(start - 14 < x < start + length for start, length in printed):
                    draw.rounded_rectangle((x, top + strip_h - 18, x + 14, top + strip_h - 8), 3, fill=HOLE)
        x, y = MARGIN + GAP + column * (cell_w + GAP), top + EDGE
        if picture is None:
            draw.rectangle((x, y, x + cell_w, y + cell_h), fill="#2a2a2a")
            draw.text((x + cell_w / 2, y + cell_h / 2), "Picture moved or deleted", font=edge, fill="#c9cdca", anchor="mm")
        else:
            picture.thumbnail((cell_w, cell_h), Image.LANCZOS)
            sheet.paste(picture, (x + (cell_w - picture.width) // 2, y + (cell_h - picture.height) // 2))
        draw.text((x + 2, y + cell_h + EDGE / 2), labels[index], font=edge, fill=PRINT, anchor="lm")
        for line, words in enumerate(notes[index]):
            draw.text((x + 2, top + strip_h + 16 + line * NOTE_LINE), words, font=hand, fill=PENCIL)
        if frame["frame"] == keeper:
            rings.append((x - 4, y - 8, x + cell_w + 4, y + cell_h + 8))
    if rings:  # drawn at twice the size and shrunk, for a smooth edge
        layer = Image.new("RGBA", (sheet.width * 2, sheet.height * 2), (255, 59, 46, 0))
        for box in rings:
            _circle(ImageDraw.Draw(layer), [value * 2 for value in box], 2)
        layer = layer.resize(sheet.size, Image.LANCZOS)
        sheet.paste(layer, (0, 0), layer)
    return sheet
