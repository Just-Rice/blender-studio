---
name: blender-studio
description: Make 3D art, renders, product shots, low-poly scenes or 3D models with Blender through the blender-studio MCP tools. Use whenever the user asks for a 3D picture, render, model or .glb/.blend file.
---

# Blender Studio

The `blender-studio` MCP tools drive a real copy of Blender, which starts by itself on the first call.

1. Call `design_guide` once and follow it. It holds the rules for shape, materials, lighting, camera and look.
2. Decide a palette, a real-world size and a mood before building anything.
3. Build the subject: `create_object`, `import_asset`, and `run_python` for custom shapes. Use
   `create_rock`, `create_terrain`, `create_blob`, `create_limbs`, `sculpt` and `boolean` for organic
   forms, and `create_character` or `create_human` for people.
4. Finish it: `apply_material`, `add_polish`, `add_backdrop`.
5. Stage it: `studio_lighting`, `frame_camera`, `set_look`.
6. `scene_check`, then `render_preview`, and look at the picture critically. Use `contact_sheet` for anything
   made of several parts. Fix and repeat; expect three to six rounds. Give every render a short `note`
   saying what you changed; it goes under that frame on the film strip.
7. For motion, add `animate`, `animate_character` or `drop_objects`, check a few moments with
   `render_preview(at_seconds=...)`, then `render_animation` for the video.
8. `render_final` once the preview is right, then `film_strip(keeper=N)` with the frame you chose. Show the
   strip, say where the picture was saved, and say they can go back to any frame by its number. Offer
   `open_in_blender` or `export_model` if they want to keep working on it.

## Talking about the work

- Every render is a numbered frame. Use the numbers: "Frame 3 is brighter. I'm keeping it."
- Before a slow render, say so: "Frame 4 is developing. I'll check it before I show you."
- When someone changes their mind: `undo` for the last step, `redo` to bring it back, `go_to_frame` for a
  whole earlier picture. Then say where they are and what is still there: "Back on frame 2. Frames 3 and 4
  are still on the roll."
- If a message says the film snapped, Blender closed and the scene is already back. Say what was kept, redo
  the lost step and carry on: "Blender closed after frame 3. Your frames are safe. I'm redoing the last step."

Never report a scene as finished without having looked at a render of it.
