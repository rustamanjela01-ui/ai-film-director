import json
from http.client import HTTPConnection
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from pathlib import Path

from film_director.editor import EditorServer, MAX_REQUEST
from film_director.continuity import validate

ROOT = Path(__file__).resolve().parents[1]

class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = EditorServer()
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(2)

    def request(self, path, payload=None, token=True, origin=True, extra=None):
        headers = {}
        if token:
            headers["X-Editor-Token"] = self.server.token
        if origin:
            headers["Origin"] = self.server.origin
        body = None
        if payload is not None:
            body = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        headers.update(extra or {})
        request = Request(self.server.origin + path, data=body, headers=headers)
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, response.read(), dict(response.headers)
        except HTTPError as error:
            return error.code, error.read(), dict(error.headers)
    
    def sample(self, name="doorway"):
        return json.loads((ROOT / "examples" / (name+".json")).read_text(encoding="utf-8"))

    def test_local_page(self):
        status, body, headers = self.request("/", token=False)
        self.assertEqual(status, 200)
        self.assertIn(b"AI Film Director", body)
        self.assertIn(self.server.token.encode(), body)
        self.assertNotIn(b"__EDITOR_TOKEN__", body)
        self.assertIn("Content-Security-Policy", headers)

    def test_fixed_assets(self):
        for path in ("/editor.js", "/editor.css", "/favicon.svg"):
            self.assertEqual(self.request(path)[0], 200)
        self.assertEqual(self.request("/some-unrelated-file")[0], 404)

    def test_sample_access(self):
        self.assertEqual(self.request("/api/demo", token=False)[0], 403)
        status, data, _ = self.request("/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data), self.sample())

    def test_clean_report_matches_cli(self):
        plan = self.sample()
        status, data, _ = self.request("/api/validate", plan)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data), {"errors":0,"warnings":0,"issues":[i.to_dict() for i in validate(plan)]})

    def test_broken_report(self):
        status, data, _ = self.request("/api/validate", self.sample("doorway_broken"))
        self.assertEqual(status, 200)
        report = json.loads(data)
        self.assertEqual((report["errors"], report["warnings"]), (3,1))

    def test_export(self):
        status, data, headers = self.request("/api/export", self.sample())
        self.assertEqual(status, 200)
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"out_exclusive", data)
        self.assertIn("text/csv", headers["Content-Type"])

    def test_export_rejects_invalid_plan(self):
        self.assertEqual(self.request("/api/export", self.sample("doorway_broken"))[0], 422)

    def test_security(self):
        plan = self.sample()
        self.assertEqual(self.request("/api/validate",plan,token=False)[0],403)
        self.assertEqual(self.request("/api/validate",plan,origin=False)[0],403)
        self.assertEqual(self.request("/api/validate",plan,extra={"Origin":"https://example.invalid"})[0],403)
        self.assertEqual(self.request("/api/validate",plan,extra={"Host":"example.invalid"})[0],403)

    def test_no_other_api(self):
        self.assertEqual(self.request("/api/anything",self.sample())[0],404)

    def test_large_request_rejected(self):
        # Advertise a too-large body; server should reject before reading it.
        conn = HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            conn.putrequest("POST","/api/validate")
            conn.putheader("X-Editor-Token",self.server.token)
            conn.putheader("Origin",self.server.origin)
            conn.putheader("Content-Type","application/json")
            conn.putheader("Content-Length",str(MAX_REQUEST+1))
            conn.endheaders()
            self.assertEqual(conn.getresponse().status,413)
        finally:
            conn.close()

if __name__ == "__main__":
    unittest.main()
