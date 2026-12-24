"""Says what a change did in a few plain words, for undo, crash messages and the film strip."""

# Filled in from the command's own arguments, plus `name` from its result when it made something new.
PHRASES = {
    "new_scene": "cleared the scene",
    "create_object": "added a {kind} named {name}",
    "transform_object": "moved or resized {name}",
    "delete_objects": "deleted {names}",
    "run_python": "ran custom Python",
    "import_model": "imported {name}",
    "import_asset": "added the {asset_id} model",
    "create_rock": "added a rock named {name}",
    "create_terrain": "added terrain named {name}",
    "create_blob": "added a soft shape named {name}",
    "create_limbs": "added a skinned shape named {name}",
    "sculpt": "reshaped {objects}",
    "boolean": "cut {target} with {cutter}",
    "create_character": "added a character named {name}",
    "create_human": "added a person named {name}",
    "pose_character": "posed {character}",
    "animate_character": "made {character} {clip}",
    "play_animation": "played the clip {clip} on {target}",
    "animate": "added {kind} motion",
    "drop_objects": "dropped {objects}",
    "drape_cloth": "draped a cloth",
    "clear_animation": "removed motion",
    "set_time": "moved to another moment",
    "apply_material": "made {objects} {preset}",
    "apply_texture": "covered {objects} in {asset_id}",
    "add_polish": "softened the edges",
    "add_backdrop": "set a {style} backdrop",
    "studio_lighting": "lit it with {style}",
    "frame_camera": "framed a {shot} shot",
    "set_look": "set the {preset} look",
    # Not changes, but Blender can stop in the middle of them too.
    "render": "rendered a {quality} picture",
    "render_animation": "rendered the video",
    "contact_sheet": "rendered five angles",
}
# What a command falls back on when the caller leaves a value out.
DEFAULTS = {"style": {"add_backdrop": "cyclorama", "studio_lighting": "three_point"}, "shot": "three_quarter",
            "preset": "product_clean", "quality": "preview", "objects": "everything"}


def _plain(value):
    if isinstance(value, (list, tuple)):
        items = [str(item) for item in value]
        return ", ".join(items[:3]) + (f" and {len(items) - 3} more" if len(items) > 3 else "")
    return str(value)


def describe(command, args, result=None):
    phrase = PHRASES.get(command)
    if phrase is None:
        return command.replace("_", " ")
    made = result if isinstance(result, dict) else {}

    class Values(dict):
        def __missing__(self, key):
            fallback = DEFAULTS.get(key)
            if isinstance(fallback, dict):
                fallback = fallback.get(command)
            return fallback or "something"

    values = Values({key: _plain(value) for key, value in args.items() if value not in (None, [], "")})
    if isinstance(made.get("name"), str):
        values["name"] = made["name"]
    for key in ("style", "shot", "preset", "kind"):
        if key in values or key in DEFAULTS:
            values[key] = values[key].replace("_", " ")
    return phrase.format_map(values)
