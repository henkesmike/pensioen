"""Persistent service paths and runtime options."""
import os
from pathlib import Path


BASE = Path(os.environ.get("PENSIOEN_BASE", "/var/lib/pensioen-deploy"))
PRIVATE = BASE / "private"
REFERENCE = PRIVATE / "partnerpensioen-v3.html"
CACHE = PRIVATE / "fase3"
SUPPLEMENT = PRIVATE / "aanvullende-regelingen.json"
ADMIN = BASE / "admin"
JOBS = ADMIN / "jobs"
VOICES = PRIVATE / "gepubliceerde-voice-overs"
USAGE = ADMIN / "tts-usage.json"
RATE = ADMIN / "request-limits.json"
BUILD_LOCK = ADMIN / "candidate-build.lock"
ACTIVE_CANDIDATE = ADMIN / "active-candidate.json"
PREVIEWS = BASE / "previews"
CANDIDATES = BASE / "candidates"
SITE_HOST = "pensioen.myaiprojects.nl"
LISTEN_PORT = int(os.environ.get("PENSIOEN_ADMIN_PORT", "8765"))
DAILY_SCHEME_LIMIT = int(os.environ.get("PENSIOEN_SCHEME_DAILY_LIMIT", "2"))
DAILY_TTS_LIMIT = int(os.environ.get("PENSIOEN_TTS_DAILY_LIMIT", "4"))
IP_HOURLY_LIMIT = int(os.environ.get("PENSIOEN_IP_HOURLY_LIMIT", "2"))
SOURCE_COMMIT = os.environ.get("PENSIOEN_BACKEND_COMMIT", "")
ADMIN_PASSWORD = os.environ.get("PENSIOEN_ADMIN_PASSWORD", "")
