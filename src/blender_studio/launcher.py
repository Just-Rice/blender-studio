"""Finds Blender on any OS, starts it with the bridge loaded, and talks to it over a local socket."""
import glob
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from .blender.studio.words import describe

BRIDGE = Path(__file__).parent / "blender" / "bridge_main.py"
DOWNLOAD_HINT = (
    "Blender was not found. Install it free from https://www.blender.org/download/ "
    "(version 4.2 or newer), or set the BLENDER_PATH environment variable to the Blender program."
)


EXAMPLE_PATH = {"darwin": "/Applications/Blender.app/Contents/MacOS/Blender",
                "win32": r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"}.get(sys.platform, "/usr/bin/blender")


class BlenderError(Exception):
    pass


def find_blender():
    override = os.environ.get("BLENDER_PATH")
    if override:
        override = os.path.expanduser(override)
        if os.path.isdir(override):  # the folder or the Mac app was given instead of the program inside it
            for inside in ("Contents/MacOS/Blender", "blender.exe", "blender"):
                if os.path.isfile(os.path.join(override, inside)):
                    return os.path.join(override, inside)
        elif os.path.exists(override):
            return override
        raise BlenderError(f"BLENDER_PATH points to '{override}', and Blender is not there. Remove BLENDER_PATH from "
                           "the MCP settings to have Blender found automatically, or set it to the Blender program "
                           f"itself, such as {EXAMPLE_PATH}. Then restart this app.")
    candidates = []
    if sys.platform == "darwin":
        candidates += ["/Applications/Blender.app/Contents/MacOS/Blender",
                       os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    elif sys.platform == "win32":
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            candidates += sorted(glob.glob(os.path.join(root, "Blender Foundation", "Blender*", "blender.exe")),
                                 reverse=True)
            candidates.append(os.path.join(root, "Steam", "steamapps", "common", "Blender", "blender.exe"))
    else:
        candidates += ["/usr/bin/blender", "/usr/local/bin/blender", "/snap/bin/blender",
                       "/var/lib/flatpak/exports/bin/org.blender.Blender",
                       os.path.expanduser("~/.local/share/flatpak/exports/bin/org.blender.Blender"),
                       os.path.expanduser("~/.steam/steam/steamapps/common/Blender/blender")]
        candidates += sorted(glob.glob(os.path.expanduser("~/blender-*/blender")), reverse=True)
    for path in candidates:
        if os.path.exists(path):
            return path
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    raise BlenderError(DOWNLOAD_HINT)


def _free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def new_session_dir():
    home = Path(os.environ.get("BLENDER_STUDIO_HOME") or Path.home() / "BlenderStudio")
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    for number in range(1, 100):
        path = home / (stamp if number == 1 else f"{stamp}-{number}")
        try:
            path.mkdir(parents=True)
            return path
        except FileExistsError:  # another chat started in the same second
            continue
    raise BlenderError(f"Could not make a folder for this session in {home}.")


class Blender:
    """One Blender process and the connection to it. Started on first use. If Blender goes away, a new one is
    started in the same session folder and opens the newest saved scene, so at most one step is lost."""

    def __init__(self):
        self.process = None
        self.stream = None
        self.session_dir = None
        self.lock = threading.Lock()

    # --- starting ----------------------------------------------------------

    def _start(self, resume=None):
        attach = os.environ.get("BLENDER_STUDIO_PORT")
        if resume is None:
            self.session_dir = new_session_dir()
        if attach:
            port = int(attach)
        else:
            port = _free_port()
            show_window = os.environ.get("BLENDER_STUDIO_WINDOW", "").lower() in ("1", "true", "yes")
            command = [find_blender()]
            if not show_window:
                command += ["--background", "--factory-startup"]
            command += ["--python", str(BRIDGE), "--", "--port", str(port),
                        "--session-dir", str(self.session_dir), "--watch-stdin"]
            if resume is not None:
                command += ["--resume", str(resume)]
            elif os.environ.get("BLENDER_STUDIO_KEEP_SCENE"):
                command.append("--keep-startup-scene")
            with open(self.session_dir / "blender.log", "ab") as log:
                try:
                    self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=log,
                                                    stderr=subprocess.STDOUT)
                except OSError as exc:
                    raise BlenderError(f"Blender would not start from '{command[0]}' ({exc.strerror}). If BLENDER_PATH "
                                       "is set in the MCP settings, check that it points to the Blender program.")
        deadline = time.time() + 90
        while True:
            try:
                connection = socket.create_connection(("127.0.0.1", port), timeout=2)
                break
            except OSError:
                if self.process and self.process.poll() is not None:
                    raise BlenderError("Blender closed while it was starting. Try once more. If it happens again, open "
                                       "Blender by hand to see whether it runs, and check that it is version 4.2 or "
                                       f"newer. What it said is in {self.session_dir / 'blender.log'}")
                if time.time() > deadline:
                    if attach:
                        raise BlenderError(f"Nothing is answering on port {port}. Start Blender with the bridge on that "
                                           "port, or remove BLENDER_STUDIO_PORT to have Blender started for you.")
                    self.close()
                    raise BlenderError("Blender started but did not answer within 90 seconds. Try once more. If it "
                                       f"happens again, what it said is in {self.session_dir / 'blender.log'}")
                time.sleep(0.3)
        connection.settimeout(1800)
        self.stream = connection.makefile("rwb")

    # --- coming back after a crash -----------------------------------------

    def _roll(self):
        """What the session folder says was saved, or None if nothing was."""
        try:
            return json.loads((self.session_dir / "roll.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return None

    def _recover(self):
        """Start Blender again on the newest saved scene. Returns what was kept, in plain words."""
        self.close()
        self.stream = None
        roll = self._roll()
        if not roll or os.environ.get("BLENDER_STUDIO_PORT"):
            self._start()
            return "Nothing had been saved yet, so the scene is empty."
        for back in range(min(2, roll["at"] + 1)):
            try:
                self._start(resume=back)
            except BlenderError:
                continue
            step = roll["steps"][roll["at"] - back]["did"]
            kept = ("The scene is back at the start, before any change." if step == "started the scene"
                    else f"The scene is back as it was just after this step: {step}.")
            if back:
                kept += f" The step after it would not open, so do it again: {roll['steps'][roll['at']]['did']}."
            return " ".join(filter(None, [kept, _frames_safe(roll["frames"])]))
        lost = self.session_dir
        self._start()
        return (f"The last saved scene would not open, so this is a new, empty one. The pictures and scene files made "
                f"so far are still in {lost}.")

    def _snapped(self, cmd, args):
        """Blender stopped in the middle of a command: bring the scene back and say what to do next."""
        doing = describe(cmd, args)
        if os.environ.get("BLENDER_STUDIO_PORT"):
            self.stream = None
            return BlenderError(f"The Blender you started has closed or stopped answering, during this step: {doing}. "
                                "Start it again with the bridge, then run this step again.")
        kept = self._recover()
        heavy = cmd in ("render", "render_animation")
        return BlenderError(
            f"The film snapped: Blender closed during this step: {doing}. {kept} Run the step again to carry on. "
            "If Blender closes on it twice, " + (
                "use a lower quality or fewer samples, or switch off bloom with set_look(bloom=0)." if heavy
                else "do it a different way or with simpler settings."))

    # --- talking -----------------------------------------------------------

    def call(self, cmd, on_progress=None, **args):
        """Run one command. `on_progress` is called with a share from 0 to 1 while something slow renders.
        If Blender had gone away since the last command, the result carries a `recovered` message."""
        args = {key: value for key, value in args.items() if value is not None}
        recovered = None
        with self.lock:
            if self.stream is None or (self.process and self.process.poll() is not None):
                if self.session_dir is None or not self._roll():
                    self._start()
                else:
                    recovered = f"Blender had closed since the last step, so it was started again. {self._recover()}"
            try:
                self.stream.write(json.dumps({"cmd": cmd, "args": args}).encode() + b"\n")
                self.stream.flush()
                while True:
                    line = self.stream.readline()
                    if not line:
                        raise self._snapped(cmd, args)
                    reply = json.loads(line)
                    if "progress" not in reply:
                        break
                    if on_progress:
                        on_progress(reply["progress"])
            except TimeoutError:
                self.close()
                raise BlenderError(f"Blender did not finish this step within 30 minutes: {describe(cmd, args)}. "
                                   f"{self._recover()} Try it with a lower quality or fewer objects.")
            except OSError:
                raise self._snapped(cmd, args)
        if not reply["ok"]:
            detail = reply["error"]
            if cmd in ("run_python", "raw_python"):
                detail += "\n" + reply.get("traceback", "")
            raise BlenderError(f"{recovered} Then this step failed: {detail}" if recovered else detail)
        result = reply["result"]
        if recovered and isinstance(result, dict):
            result["recovered"] = recovered
        return result

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()


def _frames_safe(frames):
    if not frames:
        return ""
    first, last = frames[0]["frame"], frames[-1]["frame"]
    return f"Frame {first} is safe." if first == last else f"Frames {first} to {last} are safe."
