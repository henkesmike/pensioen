"""Short-lived sessions for the shared regulation administrator account."""
from collections import deque
import hmac
from http.cookies import CookieError, SimpleCookie
import re
import secrets
from threading import Lock
import time

COOKIE = "__Host-pensioen-beheer"
LIFETIME = 20 * 60
SIGNING_KEY = secrets.token_bytes(32)
_ATTEMPTS = deque()
_LOCK = Lock()


def allow_attempt():
    now = time.monotonic()
    with _LOCK:
        while _ATTEMPTS and now - _ATTEMPTS[0] >= 60:
            _ATTEMPTS.popleft()
        if len(_ATTEMPTS) >= 10:
            return False
        _ATTEMPTS.append(now)
        return True


def sign(payload):
    return hmac.digest(SIGNING_KEY, payload.encode("ascii"), "sha256").hex()


def issue_cookie():
    payload = f"{int(time.time()) + LIFETIME}.{secrets.token_hex(16)}"
    cookie = SimpleCookie()
    cookie[COOKIE] = f"{payload}.{sign(payload)}"
    cookie[COOKIE].update({"secure": True, "httponly": True, "samesite": "Strict",
                           "path": "/", "max-age": LIFETIME})
    return cookie[COOKIE].OutputString()


def authorized(header):
    try:
        cookie = SimpleCookie(header).get(COOKIE)
    except CookieError:
        return False
    if not cookie or not re.fullmatch(r"[0-9]{1,12}\.[0-9a-f]{32}\.[0-9a-f]{64}", cookie.value):
        return False
    expiry, nonce, signature = cookie.value.split(".")
    return (int(expiry) > time.time()
            and hmac.compare_digest(signature, sign(f"{expiry}.{nonce}")))
