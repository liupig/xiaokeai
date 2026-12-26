"""Run against temporary media. No real motion or review is edited."""
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

import serve


class PageTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        assets = root / "审片素材"
        assets.mkdir()
        (root / "动作审片.html").write_text('<html data-mode="file">', encoding="utf8")
        (root / "sample.mp4").write_bytes(b"abcdefghijk")
        (root / "private.txt").write_bytes(b"hidden")
        clips = [dict(key=k, title=k, group="对话", src="sample.mp4", hash=k, frames=90)
                 for k in ["119", "S119"]]
        (assets / "片单.json").write_text(json.dumps(clips), encoding="utf8")
        mock = patch.object(serve, "LIBRARY", root)
        mock.start()
        self.addCleanup(mock.stop)
        self.room = serve.ScreeningRoom(0, root / "审片记录")
        thread = threading.Thread(target=self.room.serve_forever, args=(.02,), daemon=True)
        thread.start()
        self.addCleanup(self.room.server_close)
        self.addCleanup(self.room.shutdown)
        self.record = dict(seen=False, flagged=True, atSec=1.2, tags=["节奏突兀"], note="放慢收手")

    def call(self, method, route, raw=None, **headers):
        conn = HTTPConnection("127.0.0.1", self.room.server_port, timeout=5)
        try:
            conn.request(method, route, raw, headers)
            result = conn.getresponse()
            return result.status, result.read()
        finally:
            conn.close()

    def write(self, key, row, origin=None, path="/api/review"):
        doc = dict(format=serve.FORMAT, current=key, entries={key: row})
        return self.call("POST", path, json.dumps(doc).encode(),
                         **{"Content-Type": "application/json", "Origin": origin or self.room.address})[0]

    def test_media_only_and_seek(self):
        self.assertIn(b'data-mode="server"', self.call("GET", "/")[1])
        self.assertEqual(self.call("GET", "/sample.mp4", Range="bytes=3-5"), (206, b"def"))
        self.assertEqual(self.call("GET", "/sample.mp4", Range="bytes=-2"), (206, b"jk"))
        self.assertEqual(self.call("GET", "/sample.mp4", Range="bytes=30-")[0], 416)
        self.assertEqual(self.call("GET", "/private.txt")[0], 404)
        self.assertEqual(self.call("GET", "/api/review", Host="other.host")[0], 403)
        self.assertFalse(self.room.record.exists())

    def test_marks_are_independent_and_survive_reload(self):
        self.assertEqual(self.write("119", self.record), 200)
        self.assertEqual(self.write("S119", {**self.record, "note": "备选"}), 200)
        saved = json.loads(self.call("GET", "/api/review")[1])
        self.assertEqual(saved["current"], "S119")
        self.assertEqual(saved["entries"]["119"]["note"], "放慢收手")
        self.assertEqual(saved["entries"]["S119"]["note"], "备选")
        self.assertEqual(saved, json.loads(self.room.record.read_bytes()))

    def test_reject_unrelated_requests_and_invalid_records(self):
        self.assertEqual(self.write("119", self.record, origin="https://other.test"), 403)
        self.assertEqual(self.write("119", self.record, path="/sample.mp4"), 403)
        self.assertEqual(self.write("unknown", self.record), 400)
        self.assertEqual(self.write("119", {**self.record, "atSec": 200}), 400)
        self.assertEqual(self.write("119", {**self.record, "tags": ["unknown"]}), 400)
        self.assertFalse(self.room.record.exists())
        self.assertEqual(self.call("GET", "/sample.mp4")[1], b"abcdefghijk")


if __name__ == "__main__":
    unittest.main()
