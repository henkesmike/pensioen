"""Regression checks against the release files and the real API handler."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
from time import monotonic, sleep
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend import admin_api, settings, storage
from deploy import static_release
from frontend.serve import build_bundle

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "releases" / "basis-2026-11-28"
PREVIEW = {"commit": "a" * 40, "sha256": "b" * 64,
           "preview_url": "/_candidate/" + "a" * 40 + "/partnerpensioen-demo.html"}


@contextmanager
def serve(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


class SiteRoutes(unittest.TestCase):
    def test_release_serves_existing_routes(self):
        static_release.verify(BUNDLE)
        handler = partial(SimpleHTTPRequestHandler, directory=BUNDLE / "site")
        with serve(handler) as url:
            static_release.verify_http(BUNDLE, url)
            for route in ("/?onderwerp=scheiden", "/index.html"):
                with urlopen(url + route, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.headers.get_content_type(), "text/html")
                    self.assertEqual(response.read(), (BUNDLE / "site/index.html").read_bytes())


    def test_updated_frontend_serves_local_config_and_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "bundle"
            build_bundle(bundle)
            static_release.verify(bundle)
            handler = partial(SimpleHTTPRequestHandler, directory=bundle / "site")
            with serve(handler) as url:
                with urlopen(url + "/", timeout=5) as response:
                    home = response.read()
                    self.assertNotIn(b"raw.githubusercontent.com", home)
                    self.assertIn(b'<link rel="stylesheet" href="/css/home.css">', home)
                    self.assertRegex(home, rb'<script type="module" src="/js/home\.js(?:\?v=[\w-]+)?">')
                with urlopen(url + "/css/home.css", timeout=5) as response:
                    self.assertEqual(response.headers.get_content_type(), "text/css")
                for script in (ROOT / "frontend/js").glob("*.js"):
                    with urlopen(url + "/js/" + script.name, timeout=5) as response:
                        self.assertIn(response.headers.get_content_type(), {"text/javascript", "application/javascript"})
                        self.assertEqual(response.read(), script.read_bytes())
                with urlopen(url + "/config/films.json", timeout=5) as response:
                    config = json.load(response)
                assets = {item["image"].split("?", 1)[0] for item in config["sprites"].values()
                          if item["image"].startswith("/")}
                assets.update("/assets/personages/" + file.name for file in
                              (ROOT / "frontend/assets/personages").glob("*-portret.webp"))
                self.assertEqual(len(assets), 14)
                for path in assets:
                    with urlopen(url + path, timeout=5) as response:
                        self.assertEqual(response.headers.get_content_type(), "image/webp")
                with urlopen(url + "/films/partnerpensioen-config.txt", timeout=5) as response:
                    self.assertIn(b"__PENSIOEN_CONFIG__", response.read())
                with urlopen(url + "/config/partnerpensioen.json", timeout=5) as response:
                    plans = json.load(response)["regelingen"]
                self.assertEqual(set(plans), set("ABCDE"))
                for plan in plans.values():
                    for playback in (plan, plan["uitdienst"]):
                        with urlopen(url + playback["audio"], timeout=5) as response:
                            self.assertEqual(response.headers.get_content_type(), "audio/mpeg")
                            self.assertGreater(len(response.read()), 1000)
                with urlopen(url + "/partnerpensioen-demo.html", timeout=5) as response:
                    self.assertEqual(response.read(), (BUNDLE / "site/partnerpensioen-demo.html").read_bytes())
                with urlopen(url + "/scheiden-adam.html", timeout=5) as response:
                    self.assertEqual(response.read(), (ROOT / "frontend/scheiden-adam.html").read_bytes())


TEST_ADMIN_PASSWORD = "Test8abc"


def admin_cookie(url):
    login = Request(url + "/api/regelingen?actie=login",
                    data=json.dumps({"password": TEST_ADMIN_PASSWORD}).encode(),
                    headers={"Content-Type": "application/json", "Origin": "https://pensioen.myaiprojects.nl"})
    with urlopen(login, timeout=5) as response:
        assert json.load(response) == {"authenticated": True}
        header = response.headers["Set-Cookie"]
        for attribute in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
            assert attribute in header
        return header.split(";", 1)[0]


class RegulationContract(unittest.TestCase):
    def test_save_rename_generate_and_remove_regulation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.multiple(settings, ADMIN=root, JOBS=root / "jobs", SOURCE_COMMIT="a" * 40,
                                ADMIN_PASSWORD=TEST_ADMIN_PASSWORD, RATE=root / "rate.json", SUPPLEMENT=root / "regelingen.json"), \
                 patch.object(admin_api, "create_candidate") as generate, \
                 serve(admin_api.Handler) as url:
                generate.side_effect = lambda job_id, rule, additions: storage.update_job(
                    job_id, state="preview-ready", code=rule["code"], **PREVIEW)
                denied = Request(url + "/api/regelingen",
                                 data=b'{"percentage":61,"months":7}',
                                 headers={"Content-Type": "application/json"})
                with self.assertRaises(HTTPError) as unauthorized:
                    urlopen(denied, timeout=5)
                self.assertEqual(unauthorized.exception.code, 401)
                generate.assert_not_called()
                self.assertFalse((root / "jobs").exists())
                wrong = Request(url + "/api/regelingen?actie=login",
                                data=b'{"password":"wrong"}',
                                headers={"Content-Type": "application/json",
                                         "Origin": "https://pensioen.myaiprojects.nl"})
                with self.assertRaises(HTTPError) as invalid_login:
                    urlopen(wrong, timeout=5)
                self.assertEqual(invalid_login.exception.code, 401)
                self.assertIsNone(invalid_login.exception.headers["Set-Cookie"])
                cookie = admin_cookie(url)
                duplicate = Request(url + "/api/regelingen",
                                    data=b'{"percentage":40,"months":3}',
                                    headers={"Content-Type": "application/json", "Cookie": cookie})
                with self.assertRaises(HTTPError) as conflict:
                    urlopen(duplicate, timeout=5)
                with conflict.exception as response:
                    self.assertEqual(response.code, 409)
                    self.assertIn("bestaat al", json.load(response)["error"])
                request = Request(url + "/api/regelingen",
                                  data=b'{"percentage":61,"months":7}',
                                  headers={"Content-Type": "application/json", "Cookie": cookie})
                with urlopen(request, timeout=5) as response:
                    self.assertEqual(response.status, 201)
                    code = json.load(response)["code"]
                generate.assert_not_called()
                def action(name, payload):
                    return urlopen(Request(url + "/api/regelingen?actie=" + name,
                                           data=json.dumps(payload).encode(),
                                           headers={"Content-Type": "application/json", "Cookie": cookie}), timeout=5)
                with action("naam", {"code": "A", "naam": "Pensioenfonds A"}) as response:
                    self.assertEqual(response.status, 200)
                with urlopen(url + "/api/regelingen", timeout=5) as response:
                    rules = {row["code"]: row for row in json.load(response)["regelingen"]}
                self.assertEqual(rules["A"]["naam"], "Pensioenfonds A")
                self.assertTrue(rules["E"]["voiceOver"])
                self.assertFalse(rules[code]["voiceOver"])
                with action("voice", {"code": code}) as response:
                    self.assertEqual(response.status, 202)
                    job = json.load(response)
                self.assertEqual(job["state"], "building")
                self.assertRegex(job["id"], "^[0-9a-f]{32}$")
                with self.assertRaises(HTTPError) as missing:
                    urlopen(url + "/api/regelingen/jobs/" + "0" * 32, timeout=5)
                self.assertEqual(missing.exception.code, 404)
                self.assertEqual(missing.exception.headers["X-Pensioen-Backend-Commit"], "a" * 40)
                job_url = url + "/api/regelingen/jobs/" + job["id"]
                with self.assertRaises(HTTPError) as private:
                    urlopen(job_url, timeout=5)
                self.assertEqual(private.exception.code, 401)
                job_request = Request(job_url, headers={"Cookie": cookie})
                deadline = monotonic() + 5
                while True:
                    with urlopen(job_request, timeout=5) as response:
                        self.assertEqual(response.status, 200)
                        result = json.load(response)
                    if result["state"] != "building" or monotonic() >= deadline:
                        break
                    sleep(0.01)
                self.assertEqual(result["state"], "preview-ready")
                self.assertEqual(result["code"], job["code"])
                self.assertEqual({key: result[key] for key in PREVIEW}, PREVIEW)
                generate.assert_called_once()
                with action("wijzig", {"code": "A", "naam": "Gewijzigde A", "percentage": 37, "months": 9}) as response:
                    self.assertFalse(json.load(response)["voiceOver"])
                with urlopen(url + "/api/regelingen", timeout=5) as response:
                    catalog = json.load(response)
                row = next(rule for rule in catalog["regelingen"] if rule["code"] == "A")
                self.assertEqual(row["naam"], "Gewijzigde A")
                self.assertEqual(row["parameters"], {"percentage": 37, "months": 9})
                self.assertIsNone(row["voiceSource"])
                self.assertEqual([parameter["id"] for parameter in catalog["parameters"]], ["percentage", "maanden"])
                with action("verwijder", {"code": code}) as response:
                    self.assertEqual(response.status, 200)
                with urlopen(url + "/api/regelingen", timeout=5) as response:
                    self.assertNotIn(code, {row["code"] for row in json.load(response)["regelingen"]})

    def test_invalid_submission_has_json_error(self):
        with patch.object(settings, "ADMIN_PASSWORD", TEST_ADMIN_PASSWORD), serve(admin_api.Handler) as url:
            request = Request(url + "/api/regelingen",
                              data=b'{"percentage":101,"months":7}',
                              headers={"Content-Type": "application/json", "Cookie": admin_cookie(url)})
            with self.assertRaises(HTTPError) as invalid:
                urlopen(request, timeout=5)
            with invalid.exception as response:
                self.assertEqual(response.code, 400)
                self.assertIsInstance(json.load(response)["error"], str)
