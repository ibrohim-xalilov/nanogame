"""A tiny HTTP + WebSocket server (stdlib only) that connects nanogame to its browser page.

It listens on 127.0.0.1 only. Any site open in the browser can still try to reach it, so the
Host and Origin headers must be the page's own, and of the game's folder only pictures and
sounds are served.
"""

import base64
import hashlib
import http.server
import json
import os
import socket
import socketserver
import struct
import sys
import threading
import time
from urllib.parse import unquote

PORT = 8765
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
MAX_MESSAGE = 1 << 20
_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

# Not the mimetypes module: on Windows it reads the registry, which other programs change
PAGE_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
              ".js": "text/javascript; charset=utf-8"}
FILE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
              ".webp": "image/webp", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg"}


class Hub:
    """The connected pages. Their messages go to on_message (on a server thread)."""

    def __init__(self, files_dir, on_message):
        self.files_dir = os.path.realpath(files_dir)
        self.on_message = on_message
        self.port = None
        self.left = None      # when the last page went away; None: one is open, or none came yet
        self._server = None
        self._clients = []
        self._lock = threading.Lock()

    def start(self, port=None):
        """Serves in a thread and returns the address. With `port`, waits for exactly that one
        (a restart: the previous run is letting it go); without, takes the first free one."""
        deadline = time.monotonic() + 5
        ports = [port] if port else list(range(PORT, PORT + 20))
        while self._server is None:
            for p in ports:
                try:
                    self._server = _Server(("127.0.0.1", p), _handler(self))
                    self.port = p
                    break
                except OSError:
                    continue
            else:
                if not port or time.monotonic() > deadline:
                    raise RuntimeError("no free port for the game page (%d-%d)" % (ports[0], ports[-1]))
                time.sleep(0.05)
        threading.Thread(target=self._server.serve_forever, args=(0.1,), name="nanogame-server", daemon=True).start()
        return "http://127.0.0.1:%d/" % self.port

    def close(self):
        """Lets the port go. The page notices and waits for the next run."""
        self._server.shutdown()
        self._server.server_close()
        with self._lock:
            clients, self._clients = self._clients, []
        for c in clients:
            c.close()

    def send(self, msg):
        data = _frame(json.dumps(msg, separators=(",", ":")).encode("utf-8"))
        with self._lock:
            clients = list(self._clients)
        for c in clients:
            try:
                c.send(data)
            except OSError:
                self._drop(c)

    def _add(self, c):
        with self._lock:
            self._clients.append(c)
            self.left = None

    def _drop(self, c):
        with self._lock:
            if c in self._clients:
                self._clients.remove(c)
                if not self._clients:
                    self.left = time.monotonic()


class _Client:
    def __init__(self, sock):
        self.sock = sock
        self._lock = threading.Lock()

    def send(self, data):
        with self._lock:
            self.sock.sendall(data)

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def _frame(payload, opcode=1):
    n = len(payload)
    if n < 126:
        head = struct.pack("!BB", 0x80 | opcode, n)
    elif n < 65536:
        head = struct.pack("!BBH", 0x80 | opcode, 126, n)
    else:
        head = struct.pack("!BBQ", 0x80 | opcode, 127, n)
    return head + payload


def _read_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError
        buf += chunk
    return buf


def _read_message(sock):
    """(opcode, payload) of one frame from the page (a browser always masks)."""
    b1, b2 = _read_exact(sock, 2)
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack("!H", _read_exact(sock, 2))[0]
    elif n == 127:
        n = struct.unpack("!Q", _read_exact(sock, 8))[0]
    if n > MAX_MESSAGE or not b2 & 0x80:
        raise ConnectionError
    mask = _read_exact(sock, 4)
    data = bytearray(_read_exact(sock, n))
    for i in range(n):
        data[i] ^= mask[i & 3]
    return b1 & 0x0F, bytes(data)


def _handler(hub):
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _own(self):
            """Whether the request comes from the game page itself, not from another site."""
            hosts = ["127.0.0.1:%d" % hub.port, "localhost:%d" % hub.port]
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (origin is None or origin in ["http://" + h for h in hosts])

        def do_GET(self):
            if not self._own():
                return self.send_error(403)
            path = unquote(self.path.split("?", 1)[0])
            if path == "/ws":
                return self._websocket()
            if path.startswith("/file/"):
                base, rel, types = hub.files_dir, path[len("/file/"):], FILE_TYPES
            else:
                base, rel, types = os.path.realpath(WEB_DIR), path.lstrip("/") or "index.html", PAGE_TYPES
            full = os.path.realpath(os.path.join(base, rel))
            kind = types.get(os.path.splitext(full)[1].lower())
            if kind is None or not full.startswith(os.path.join(base, "")) or not os.path.isfile(full):
                return self.send_error(404)
            with open(full, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _websocket(self):
            key = self.headers.get("Sec-WebSocket-Key")
            if not key or not self.headers.get("Origin"):
                return self.send_error(400)
            accept = base64.b64encode(hashlib.sha1((key + _GUID).encode()).digest()).decode()
            self.send_response(101)
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", accept)
            self.end_headers()
            self.wfile.flush()
            self.close_connection = True
            sock = self.connection
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            client = _Client(sock)
            hub._add(client)
            try:
                hub.on_message({"t": "_open"})
                while True:
                    opcode, data = _read_message(sock)
                    if opcode == 8:
                        break
                    if opcode == 9:
                        client.send(_frame(data, 10))
                    elif opcode == 1:
                        hub.on_message(json.loads(data))
            except (OSError, ValueError):
                pass
            finally:
                hub._drop(client)

    return Handler


class _Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    # Not HTTPServer: it asks the network for the name of this computer, and on macOS that can take
    # half a minute before the game opens
    daemon_threads = True
    # On Windows SO_REUSEADDR lets two programs share the port
    allow_reuse_address = sys.platform != "win32"

    def handle_error(self, request, client_address):
        pass   # the page went away in the middle of a request
