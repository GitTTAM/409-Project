"""Check that the local browser API exposes the real pipeline and readable errors."""

from http.client import HTTPConnection
import json
import threading
import unittest
from unittest.mock import patch

from cfg_toolkit import loads_lecture
from cfg_toolkit.pipeline import run_pipeline
from cfg_toolkit.web_server import MAX_BODY, convert, make_server


class BrowserConversionTests(unittest.TestCase):
    def test_all_eight_serialized_snapshots_match_the_python_pipeline(self):
        for text in (
            "S -> aSb | epsilon",
            "S -> A\nA -> id",
            "V={S}\nSigma={}\nStart=S",
        ):
            with self.subTest(grammar=text):
                result = convert(text)
                expected = run_pipeline(loads_lecture(text))
                self.assertTrue(result["complete"])
                self.assertEqual(len(result["snapshots"]), 8)
                for actual, snapshot in zip(result["snapshots"], expected.snapshots):
                    self.assertEqual(actual["stage"], snapshot.stage)
                    self.assertEqual(
                        loads_lecture(actual["grammar"]["text"]), snapshot.grammar
                    )
                    self.assertEqual(
                        {
                            (r["lhs"], tuple(r["rhs"]))
                            for r in actual["grammar"]["rules"]
                        },
                        {(r.lhs, r.rhs) for r in snapshot.grammar.productions},
                    )
                self.assertTrue(result["checks"]["epsilonPreserved"])
                self.assertEqual(result["checks"]["issues"], [])

    def test_empty_word_and_empty_language_are_distinct(self):
        epsilon = convert("S -> epsilon")
        empty = convert("V={S}\nSigma={}\nStart=S")
        self.assertTrue(epsilon["checks"]["sourceHasEpsilon"])
        self.assertFalse(empty["checks"]["sourceHasEpsilon"])
        self.assertEqual(empty["snapshots"][-1]["grammar"]["rules"], [])


class BrowserHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path="/api/convert", data=None, headers=None):
        headers = dict(headers or {})
        if isinstance(data, dict):
            data = json.dumps(data).encode("utf-8")
        if method == "POST":
            headers.setdefault("Content-Type", "application/json")
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            connection.request(method, path, body=data, headers=headers)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_page_css_and_compiled_typescript_are_served(self):
        for path, mime in (
            ("/", "text/html"),
            ("/styles.css", "text/css"),
            ("/assets/app.js", "text/javascript"),
        ):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertIn(mime, headers["Content-Type"])
                self.assertGreater(len(body), 100)
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                self.assertIn("script-src 'self'", headers["Content-Security-Policy"])

    def test_conversion_returns_final_cnf(self):
        status, _, body = self.request("POST", data={"text": "S -> aSb | epsilon"})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result["complete"])
        self.assertEqual(result["snapshots"][-1]["stage"], "final")
        self.assertEqual(result["snapshots"][-1]["grammar"]["start"], "S_0")

    def test_bad_grammar_has_line_number_and_correction_hint(self):
        status, _, body = self.request("POST", data={"text": "S ->"})
        problem = json.loads(body)["error"]
        self.assertEqual(status, 422)
        self.assertEqual(problem["line"], 1)
        self.assertIn("epsilon", problem["hint"])

    def test_invalid_json_and_wrong_payload_types_are_rejected(self):
        for data in (b"{", b"null", {"text": 42}, {"other": "S -> a"}):
            with self.subTest(data=data):
                status, _, body = self.request("POST", data=data)
                self.assertEqual(status, 400)
                self.assertIn("text field", json.loads(body)["error"]["message"])

    def test_only_json_posts_are_accepted(self):
        status, _, _ = self.request(
            "POST", data=b"S -> a", headers={"Content-Type": "text/plain"}
        )
        self.assertEqual(status, 415)

    def test_oversized_request_is_rejected(self):
        status, _, _ = self.request("POST", data=b"x" * (MAX_BODY + 1))
        self.assertEqual(status, 413)

    def test_only_browser_assets_are_public(self):
        for path in (
            "/README.md",
            "/../README.md",
            "/%2e%2e/README.md",
            "/cfg_toolkit/model.py",
            "/private_notes.docx",
        ):
            with self.subTest(path=path):
                status, _, _ = self.request("GET", path)
                self.assertEqual(status, 404)

    def test_unknown_post_route_is_rejected(self):
        status, _, _ = self.request("POST", "/api/other", {"text": "S -> a"})
        self.assertEqual(status, 404)

    def test_other_hosts_and_origins_are_rejected(self):
        for headers in ({"Host": "other.example"}, {"Origin": "https://other.example"}):
            with self.subTest(headers=headers):
                status, _, _ = self.request(
                    "POST", data={"text": "S -> a"}, headers=headers
                )
                self.assertEqual(status, 403)

    def test_matching_local_origin_is_accepted(self):
        origin = "http://127.0.0.1:" + str(self.server.server_port)
        status, _, _ = self.request(
            "POST", data={"text": "S -> a"}, headers={"Origin": origin}
        )
        self.assertEqual(status, 200)

    def test_failed_transform_does_not_claim_success(self):
        with patch(
            "cfg_toolkit.web_server.run_pipeline", side_effect=TypeError("bad adapter")
        ):
            status, _, body = self.request("POST", data={"text": "S -> a"})
        self.assertEqual(status, 500)
        self.assertNotIn("bad adapter", body.decode())
