"""nanogame on a computer: `python game.py` shows the game in a browser page.

Nothing happens on import. The first thing drawn opens the page (see _Runtime.ensure_open);
from then on:

- the program ends, or stops with an error: the last picture stays, until the page is closed;
- the page is closed: the process exits;
- "Run again", or the game's file is saved: the game starts again in a new process, on the same
  port, so the open page picks it up. The first process stays as the parent of those runs,
  because the terminal is waiting for it.
"""

import ctypes
import os
import signal
import subprocess
import sys
import threading
import time
import traceback
import webbrowser

from . import _server

RESTART = 75                 # exit code of a run that asks its parent for another one
PORT_ENV = "NANOGAME_PORT"      # set for a run that has a parent: the port the page is on
NO_BROWSER = "NANOGAME_NO_BROWSER"
PAGE_SECONDS = 60            # how long a restarted game waits for the page
GONE_SECONDS = 3             # no page for this long: it was closed, not reloaded


class _Stop(BaseException):
    """Raised in the program's thread to end it (■, or before another run)."""


def attach(rt):
    main = sys.modules.get("__main__")
    path = getattr(main, "__file__", None)
    path = os.path.abspath(path) if path and os.path.isfile(path) else None
    rt.attach(Desktop(path), os.path.dirname(path) if path else os.getcwd(), _read(path) if path else "")


def _read(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8", "replace")


class Desktop:
    realtime = True
    autoflush = True
    hints = True

    def __init__(self, path):
        self.path = path            # None: typed into the Python shell, there is no file to run again
        self.cwd = os.getcwd()
        self.rt = None
        self.hub = None
        self.halted = False
        self.failed = None          # the error the page shows
        self.over = False
        self.autoreload = True
        self._once = threading.Lock()

    # -- what nanogame calls

    def open(self, rt):
        from . import _uses_keys, __version__
        self.rt = rt
        self.config = {"t": "config", "file": os.path.basename(self.path or "nanogame"),
                       "keys": _uses_keys(rt.source), "web": __version__}
        port = int(os.environ.get(PORT_ENV, 0))
        self.hub = _server.Hub(rt.files_dir, self._on_message)
        url = self.hub.start(port or None)
        self._hook()
        if not port:
            print("nanogame: %s  (close the page or press Ctrl+C to stop)" % url, flush=True)
        sys.stdout = _Tee(sys.stdout, rt, False)
        # A page that is already open connects by itself in a moment
        if not rt.ready.wait(3 if port else 1) and not os.environ.get(NO_BROWSER):
            webbrowser.open(url)
        if not rt.ready.wait(PAGE_SECONDS if port else None):
            _exit(0)                # nobody is watching any more (the terminal was closed, say)
        threading.Thread(target=self._watch, name="nanogame-watch", daemon=True).start()

    def frame(self, rt):
        while self.halted and threading.current_thread() is threading.main_thread():
            time.sleep(0.1)     # the program caught _Stop: it goes no further than this
        self.hub.send(rt.scene())

    def event(self, msg):
        self.hub.send(msg)

    def poll(self):
        return []               # the page's messages come on the server's thread: rt.receive

    # -- the page

    def _on_message(self, m):
        t = m.get("t")
        if t == "_open":
            self.hub.send(self.config)
            if self.rt.ready.is_set():
                self.hub.send(self.rt.scene())
            if self.failed:
                self.hub.send(self.failed)
            elif self.halted or self.over:
                self.hub.send({"t": "stopped" if self.halted else "ended"})
        elif t == "restart":
            # Not on this thread: it belongs to the connection that is about to be closed
            threading.Thread(target=self.restart, daemon=True).start()
        elif t == "stop":
            self._halt()
            self.hub.send({"t": "stopped"})
        elif t == "autoreload":
            self.autoreload = bool(m["on"])
        else:
            self.rt.receive(m)

    # -- the end of the program

    def _hook(self):
        if threading.current_thread() is threading.main_thread():
            # Ctrl+C ends the process at once, also when the program is over and only the page is left
            if signal.getsignal(signal.SIGINT) is signal.default_int_handler and self.path:
                signal.signal(signal.SIGINT, signal.SIG_DFL)
        self._old_hook = sys.excepthook
        sys.excepthook = self._on_error
        if self.path:
            # Not a daemon: Python waits for it, and it waits for the page
            threading.Thread(target=self._keep, name="nanogame-keep").start()

    def _on_error(self, kind, exc, tb):
        if issubclass(kind, _Stop):
            return
        self._old_hook(kind, exc, tb)
        self._show_error(exc)

    def _show_error(self, exc):
        """The error on the page, as a learner should see it: only the lines of their own file."""
        lines, last = [], None
        if isinstance(exc, SyntaxError):
            last = exc.lineno
            lines.append("Line %s: %s" % (last, (exc.text or "").strip()))
            message = exc.msg
        else:
            message = str(exc)
            frames = [f for f in traceback.extract_tb(exc.__traceback__)
                      if self.path and os.path.abspath(f.filename) == self.path]
            lines += ["Line %d: %s" % (f.lineno, (f.line or "").strip()) for f in frames[-3:]]
            last = frames[-1].lineno if frames else None
        lines.append("%s: %s" % (type(exc).__name__, message))
        self.rt.ended = True
        self.failed = {"t": "error", "text": "\n".join(lines), "line": last}
        self.hub.send(self.rt.scene())
        self.hub.send(self.failed)

    def _keep(self):
        threading.main_thread().join()
        if not self.halted and not self.failed:
            self.rt.finish()        # its last animations still play
            self.over = True
            self.hub.send({"t": "ended"})
        while True:
            time.sleep(1)           # _watch ends the process

    def _halt(self):
        if self.halted:
            return
        self.halted = self.rt.ended = True
        ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_ulong(threading.main_thread().ident), ctypes.py_object(_Stop))

    # -- watching the page and the file; running again

    def _watch(self):
        saved = _mtime(self.path)
        while True:
            time.sleep(0.25)
            left = self.hub.left
            if left is not None and time.monotonic() - left > GONE_SECONDS and self.path:
                _exit(0)
            now = _mtime(self.path)
            if now is None or now == saved:
                continue
            saved = now
            if not self.autoreload:
                continue
            time.sleep(0.1)         # the editor may still be writing
            try:
                compile(_read(self.path), self.path, "exec")
            except (SyntaxError, ValueError) as e:
                self._halt()        # stay here and show it; the next save tries again
                self._show_error(e)
                continue
            except OSError:
                continue
            self.restart()

    def restart(self):
        if not self.path or not self._once.acquire(blocking=False):
            return
        if os.environ.get(PORT_ENV):
            _exit(RESTART)
        self._halt()
        port = self.hub.port
        self.hub.close()
        _exit(self._run_again(port))

    def _run_again(self, port):
        """The first process, from the first restart on: it only starts the runs."""
        env = dict(os.environ, **{PORT_ENV: str(port)})
        while True:
            before = _mtime(self.path)
            code = subprocess.call([sys.executable] + sys.orig_argv[1:], env=env, cwd=self.cwd)
            if code == RESTART:
                continue
            if code == 0:
                return 0
            # It stopped before it drew anything (Python has printed why): wait for a better one
            print("nanogame: fix it and save the file, the game will start again", file=sys.__stderr__, flush=True)
            while _mtime(self.path) in (None, before):
                time.sleep(0.25)
            time.sleep(0.1)


def _mtime(path):
    try:
        return os.stat(path).st_mtime_ns if path else None
    except OSError:
        return None


def _exit(code):
    for s in (sys.stdout, sys.stderr):
        try:
            s.flush()
        except (OSError, ValueError, AttributeError):
            pass
    os._exit(code)


class _Tee:
    """print() goes to the terminal and to the page's console."""

    def __init__(self, stream, rt, err):
        self._stream, self._rt, self._err = stream, rt, err

    def write(self, s):
        n = self._stream.write(s)
        if s:
            self._rt.send({"t": "print", "s": s, "err": self._err})
        return n

    def writelines(self, lines):
        for s in lines:
            self.write(s)

    def __getattr__(self, name):
        return getattr(self._stream, name)
