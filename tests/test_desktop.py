"""`python game.py` from the outside: a real process, and this test as its browser page."""

import base64
import http.client
import json
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from nanogame import _server

GAME = """from nanogame import *
ball = circle(100, 100, 20, "%s")
print("hello")
while frame():
    ball.x += 1
"""


class Page:
    """The browser page: a WebSocket that collects the messages."""

    def __init__(self, port, origin=None, height=700):
        self.sock = socket.create_connection(("127.0.0.1", port), 5)
        self.sock.settimeout(15)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((
            "GET /ws HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nOrigin: %s\r\nUpgrade: websocket\r\n"
            "Connection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: %s\r\n\r\n"
            % (port, origin or "http://127.0.0.1:%d" % port, key)).encode())
        self.file = self.sock.makefile("rb")
        self.status = int(self.file.readline().split()[1])
        while self.file.readline() not in (b"\r\n", b""):
            pass
        if self.status == 101:
            self.send({"t": "size", "h": height})

    def send(self, m):
        data = json.dumps(m).encode()
        assert len(data) < 126
        self.sock.sendall(bytes([0x81, 0x80 | len(data)]) + b"\0\0\0\0" + data)

    def read(self):
        head = self.file.read(2)
        if len(head) < 2:
            raise ConnectionError
        n = head[1] & 127
        if n == 126:
            n = struct.unpack("!H", self.file.read(2))[0]
        elif n == 127:
            n = struct.unpack("!Q", self.file.read(8))[0]
        return json.loads(self.file.read(n))

    def until(self, kind, test=lambda m: True, seconds=15):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            m = self.read()
            if m["t"] == kind and test(m):
                return m
        raise AssertionError("no %r message" % kind)

    def close(self):
        self.file.close()
        self.sock.close()


class Desktop(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "game.py")

    def write(self, source):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(source)

    def run_game(self, source):
        self.write(source)
        env = dict(os.environ, NANOGAME_NO_BROWSER="1", PYTHONIOENCODING="utf-8")
        env.pop("NANOGAME_PORT", None)
        self.process = subprocess.Popen([sys.executable, os.path.basename(self.path)], cwd=self.folder, env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(self.end)
        self.output = []
        self.reader = threading.Thread(target=lambda: self.output.extend(self.process.stdout), daemon=True)
        first = self.process.stdout.readline()
        self.reader.start()
        port = re.search(r"127\.0\.0\.1:(\d+)", first)
        self.assertTrue(port, first)
        self.port = int(port.group(1))
        return self.page()

    def end(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.reader.join(8)     # a run started by it exits by itself: its page is gone
        self.process.stdout.close()

    def page(self, **options):
        page = Page(self.port, **options)
        self.addCleanup(page.close)
        return page

    def color(self, page, color):
        return page.until("frame", lambda m: m["objs"] and m["objs"][0]["c"] == color)

    def next_run(self, color):
        """The page after a restart: like the real one, it connects again whenever it is cut off."""
        end = time.monotonic() + 15
        while time.monotonic() < end:
            try:
                page = self.page()
                self.color(page, color)
                return page
            except (OSError, IndexError):
                time.sleep(0.1)
        raise AssertionError("the game did not come back: " + "".join(self.output))

    def test_plays_and_exits_when_the_page_is_closed(self):
        page = self.run_game(GAME % "#ff0000")
        self.assertEqual(page.until("config")["file"], "game.py")
        self.assertEqual(page.until("print")["s"], "hello")
        x = self.color(page, "#ff0000")["objs"][0]["x"]
        page.until("frame", lambda m: m["objs"][0]["x"] > x + 10)
        page.close()
        self.assertEqual(self.process.wait(10), 0)

    def test_saving_and_run_again_start_it_again(self):
        page = self.run_game(GAME % "#ff0000")
        self.color(page, "#ff0000")
        self.write(GAME % "#00ff00")
        page = self.next_run("#00ff00")
        self.write(GAME % "#0000ff")
        page = self.next_run("#0000ff")
        page.until("frame", lambda m: m["n"] > 60)
        page.send({"t": "restart"})
        with self.assertRaises(OSError):
            page.until("never")
        page = self.next_run("#0000ff")
        self.assertLess(self.color(page, "#0000ff")["n"], 60)
        page.close()
        self.assertEqual(self.process.wait(10), 0)

    def test_a_typo_is_shown_and_the_next_save_plays(self):
        page = self.run_game(GAME % "#ff0000")
        self.color(page, "#ff0000")
        self.write("from nanogame import *\ncircle(1, 2\n")
        self.assertIn("SyntaxError", page.until("error")["text"])
        self.write(GAME % "#00ff00")
        self.next_run("#00ff00")

    def test_error_names_the_line(self):
        page = self.run_game("from nanogame import *\ncircle(1, 2, 3)\nframe()\nboom\n")
        error = page.until("error")
        self.assertEqual(error["line"], 4)
        self.assertIn("Line 4: boom\nNameError", error["text"])
        self.color(self.page(), "#ffffff")      # a new page still gets the last picture

    def test_error_before_drawing_waits_for_a_better_file(self):
        page = self.run_game(GAME % "#ff0000")
        self.color(page, "#ff0000")
        self.write("boom\n")
        time.sleep(2)
        self.assertIsNone(self.process.poll())
        self.write(GAME % "#00ff00")
        self.next_run("#00ff00")

    def test_stop_ends_a_loop_that_never_draws(self):
        page = self.run_game("from nanogame import *\ncircle(1, 2, 3)\nwhile True:\n    pass\n")
        page.until("frame")
        page.send({"t": "stop"})
        page.until("stopped")
        page.close()
        self.assertEqual(self.process.wait(10), 0)

    def test_the_end_plays_the_last_animation(self):
        page = self.run_game("from nanogame import *\nc = circle(0, 50, 3)\nc.glide(300, 50, 0.3)\n")
        page.until("ended")
        self.assertEqual(self.color(self.page(), "#ffffff")["objs"][0]["x"], 300)

    def get(self, path, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.putrequest("GET", path, skip_host=True)
        c.putheader("Host", host or "127.0.0.1:%d" % self.port)
        c.endheaders()
        r = c.getresponse()
        r.read()
        c.close()
        return r.status

    def test_only_the_page_and_only_pictures_and_sounds(self):
        page = self.run_game(GAME % "#ff0000")
        self.color(page, "#ff0000")
        for name in ("a b.png", "secret.txt"):
            with open(os.path.join(self.folder, name), "wb") as f:
                f.write(b"x")
        self.assertEqual(self.get("/"), 200)
        self.assertEqual(self.get("/app.js"), 200)
        self.assertEqual(self.get("/file/a%20b.png"), 200)
        self.assertEqual(self.get("/file/secret.txt"), 404)
        self.assertEqual(self.get("/file/game.py"), 404)
        self.assertEqual(self.get("/../_server.py"), 404)
        self.assertEqual(self.get("/file/..%2f..%2fx.png"), 404)
        self.assertEqual(self.get("/", host="evil.example"), 403)
        self.assertEqual(self.page(origin="http://evil.example").status, 403)

    def test_starts_without_asking_for_the_name_of_the_computer(self):
        """The answer comes from the network, and on a Mac it can take half a minute."""
        hub = _server.Hub(self.folder, lambda m: None)
        with mock.patch("socket.getfqdn", side_effect=AssertionError("asked for the name")):
            hub.start()
        hub.close()

    def test_two_games_at_once(self):
        page = self.run_game(GAME % "#ff0000")
        self.color(page, "#ff0000")
        first, port = self.process, self.port
        self.path = os.path.join(self.folder, "other.py")   # writing game.py would restart the first
        self.color(self.run_game(GAME % "#00ff00"), "#00ff00")
        self.assertNotEqual(self.port, port)
        first.kill()
        first.wait()


if __name__ == "__main__":
    unittest.main()
