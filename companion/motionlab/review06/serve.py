"""Loopback-only screening room. Serve a fixed catalog. Only the review file is writable."""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import math
import os
import re
import threading
from urllib.parse import urlsplit, unquote
import urllib.request
import webbrowser

HERE = Path(__file__).resolve().parent
LIBRARY = HERE.parents[1] / "artifacts" / "原创日常动作库-06"
FORMAT = "xiaokeai-review-06"
HOST = "127.0.0.1"
PORT = 18306
TAGS = ["动作僵硬", "节奏突兀", "手势不清", "穿模", "重心不稳"]


def checked(value, clip):
    if not isinstance(value, dict):
        raise ValueError("Bad record")
    if not all(isinstance(value.get(k), bool) for k in ("seen", "flagged")):
        raise ValueError("Bad status")
    note, tags = value.get("note", ""), value.get("tags", [])
    sec = value.get("atSec", 0)
    if not isinstance(note, str) or len(note) > 500 or not isinstance(tags, list) or len(tags) > len(TAGS):
        raise ValueError("Bad note")
    if not all(t in TAGS for t in tags) or not isinstance(sec, (int, float)) or not math.isfinite(sec):
        raise ValueError("Bad timing")
    if not 0 <= sec <= clip["frames"] / 30 + .1:
        raise ValueError("Bad timestamp")
    return dict(key=clip["key"], title=clip["title"], group=clip["group"], hash=clip["hash"],
                seen=value["seen"], flagged=value["flagged"], atSec=round(sec, 3),
                tags=list(dict.fromkeys(tags)), note=note)


class ScreeningRoom(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, record_dir):
        self.catalog = {c["key"]: c for c in json.loads((LIBRARY / "审片素材/片单.json").read_bytes())}
        self.media = {}
        for c in self.catalog.values():
            path = (LIBRARY / c["src"]).resolve()
            if path.suffix != ".mp4" or not path.is_relative_to(LIBRARY.resolve()):
                raise ValueError("Invalid media path")
            self.media["/" + c["src"]] = path
        self.record = record_dir / "动作审核.json"
        self.lock = threading.Lock()
        self.health = {"service": FORMAT}
        super().__init__((HOST, port), ScreenRequest)
        self.address = f"http://{HOST}:{self.server_port}"

    def load(self):
        if not self.record.exists():
            return dict(format=FORMAT, current="001", entries={})
        doc = json.loads(self.record.read_bytes())
        if doc.get("format") != FORMAT or not isinstance(doc.get("entries"), dict):
            raise ValueError("Unrecognized data")
        return doc

    def apply(self, payload):
        if not isinstance(payload, dict) or payload.get("format") != FORMAT:
            raise ValueError("Wrong catalog")
        patch = payload.get("entries", {})
        if not isinstance(patch, dict) or any(k not in self.catalog for k in patch):
            raise ValueError("Unknown motion")
        clean = {k: checked(value, self.catalog[k]) for k, value in patch.items()}
        with self.lock:
            doc = self.load()
            if "current" in payload:
                if payload["current"] not in self.catalog:
                    raise ValueError("Unknown motion")
                doc["current"] = payload["current"]
            doc["entries"].update(clean)
            self.record.parent.mkdir(parents=True, exist_ok=True)
            temp = self.record.with_suffix(".json.tmp")
            temp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            os.replace(temp, self.record)


class ScreenRequest(BaseHTTPRequestHandler):
    server: ScreeningRoom

    def log_message(self, *args):
        pass

    def allowed(self):
        return self.headers.get("Host") == f"{HOST}:{self.server.server_port}"

    def headers_for(self, status, mime, length):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "private, max-age=3600" if mime == "video/mp4" else "no-store")

    def reply(self, status, obj, mime="application/json; charset=utf-8"):
        data = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.headers_for(status, mime, len(data))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Origin") != self.server.address or
                self.headers.get_content_type() != "application/json" or self.path != "/api/review"):
            return self.reply(403, {})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1024 * 1024:
                return self.reply(413, {})
            self.server.apply(json.loads(self.rfile.read(length)))
        except (ValueError, TypeError, OverflowError):
            return self.reply(400, {})
        except OSError:
            return self.reply(500, {})
        self.reply(200, {"saved": True})

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {})
        name = unquote(urlsplit(self.path).path)
        try:
            if name == "/":
                html = (LIBRARY / "动作审片.html").read_bytes()
                return self.reply(200, html.replace(b'data-mode="file"', b'data-mode="server"', 1),
                                  "text/html; charset=utf-8")
            if name == "/api/health":
                return self.reply(200, self.server.health)
            if name == "/api/review":
                with self.server.lock:
                    doc = self.server.load()
                return self.reply(200, doc)
            path = self.server.media.get(name)
            if path is None or not path.is_file():
                return self.reply(404, {})
            size = path.stat().st_size
            start, end = 0, size - 1
            req = self.headers.get("Range")
            if req:
                match = re.fullmatch(r"bytes=(\d*)-(\d*)", req)
                if not match or not any(match.groups()):
                    return self.reply(416, {})
                left, right = match.groups()
                if not left:
                    start = max(0, size - int(right))
                else:
                    start = int(left)
                    if right:
                        end = min(end, int(right))
                if start > end:
                    self.headers_for(416, "video/mp4", 0)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
            remaining = end - start + 1
            self.headers_for(206 if req else 200, "video/mp4", remaining)
            self.send_header("Accept-Ranges", "bytes")
            if req:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            if self.command != "HEAD":
                with path.open("rb") as media:
                    media.seek(start)
                    while remaining:
                        chunk = media.read(min(remaining, 65536))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except (OSError, ValueError):
            self.reply(500, {})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    try:
        room = ScreeningRoom(PORT, LIBRARY / "审片记录")
    except OSError:
        if args.no_open:
            raise
        # Reuse our process only. Never show an unrelated service on a port collision.
        url = f"http://{HOST}:{PORT}"
        try:
            with urllib.request.urlopen(url + "/api/health", timeout=1) as response:
                if json.load(response) == {"service": FORMAT}:
                    webbrowser.open(url)
                    return
        except (OSError, ValueError):
            pass
        webbrowser.open((LIBRARY / "动作审片.html").as_uri())
        return
    if not args.no_open:
        webbrowser.open(room.address)
    with room:
        room.serve_forever()


if __name__ == "__main__":
    main()
