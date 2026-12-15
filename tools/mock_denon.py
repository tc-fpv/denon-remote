"""Fake Denon AVR: telnet server (default port 23) + live web view (default port 8080).

Run:  py mock_denon.py [--telnet-port 23] [--web-port 8080]
Then open http://localhost:8080 and point the integration at this PC's IP, port 23.

Command formats and replies mirror a real receiver (see probe_results.txt).
In standby it only answers power commands.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CHANNELS = ["FL", "FR", "C", "SW", "SL", "SR"]
# Channels each surround mode uses (CV? only lists these)
MODES = {
    "STEREO": ["FL", "FR", "SW"],
    "DIRECT": ["FL", "FR", "SW"],
    "PURE DIRECT": ["FL", "FR", "SW"],
    "DOLBY DIGITAL": ["FL", "FR", "C", "SW", "SL", "SR"],
    "DTS SURROUND": ["FL", "FR", "C", "SW", "SL", "SR"],
    "MCH STEREO": ["FL", "FR", "C", "SW", "SL", "SR"],
}
PAGE_FILE = pathlib.Path(__file__).with_name("mock_page.html")
CARD_FILE = pathlib.Path(__file__).parent.parent / "custom_components" / "denon_remote" / "www" / "denon-remote-card.js"

# key, query, reply template, set-command prefix, extra reply lines
SETTINGS = [
    ("power", "PW?", "PW{v}", "PW", []),
    ("vol", "MV?", "MV{v}", "MV", ["MVMAX 83"]),
    ("mute", "MU?", "MU{v}", "MU", []),
    ("input", "SI?", "SI{v}", "SI", []),
    ("eco", "ECO?", "ECO{v}", "ECO", []),
    ("tone", "PSTONE CTRL ?", "PSTONE CTRL {v}", "PSTONE CTRL ", []),
    ("bass", "PSBAS ?", "PSBAS {v}", "PSBAS ", []),
    ("tre", "PSTRE ?", "PSTRE {v}", "PSTRE ", []),
    ("dyneq", "PSDYNEQ ?", "PSDYNEQ {v}", "PSDYNEQ ", []),
    ("dynvol", "PSDYNVOL ?", "PSDYNVOL {v}", "PSDYNVOL ", []),
    ("reflev", "PSREFLEV ?", "PSREFLEV {v}", "PSREFLEV ", []),
    ("multeq", "PSMULTEQ: ?", "PSMULTEQ:{v}", "PSMULTEQ:", []),
    ("drc", "PSDRC ?", "PSDRC {v}", "PSDRC ", []),
    ("lfe", "PSLFE ?", "PSLFE {v}", "PSLFE ", []),
    ("cineq", "PSCINEMA EQ. ?", "PSCINEMA EQ.{v}", "PSCINEMA EQ.", []),
    ("swr", "PSSWR ?", "PSSWR {v}", "PSSWR ", []),
]


def param_to_db(p: str) -> float:
    """'50' -> 0.0, '505' -> +0.5, '445' -> -5.5 (Denon CV encoding)."""
    if len(p) == 2:
        return (int(p) * 10 - 500) / 10
    return (int(p) - 500) / 10


def db_to_param(db: float) -> str:
    tenths = int(round(db * 10)) + 500
    return str(tenths // 10) if tenths % 10 == 0 else str(tenths)


class MockDenon:
    def __init__(self) -> None:
        self.mode = "STEREO"
        self.levels = {c: 0.0 for c in CHANNELS}
        self.s = {
            "power": "ON", "vol": "25", "mute": "OFF", "input": "NET", "eco": "AUTO",
            "tone": "OFF", "bass": "50", "tre": "50", "dyneq": "OFF", "dynvol": "OFF",
            "reflev": "0", "multeq": "OFF", "drc": "OFF", "lfe": "00", "cineq": "OFF",
            "swr": "ON",
        }
        self.log: list[dict] = []
        self.lock = threading.Lock()

    @property
    def power(self) -> str:
        return self.s["power"]

    def _log(self, cmd: str, replies: list[str]) -> None:
        with self.lock:
            self.log.append({"t": time.strftime("%H:%M:%S"), "cmd": cmd, "replies": replies})
            del self.log[:-50]

    def handle(self, cmd: str) -> list[str]:
        cmd = cmd.strip()
        out: list[str] = []
        if self.power != "ON" and not cmd.startswith("PW"):
            self._log(cmd, out)  # standby: no answer
            return out
        if cmd == "MS?":
            out = [f"MS{self.mode}"]
        elif cmd.startswith("MS") and cmd[2:] in MODES:
            self.mode = cmd[2:]
            out = [cmd]
        elif cmd == "CV?":
            out = [
                f"CV{c} {db_to_param(self.levels[c])}"
                for c in CHANNELS
                if c in MODES[self.mode]
            ] + ["CVEND"]
        elif cmd.startswith("CV") and " " in cmd:
            ch, _, p = cmd[2:].partition(" ")
            if ch in self.levels and ch in MODES[self.mode] and p.isdigit():
                self.levels[ch] = max(-12.0, min(12.0, param_to_db(p)))
                out = [f"CV{ch} {p}"]
        else:
            for key, query, tpl, prefix, extra in SETTINGS:
                if cmd == query:
                    out = [tpl.format(v=self.s[key]), *extra]
                    break
                if cmd.startswith(prefix) and not cmd.endswith("?") and len(cmd) > len(prefix):
                    self.s[key] = cmd[len(prefix):]
                    out = [tpl.format(v=self.s[key])]
                    break
        self._log(cmd, out)
        return out

    def state(self) -> dict:
        with self.lock:
            log = list(self.log)
        return {
            "power": self.power,
            "settings": dict(self.s),
            "levels": self.levels,
            "mode": self.mode,
            "modes": list(MODES),
            "active": MODES[self.mode],
            "log": log[::-1],
        }

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while data := await reader.readuntil(b"\r"):
                for line in self.handle(data.decode("ascii", "ignore")):
                    writer.write((line + "\r").encode("ascii"))
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()

    async def start_telnet(self, host: str, port: int) -> asyncio.AbstractServer:
        return await asyncio.start_server(self._client, host, port)


CV_RX = re.compile(r"CV(\w+) (\d+)")
MS_RX = re.compile(r"MS(?!\?)(\S.*)")
LIVE_RX = {
    key: re.compile(re.escape(tpl.partition("{v}")[0]) + r"(\S+)" + re.escape(tpl.partition("{v}")[2]))
    for key, _q, tpl, _p, _e in SETTINGS
}
LIVE_QUERIES = ["CV?", "MS?", *(q for _k, q, *_r in SETTINGS)]


class Live:
    """Forwards commands to a REAL receiver and mirrors its state (off by default)."""

    def __init__(self, host: str, port: int = 23) -> None:
        self.host, self.port = host, port
        self.on = False
        self.error: str | None = None
        self.sock: socket.socket | None = None
        self.lock = threading.Lock()
        self.dirty = False
        self.last = 0.0
        self.last_cmd = 0.0
        self.settings: dict[str, str] = {}
        self.levels = {c: 0.0 for c in CHANNELS}
        self.mode = "STEREO"
        self.active = list(CHANNELS)

    def _drop(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None

    def _read(self, idle: float, limit: float = 6.0) -> list[str]:
        buf, end = b"", time.time() + limit
        while time.time() < end:
            self.sock.settimeout(idle)
            try:
                chunk = self.sock.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                raise OSError("receiver closed the connection")
            buf += chunk
        return [x.strip() for x in buf.decode("ascii", "ignore").split("\r") if x.strip()]

    def talk(self, cmds: list[str], idle: float = 0.3, gap: float = 0.05) -> list[str]:
        with self.lock:
            for attempt in (1, 2):
                try:
                    if not self.sock:
                        self.sock = socket.create_connection((self.host, self.port), 3)
                    self._read(0.02, 0.1)  # discard anything stale
                    for c in cmds:
                        self.sock.sendall((c + "\r").encode("ascii"))
                        time.sleep(gap)
                    return self._read(idle)
                except OSError:
                    self._drop()
                    if attempt == 2:
                        raise
        return []

    def _apply(self, lines: list[str], full: bool) -> None:
        levels = {}
        for line in lines:
            m = CV_RX.fullmatch(line)
            if m and m.group(1) in CHANNELS:
                levels[m.group(1)] = param_to_db(m.group(2))
        self.levels.update(levels)
        if full and levels:
            self.active = [c for c in CHANNELS if c in levels]
        for line in lines:
            m = MS_RX.fullmatch(line)
            if m:
                self.mode = m.group(1)
                break
        for key, rx in LIVE_RX.items():
            for line in lines:
                m = rx.fullmatch(line)
                if m:
                    v = m.group(1)
                    if key == "vol" and len(v) == 3 and v.isdigit():
                        v = str(int(v) / 10)
                    self.settings[key] = v
                    break

    def refresh(self) -> None:
        self._apply(self.talk(LIVE_QUERIES), full=True)
        self.error, self.last, self.dirty = None, time.time(), False

    def send(self, cmd: str) -> list[str]:
        lines = self.talk([cmd], idle=0.25)
        self._apply(lines, full=False)
        self.dirty, self.last_cmd = True, time.time()
        return lines

    def set_on(self, on: bool) -> None:
        if not on:
            self.on = False
            with self.lock:
                self._drop()
            return
        try:
            self.refresh()
        except OSError:
            with self.lock:
                self._drop()
            raise
        self.on = True


def live_loop(live: Live) -> None:
    while True:
        time.sleep(0.5)
        if not live.on:
            continue
        now = time.time()
        if (live.dirty and now - live.last_cmd > 1.0) or now - live.last > 5:
            try:
                live.refresh()
            except OSError as e:
                live.error, live.last, live.dirty = str(e), now, False


def start_web(mock: MockDenon, live: Live, host: str, port: int) -> ThreadingHTTPServer:
    def full_state() -> dict:
        s = mock.state()
        if live.on:
            settings = {**mock.s, **live.settings}
            s.update(power=settings["power"], settings=settings, levels=dict(live.levels),
                     mode=live.mode, active=list(live.active))
            if live.mode not in s["modes"]:
                s["modes"] = [*s["modes"], live.mode]
        s.update(live=live.on, live_host=live.host, live_error=live.error)
        return s

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/state":
                body, ctype = json.dumps(full_state()).encode(), "application/json"
            elif self.path.split("?")[0] == "/card.js":
                body, ctype = CARD_FILE.read_bytes(), "text/javascript; charset=utf-8"
            else:
                body, ctype = PAGE_FILE.read_bytes(), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(n))
            except Exception:
                data = {}
            if self.path == "/live":
                try:
                    live.set_on(bool(data.get("on")))
                    res = {"ok": True}
                except OSError as e:
                    res = {"ok": False, "error": f"{live.host}: {e}"}
                body = json.dumps(res).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            cmd = data.get("command", "")
            if live.on:
                try:
                    mock._log("[live] " + cmd, live.send(cmd))
                except OSError as e:
                    live.error = str(e)
                    mock._log("[live] " + cmd, ["ERROR " + str(e)])
            else:
                mock.handle(cmd)
            self.send_response(204)
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer((host, port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--telnet-port", type=int, default=23)
    ap.add_argument("--web-port", type=int, default=8080)
    ap.add_argument("--live-host", default="192.168.0.46", help="real receiver used by the Live toggle")
    ap.add_argument("--live-port", type=int, default=23)
    a = ap.parse_args()
    mock = MockDenon()
    await mock.start_telnet("0.0.0.0", a.telnet_port)
    live = Live(a.live_host, a.live_port)
    threading.Thread(target=live_loop, args=(live,), daemon=True).start()
    start_web(mock, live, "0.0.0.0", a.web_port)
    print(f"Mock Denon: telnet :{a.telnet_port}, web view http://localhost:{a.web_port}  (Ctrl+C to stop)")
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
