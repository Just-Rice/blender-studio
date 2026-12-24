# Blender Studio MCP
[![M8ven Score](https://m8ven.ai/badge/mcp/just-rice-blender-studio-1e240f?v=987741c8b68956abf20ef830511abe3e)](https://m8ven.ai/mcp/just-rice-blender-studio-1e240f?s=readme)

Lets Claude and other AI models make good-looking 3D art in [Blender](https://www.blender.org).
Project page: https://just-rice.github.io/blender-studio/

Blender can already be scripted, but an AI writing raw scripts tends to produce flat, grey
"programmer art". Blender Studio gives the AI what a photographer has: ready-made lighting rigs,
real materials, a camera that frames the subject by itself, and above all the ability to
**render, look at the picture, and fix it**. You see every try, and you can go back to any of them.

![A strip of film with four renders of a perfume bottle, each with a note in red pencil saying what changed, and the last one circled](docs/film-strip.jpg)

*Four of the nine renders Claude Opus 5.5 made for one benchmark request. The strip is what `film_strip` draws; these notes
were written afterwards for this page.*

| | | |
| --- | --- | --- |
| ![Ceramic mug product shot](docs/mug.jpg) | ![Low-poly island](docs/island.jpg) | ![Neon sign](docs/neon.jpg) |

*Each picture was built and photographed using only the tools below; see `examples/showcase.py`.*

| | |
| --- | --- |
| ![Stylised characters in eleven poses](docs/characters.jpg) | ![Realistic bodies in eight poses](docs/humans.jpg) |
| ![Terrain, rocks, a blob cloud, a skinned tree and a cut crate](docs/organic.jpg) | ![Blocks dropped with physics, then covered with cloth](docs/cloth.jpg) |

*Straight out of the test suite (`tests/motion.py`), unretouched. A sample video is in `docs/walk-and-jump.mp4`.*

- Works on macOS, Windows and Linux.
- Works with any AI app that supports MCP (Claude Code, Claude Desktop, Cursor, and others).
- Free. No account and no API key. Blender runs on your own computer.
- Blender starts by itself in the background; there is no add-on to install.

## Install

1. Install [Blender](https://www.blender.org/download/) 4.2 or newer.
2. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
3. Add the server to your AI app.

**Claude Code**

```
claude mcp add blender-studio -- uvx --from git+https://github.com/Just-Rice/blender-studio blender-studio-mcp
```

**Claude Desktop, Cursor and other apps** (add to the app's MCP settings file)

```json
{
  "mcpServers": {
    "blender-studio": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Just-Rice/blender-studio", "blender-studio-mcp"]
    }
  }
}
```

Then ask for something: *"Make a product shot of a ceramic mug on a warm backdrop."*

## Frames, and going back

Every render is a numbered frame, and each one remembers the scene it was made from. The number is the same in
the chat, in the file name and on the strip.

- **"Show me how it got there."** `film_strip` draws every frame in order with a note under each saying what
  changed, and circles the one that was kept.
- **"Go back to frame 2."** `go_to_frame` puts the whole scene back. The later frames stay on the roll.
- **"Undo that."** `undo` steps back through the last 15 changes and says what it undid; `redo` brings them back.
- **If Blender closes**, it starts again by itself with the scene as it was after the last finished step. At most
  that one step is lost, and the message names it.
- Slow renders report how far along they are, in apps that show it.

## What the AI can do

| Tool | What it does |
| --- | --- |
| `create_object`, `transform_object`, `delete_objects` | Build with basic shapes |
| `run_python` | Anything else, using Blender's own scripting |
| `apply_material` | 24 realistic surfaces: ceramic, gold, glass, wood, fabric, neon and more |
| `create_rock`, `create_terrain`, `create_blob`, `create_limbs` | Natural and organic shapes: stones, hills, clouds, creatures, trees |
| `sculpt`, `boolean` | Roughen, smooth, fuse and cut existing shapes |
| `create_character` | Stylised people in three styles (toy, low-poly, blocky) with working joints |
| `create_human` | Realistic adult bodies via the free [MPFB](https://extensions.blender.org/add-ons/mpfb/) add-on, installed on first use |
| `pose_character`, `animate_character` | 11 poses (wave, sit, run...) and 6 motion clips (walk, jump, dance...) |
| `list_animations`, `play_animation` | Use the motion that comes with imported characters (Mixamo, Ready Player Me, any FBX/GLB) |
| `animate` | Turntables, camera orbits and dollies, bounce, spin, float, pop-in, light fades |
| `drop_objects`, `drape_cloth` | Real physics: things fall and settle, fabric folds over objects |
| `render_animation` | MP4 video, with a strip of frames returned so the AI can check the motion |
| `add_polish` | Soft edges and smooth shading, so objects catch the light |
| `add_backdrop` | Seamless photo-studio sweep or a floor |
| `studio_lighting` | Seven complete rigs, sized and aimed at the subject automatically |
| `frame_camera` | Nine shot types with automatic framing, lens choice and background blur |
| `set_look` | Seven overall moods: clean, cinematic, pastel, moody, vivid, flat, monochrome |
| `scene_check` | Finds floating objects, missing lights, subjects out of frame and more |
| `render_preview` | Shows the AI its own work, with exposure warnings |
| `contact_sheet` | One object from five angles, to check its shape |
| `render_final` | Full-quality image |
| `search_assets`, `apply_texture`, `import_asset` | Free lighting, textures and models from [Poly Haven](https://polyhaven.com) |
| `import_model`, `export_model`, `save_blend`, `open_in_blender` | Files in and out (.glb, .obj, .stl, .fbx, .usd, .blend) |
| `undo`, `redo` | Steps back and forward through the last 15 changes, and says what each one was |
| `go_to_frame` | Puts the scene back as it was for any numbered render |
| `film_strip` | Every render in order on one strip, with notes, and the keeper circled |
| `design_guide`, `list_presets` | The craft rules and the full preset list |

Pictures and scene files are saved in a `BlenderStudio` folder in your home folder, one folder per chat:
`renders/frame-03-preview.png` was made from `frames/frame-03.blend`.

## Try it with another AI

`examples/gemini_demo.py` lets Google Gemini drive a cut-down set of the tools, to show nothing here
is tied to Claude. It fits inside Gemini's free daily allowance.

```
GEMINI_API_KEY=... uv run python examples/gemini_demo.py out "a toy rocket on a launch pad"
```

## Does it help?

A benchmark gives the same request to the same model with plain Blender scripting and with these tools,
and a blind judge compares the pictures. In the latest round, four Claude models on eight requests, the
Blender Studio picture was judged better in 21 of 32 pairs, plain Blender's in 7, and 4 were ties. The average
was 5.6 against 4.3 out of 10. The smaller models gain most; Opus 5.5 came out level. The judge was Claude Opus
5.5, with one attempt per pair. You can judge some pairs yourself on
[the project page](https://just-rice.github.io/blender-studio/#results), and the full numbers, limits and
earlier rounds are in [bench/RESULTS.md](bench/RESULTS.md).

## Options

Set these as environment variables in the MCP settings if you need them.

| Variable | Purpose |
| --- | --- |
| `BLENDER_PATH` | Where Blender is, if it is not found automatically |
| `BLENDER_STUDIO_WINDOW=1` | Show the Blender window and watch the scene being built live |
| `BLENDER_STUDIO_HOME` | Where to save renders and scene files |

## How it works

The MCP server starts Blender with a small bridge script loaded, then sends it one command at a
time over a local connection that only your own computer can reach. Nothing is sent anywhere
except asset downloads from Poly Haven when the AI asks for them.

## Safety

`run_python` lets the AI run code inside Blender, with the same access to your files as any
program you run. Use it with AI apps you trust, and keep their approval prompts switched on.

## Development

```
git clone https://github.com/Just-Rice/blender-studio
cd blender-studio
uv run python tests/smoke.py              # builds and renders a test scene
uv run python tests/break_it.py           # closes Blender mid-scene, cuts the internet, and so on: run before a release
uv run python tests/test_strip.py         # draws the film strip from awkward rolls (no Blender needed)
uv run python tests/motion.py out         # sculpting, people, animation, physics, video
uv run python tests/mcp_client.py         # talks to the server the way an AI app does
uv run python examples/showcase.py out    # renders the three pictures above
uv run blender-studio-mcp                 # runs the server
```

Claude Code users can also copy `skill/blender-studio` into `~/.claude/skills/` for a short workflow reminder.

## Limits

- No brush sculpting: organic shapes come from noise, blobs, skins and cuts.
- `create_human` bodies wear a painted-on outfit and have simple faces. Real clothing and hair need
  MPFB's separately downloaded asset packs, which this does not manage.
- Motion clips are simple procedural loops, not motion capture. For lifelike acting, import a character
  that already has animation.
- No fluid simulation.
- Tested on macOS with Blender 5.2 only.

MIT licence.
