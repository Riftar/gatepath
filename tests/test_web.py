from http.server import ThreadingHTTPServer
import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from web import Handler


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.worker = Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def get(self, path):
        with urlopen(self.base + path, timeout=3) as response:
            return response.read()

    def move(self, level, key):
        payload = {name: level[name] for name in ("seed", "rooms", "difficulty", "state", "moves")}
        payload["key"] = key
        request = Request(self.base + "/api/move", json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=3) as response:
            return json.load(response)

    def test_move_export_and_solution_use_the_generated_level(self):
        self.assertIn(b"Puzzle board", self.get("/?demo=1"))
        self.assertIn(b"api/move", self.get("/app.js?v=1"))
        self.assertTrue(self.get("/sprites.png?v=1").startswith(b"\x89PNG\r\n\x1a\n"))
        path = "/api/level?seed=42&rooms=5&difficulty=hard"
        level = json.loads(self.get(path))
        self.assertEqual(level["shortest_moves"], 82)
        self.assertEqual(self.move(level, "a")["moves"], 0)
        self.assertEqual(self.move(level, "d")["state"], [2, 6, 0])
        export = json.loads(self.get(path + "&view=export"))
        self.assertIn("S", export["tiles"][6])
        self.assertNotIn("@", export["tiles"][6])
        self.assertEqual(len(json.loads(self.get(path + "&view=solution"))["solution"]), 82)

    def test_browser_can_load_the_movement_manifest_and_image(self):
        path = "/assets/movement/"
        manifest = json.loads(self.get(path + "explorer-movement.json?v=1"))
        self.assertEqual((manifest["width"], manifest["height"]), (224, 128))
        self.assertEqual(len(manifest["animations"]["north"]["walk"]["frames"]), 4)
        image_url = self.base + path + manifest["image"]
        with urlopen(Request(image_url, method="HEAD"), timeout=3) as response:
            self.assertEqual(response.headers.get_content_type(), "image/png")
        self.assertTrue(self.get(path + manifest["image"]).startswith(b"\x89PNG\r\n\x1a\n"))

    def test_invalid_settings_or_position_get_bad_request(self):
        level = json.loads(self.get("/api/level"))
        level["state"] = [0, 0, 0]
        for case in (lambda: self.get("/api/level?rooms=9"), lambda: self.move(level, "d")):
            with self.subTest(case=case), self.assertRaises(HTTPError) as failure:
                case()
            with failure.exception as response:
                self.assertEqual(response.code, 400)
                self.assertIn("error", json.load(response))
