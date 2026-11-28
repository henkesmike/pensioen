"""JSON persistence for jobs, submissions and candidate metadata."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from datetime import datetime, timezone

from . import settings
from .partnerpensioen.config import DATA

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
ARTIFACT_RETENTION_DAYS = 30


class PublicError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def atomic_json(path, value, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".admin-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def load_json(path, fallback):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return fallback


def read_regulations():
    base_path = DATA / "regelingen.json"
    base = json.loads(base_path.read_text(encoding="utf-8"))
    additions = load_json(settings.SUPPLEMENT, {"schema_version": 1, "regelingen": []})
    if (not isinstance(base, dict) or base.get("schema_version") != 1
            or not isinstance(base.get("regelingen"), list)
            or not isinstance(additions, dict) or additions.get("schema_version") != 1
            or not isinstance(additions.get("regelingen"), list)):
        raise RuntimeError("De serverconfiguratie voor regelingen is ongeldig.")
    return base["regelingen"] + additions["regelingen"], additions


def utc_day():
    return datetime.now(timezone.utc).date().isoformat()


def reserve_submission(client_ip):
    """Persist global and per-IP limits; fail closed if the state is damaged."""
    settings.ADMIN.mkdir(parents=True, exist_ok=True)
    lock_path = settings.RATE.with_suffix(".lock")
    with lock_path.open("a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        now = int(time.time())
        day = utc_day()
        state = load_json(settings.RATE, {"date": day, "submissions": 0, "by_ip": {}})
        if state.get("date") != day:
            state = {"date": day, "submissions": 0, "by_ip": {}}
        submissions = state.get("submissions")
        by_ip = state.get("by_ip")
        if type(submissions) is not int or submissions < 0 or not isinstance(by_ip, dict):
            raise RuntimeError("De aanvraaglimiet kan niet veilig worden gecontroleerd.")
        recent = [stamp for stamp in by_ip.get(client_ip, [])
                  if type(stamp) is int and now - stamp < 3600]
        if len(recent) >= settings.IP_HOURLY_LIMIT:
            raise PublicError(429, "Probeer het later opnieuw; dit adres heeft de uurgrens bereikt.")
        if submissions >= settings.DAILY_SCHEME_LIMIT:
            raise PublicError(429, "De daggrens voor nieuwe regelingen is bereikt.")
        recent.append(now)
        state["submissions"] = submissions + 1
        state["by_ip"][client_ip] = recent
        atomic_json(settings.RATE, state)


def update_job(job_id, **changes):
    path = settings.JOBS / f"{job_id}.json"
    job = load_json(path, {"id": job_id})
    job.update(changes)
    job["updated_at"] = datetime.now(timezone.utc).isoformat()
    atomic_json(path, job)
    return job


def cleanup_expired_artifacts():
    """Remove old public candidates and job records without touching GitHub previews."""
    cutoff = time.time() - ARTIFACT_RETENTION_DAYS * 24 * 60 * 60
    active = load_json(settings.ACTIVE_CANDIDATE, {}).get("commit")
    for metadata_path in settings.CANDIDATES.glob("*.json"):
        try:
            metadata = load_json(metadata_path, {})
            candidate_id = metadata.get("commit")
            if (not metadata.get("request_id") or not isinstance(candidate_id, str)
                    or not COMMIT_RE.fullmatch(candidate_id) or candidate_id == active
                    or metadata_path.stat().st_mtime >= cutoff):
                continue
            candidate_dir = settings.PREVIEWS / candidate_id
            if candidate_dir.is_dir() and not candidate_dir.is_symlink():
                shutil.rmtree(candidate_dir)
            metadata_path.unlink(missing_ok=True)
        except (OSError, AttributeError, TypeError):
            continue
    for job_path in settings.JOBS.glob("*.json"):
        try:
            if job_path.stat().st_mtime < cutoff:
                job_path.unlink(missing_ok=True)
        except OSError:
            continue


def file_lock(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    handle = Path(path).open("a+")
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    return handle
