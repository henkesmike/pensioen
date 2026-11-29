"""HTTP endpoints for regulation requests and job status."""
import hmac
import ipaddress
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from . import admin_session, settings
from .candidates import create_candidate
from .regulation_catalog import (STATIC_CODES, catalogue, generated_playback, get_rule, name_from,
                                 read_catalog, recover_existing_voices, save_catalog)
from .storage import (COMMIT_RE, PublicError, cleanup_expired_artifacts, load_json,
                      file_lock, reserve_submission, update_job)

MAX_BODY = 1024
_BUILD_MUTEX = threading.Lock()


def code_for_index(index):
    """Spreadsheet-style A..Z, AA.. codes, starting at zero."""
    chars = []
    number = index + 1
    while number:
        number, rem = divmod(number - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def next_code(used):
    index = 0
    while True:
        code = code_for_index(index)
        if code not in used:
            return code
        index += 1


def validate_parameters(value):
    if not isinstance(value, dict) or set(value) != {"percentage", "months"}:
        raise PublicError(400, "Vul alleen percentage en aantal maanden in.")
    percentage, months = value["percentage"], value["months"]
    if type(percentage) is not int or not 1 <= percentage <= 100:
        raise PublicError(400, "Het dekkingspercentage moet een heel getal van 1 tot en met 100 zijn.")
    if type(months) is not int or not 1 <= months <= 120:
        raise PublicError(400, "De voorlopige dekking moet 1 tot en met 120 maanden duren.")
    return percentage, months


def client_address(handler):
    forwarded = handler.headers.get("X-Real-IP", "")
    try:
        return str(ipaddress.ip_address(forwarded))
    except ValueError:
        return str(ipaddress.ip_address(handler.client_address[0]))


class Handler(BaseHTTPRequestHandler):
    server_version = "PensioenRegelingen/1"

    def log_message(self, *_):
        # Public requests can contain operational details; keep them out of stdout/journal.
        return

    def send_json(self, status, value, *, cookie=None):
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if COMMIT_RE.fullmatch(settings.SOURCE_COMMIT):
            self.send_header("X-Pensioen-Backend-Commit", settings.SOURCE_COMMIT)
        self.send_header("X-Content-Type-Options", "nosniff")
        if cookie is not None:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def same_site(self):
        origin = self.headers.get("Origin")
        return origin is None or origin == f"https://{settings.SITE_HOST}"

    def require_admin(self):
        if admin_session.authorized(self.headers.get("Cookie", "")):
            return True
        self.send_json(401, {"error": "Log in via Beheer regelingen."})
        return False

    def login(self, payload):
        if len(settings.ADMIN_PASSWORD) < 8:
            self.send_json(503, {"error": "Beheerlogin is nog niet ingericht."})
            return
        if not admin_session.allow_attempt():
            self.send_json(429, {"error": "Te veel inlogpogingen. Probeer het over een minuut opnieuw."})
            return
        password = payload.get("password") if isinstance(payload, dict) else None
        if not isinstance(password, str) or not hmac.compare_digest(
                password.encode("utf-8"), settings.ADMIN_PASSWORD.encode("utf-8")):
            self.send_json(401, {"error": "Onjuist wachtwoord."})
            return
        self.send_json(200, {"authenticated": True}, cookie=admin_session.issue_cookie())

    def do_GET(self):
        route = urlsplit(self.path)
        path = route.path
        if path == "/api/regelingen":
            query = parse_qs(route.query)
            try:
                if not query:
                    self.send_json(200, {"regelingen": catalogue()})
                elif set(query) == {"voice"} and len(query["voice"]) == 1:
                    self.send_json(200, generated_playback(query["voice"][0]))
                else:
                    self.send_json(404, {"error": "Niet gevonden."})
            except PublicError as error:
                self.send_json(error.status, {"error": error.message})
            except (OSError, RuntimeError, TypeError, ValueError, KeyError):
                self.send_json(503, {"error": "De regelingen zijn tijdelijk niet beschikbaar."})
            return
        match = re.fullmatch(r"/api/regelingen/jobs/([0-9a-f]{32})", path)
        if not match:
            self.send_json(404, {"error": "Niet gevonden."})
            return
        job = load_json(settings.JOBS / f"{match[1]}.json", None)
        if job is None:
            self.send_json(404, {"error": "Aanvraag niet gevonden."})
            return
        if not self.require_admin():
            return
        response = {key: job[key] for key in ("id", "state", "code", "error", "updated_at") if key in job}
        if job.get("state") == "preview-ready":
            response.update({key: job[key] for key in ("commit", "sha256", "preview_url")})
        self.send_json(200, response)

    def do_POST(self):
        route = urlsplit(self.path)
        if route.path != "/api/regelingen" or route.query not in ("", "actie=login", "actie=naam", "actie=verwijder", "actie=voice"):
            self.send_json(404, {"error": "Niet gevonden."})
            return
        if not self.same_site():
            self.send_json(403, {"error": "Aanvraag geweigerd."})
            return
        if route.query == "actie=login":
            if self.headers.get("Origin") != f"https://{settings.SITE_HOST}":
                self.send_json(403, {"error": "Aanvraag geweigerd."})
                return
        elif not self.require_admin():
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Gebruik JSON."})
            return
        acquired = False
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if not 0 < length <= MAX_BODY:
            self.send_json(413, {"error": "Aanvraag is leeg of te groot."})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            if route.query == "actie=login":
                self.login(payload)
                return
            if not isinstance(payload, dict):
                raise PublicError(400, "Ongeldige gegevens.")
            if not route.query:
                percentage, months = validate_parameters({key: value for key, value in payload.items() if key != "naam"})
                name = name_from(payload, required=False)
            with file_lock(settings.ADMIN / "catalogus.lock"):
                rules, state, overrides = read_catalog()
                if not route.query:
                    for item in rules.values():
                        values = item["partnerpensioen"]
                        if (not overrides.get(item["code"], {}).get("verwijderd")
                                and values["percentage_pensioengevend_salaris"] == percentage
                                and values["uitloop_maanden"] == months):
                            raise PublicError(409, "Deze combinatie bestaat al.")
                    code = next_code(set(rules))
                    state["regelingen"].append({
                        "id": f"regeling-{code.lower()}", "code": code,
                        "naam": name or f"Regeling {code}",
                        "partnerpensioen": {"percentage_pensioengevend_salaris": percentage,
                                            "uitloop_maanden": months},
                    })
                    save_catalog(state)
                    self.send_json(201, {"code": code})
                    return
                code = payload.get("code")
                rule = get_rule(code, rules, overrides)
                details = overrides.setdefault(code, {})
                if route.query == "actie=naam":
                    details["naam"] = name_from(payload)
                    save_catalog(state)
                    self.send_json(200, {"code": code, "naam": details["naam"]})
                    return
                if route.query == "actie=verwijder":
                    details["verwijderd"] = True
                    save_catalog(state)
                    self.send_json(200, {"code": code})
                    return
                if code in STATIC_CODES or details.get("voice_commit"):
                    raise PublicError(409, "De voice-over is al beschikbaar.")
                if not _BUILD_MUTEX.acquire(blocking=False):
                    raise PublicError(409, "Er wordt al een voice-over gemaakt. Probeer het later opnieuw.")
                acquired = True
                reserve_submission(client_address(self))
                job_id = uuid4().hex
                update_job(job_id, state="building", code=code)
                thread = threading.Thread(target=self._run_build, args=(job_id, rule, [rule]), daemon=True)
                thread.start()
                acquired = False
                self.send_json(202, {"id": job_id, "state": "building", "code": code})
        except PublicError as error:
            self.send_json(error.status, {"error": error.message})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "Ongeldige JSON."})
        except (OSError, RuntimeError, KeyError, TypeError, ValueError):
            self.send_json(503, {"error": "De aanvraag kan nu niet worden verwerkt."})
        finally:
            if acquired:
                _BUILD_MUTEX.release()

    @staticmethod
    def _run_build(job_id, rule, additions):
        try:
            create_candidate(job_id, rule, additions)
        except Exception:
            # create_candidate records a user-safe failure; no secret data is logged.
            pass
        finally:
            _BUILD_MUTEX.release()


def main():
    for path in (settings.ADMIN, settings.PRIVATE, settings.CACHE, settings.PREVIEWS, settings.CANDIDATES):
        path.mkdir(parents=True, exist_ok=True)
    recover_existing_voices()
    cleanup_expired_artifacts()
    server = ThreadingHTTPServer(("127.0.0.1", settings.LISTEN_PORT), Handler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main()
