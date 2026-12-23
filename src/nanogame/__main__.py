"""python -m nanogame check game.py ...    plays games without a window and reports errors

Each game runs 900 frames as fast as it can, with a fake player that taps, swipes, presses keys
and tilts. To play a game yourself: python game.py
"""

import argparse
import glob
import os
import sys
import traceback

import nanogame


def check(path, frames=900, backend=None):
    """Plays one game in this process. Returns (error or None, frames played, how it ended).
    backend: instead of a Headless one that plays so many frames."""
    path = os.path.abspath(path)
    rt = nanogame._rt
    for thing in (rt, nanogame.touch, nanogame.keys, nanogame.tilt):
        thing.__init__()
    nanogame._every.clear()
    folder, old_folder, old_path = os.path.dirname(path), os.getcwd(), list(sys.path)
    names = {"__name__": "__main__", "__file__": path, "__builtins__": __builtins__}
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
        rt.attach(backend or nanogame.Headless(frames), folder, source)
        rt.game_globals = names
        os.chdir(folder)
        sys.path.insert(0, folder)
        exec(compile(source, path, "exec"), names)
        rt.finish()
        return None, rt.ticks, "ended"
    except nanogame._Done:
        return None, rt.ticks, "still running"
    except SystemExit:
        return None, rt.ticks, "exit"
    except Exception:
        return traceback.format_exc(), rt.ticks, "error"
    finally:
        os.chdir(old_folder)
        sys.path[:] = old_path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m nanogame", description="Tools for nanogame games.")
    parser.add_argument("--version", action="version", version="nanogame " + nanogame.__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("check", help="play games without a window and report errors")
    c.add_argument("files", nargs="+", help="game files (*.py)")
    c.add_argument("--frames", type=int, default=900, help="how long to play each one (60 frames = 1 second)")
    args = parser.parse_args(argv)

    paths = [p for pattern in args.files for p in (sorted(glob.glob(pattern)) or [pattern])]
    failed = 0
    for p in paths:
        error, ticks, how = check(p, args.frames)
        print("%-24s %5d frames  %s" % (os.path.basename(p), ticks, "ERROR" if error else how))
        if error:
            failed += 1
            print("    " + error.rstrip().replace("\n", "\n    "))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
