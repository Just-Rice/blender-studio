# How Blender Studio looks and talks

Read this before changing the page, the film strip or any message a person will see.

**The idea.** Photographers judge a shoot from a strip of frames and circle the keeper. The AI works the same
way: it renders, looks and fixes. So everything it makes is a numbered frame on a strip of film, lying on a
light table. The genre is quiet: plain, calm, with one moment worth a screenshot.

**The one moment.** The red pencil. It is used for the AI's own notes and for the ring round the chosen frame,
and nowhere else. Not for errors, links or buttons.

| | Light | Dark | Used for |
| --- | --- | --- | --- |
| Paper | `#fcfdfc` | `#1b1e1c` | Page |
| Light table | `#e9edea` | `#252a27` | Every other section, sprocket holes |
| Film | `#121212` | `#0a0a0a` | Behind pictures the AI made in order |
| Edge print | `#e8b04a` | same | Frame numbers on film |
| Pencil | `#c8201b` | `#ff8077` | Notes |
| Ring | `#ff3b2e` | same | The keeper |

**Type.** Barlow for everything. Kalam for the AI's notes only. Nothing under 16px on the page.

**Space.** 8, 16, 24, 40, 72 on the page (`--s1` to `--s5`).

**Motion.** The strip slides in once and settles; the ring draws itself. Nothing loops, and both stop when the
person asks for less motion.

**One number everywhere.** A frame's number is the same in the chat, in the file name, on the strip, on the
page, and in `go_to_frame`.

**Words.** Say what happened, what is safe, and what to do next, in that order. Use names and numbers, not
"your content".

| Moment | Say |
| --- | --- |
| Waiting | "Frame 4 is developing. I'll check it before I show you." |
| Going back | "Back on frame 2. Frames 3 and 4 are still on the roll." |
| Undo | What was undone, in plain words: "added a sphere named Ball". Never a command name. |
| Blender closed | "The film snapped", then what was kept, then the one step to do again. |
| Nothing yet | "Blank roll", then something simple to ask for. |
| No internet | What failed, that the scene is unchanged, and what still works offline. |

**Before a release** run `tests/break_it.py`. A new way for things to go wrong gets a new check there.

The strip is drawn in two places that must match: `src/blender_studio/strip.py` for the chat, and
`bench/pages/site_template.html` for the page. After editing the template, run
`uv run python bench/pages/fill_site.py docs`.
