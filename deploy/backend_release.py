"""Activate a pinned backend release for the existing unprivileged API service."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import urlopen

REPOSITORY = "henkesmike/pensioen"
REQUEST = f"https://raw.githubusercontent.com/{REPOSITORY}/backend-productie/deploy/backend.json"
ARCHIVE = f"https://codeload.github.com/{REPOSITORY}/tar.gz"
UNIT = "pensioen-regelingen-api.service"
ROOT = Path("/opt/pensioen-backend")
OVERRIDE = Path(f"/etc/systemd/system/{UNIT}.d/90-backend-release.conf")
STATE = Path("/var/lib/pensioen-backend-release")
PENDING = STATE / "previous.conf"
FAILED = STATE / "failed.json"
HEALTH = "http://127.0.0.1:8765/api/regelingen/jobs/00000000000000000000000000000000"
MAX_ARCHIVE = 30 * 1024 * 1024
MAX_BACKEND = 5 * 1024 * 1024


def fetch(url, limit):
    with urlopen(url, timeout=25) as response:
        if response.geturl() != url:
            raise ValueError("Onverwachte doorverwijzing")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download overschrijdt de limiet")
    return data


def request(raw):
    value = json.loads(raw)
    if (not isinstance(value, dict) or set(value) != {"commit", "sha256"}
            or not isinstance(value["commit"], str) or not re.fullmatch(r"[0-9a-f]{40}", value["commit"])
            or not isinstance(value["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", value["sha256"])):
        raise ValueError("Ongeldige backend-uitrolopdracht")
    return value


def stage_release(data, directory, commit):
    prefix = f"pensioen-{commit}/backend/"
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            if not member.name.startswith(prefix):
                continue
            relative = member.name[len(prefix):]
            parts = PurePosixPath(relative).parts
            if (not relative or any(not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", part)
                                    for part in relative.split("/"))):
                raise ValueError("Ongeldig bestandspad in backendarchief")
            if member.isdir():
                continue
            if not member.isfile() or member.size < 0:
                raise ValueError("Onverwacht bestandstype in backendarchief")
            total += member.size
            if total > MAX_BACKEND:
                raise ValueError("Backendarchief overschrijdt de limiet")
            path = directory.joinpath("backend", *parts)
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
            with archive.extractfile(member) as source, path.open("xb") as target:
                shutil.copyfileobj(source, target)
            path.chmod(0o644)
    if not (directory / "backend/admin_api.py").is_file():
        raise ValueError("De API ontbreekt in de release")
    directory.chmod(0o755)


def systemctl(*args, capture=False):
    return subprocess.run(["/usr/bin/systemctl", *args], check=True,
                          capture_output=capture, text=True, timeout=60)


def healthy():
    if systemctl("is-active", UNIT, capture=True).stdout.strip() != "active":
        return False
    try:
        fetch(HEALTH, 1024)
    except HTTPError as error:
        return error.code == 404 and json.loads(error.read(1024)) == {"error": "Aanvraag niet gevonden."}
    return False


def restart():
    systemctl("daemon-reload")
    systemctl("restart", UNIT)
    for _ in range(15):
        try:
            if healthy():
                return
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    raise RuntimeError("De beheer-API slaagde niet voor de statuscontrole")


def write_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def recover():
    if PENDING.exists():
        write_atomic(OVERRIDE, PENDING.read_bytes())
        restart()
        PENDING.unlink()
        print("Vorige backend hersteld", flush=True)


def publish(value):
    commit = value["commit"]
    prior = OVERRIDE.read_bytes()
    if f"Environment=PENSIOEN_BACKEND_COMMIT={commit}\n".encode() in prior:
        return
    if FAILED.exists() and json.loads(FAILED.read_text()) == value:
        return

    archive = fetch(f"{ARCHIVE}/{commit}", MAX_ARCHIVE)
    if hashlib.sha256(archive).hexdigest() != value["sha256"]:
        raise ValueError("SHA-256 van het backendarchief wijkt af")
    release = ROOT / f"{commit}-{value['sha256'][:12]}"
    if not release.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
            staged = Path(temporary) / "release"
            staged.mkdir()
            stage_release(archive, staged, commit)
            staged.rename(release)
    if systemctl("show", UNIT, "--property=User", "--value", capture=True).stdout.strip() != "pensioen-deploy":
        raise ValueError("De backendservice moet als pensioen-deploy draaien")

    config = (f"[Service]\nWorkingDirectory={release}\n"
              f"Environment=PENSIOEN_BACKEND_COMMIT={commit}\n"
              "ExecStart=\nExecStart=/usr/bin/python3 -B -m backend.admin_api\n")
    write_atomic(PENDING, prior)
    try:
        write_atomic(OVERRIDE, config.encode())
        restart()
    except Exception:
        write_atomic(FAILED, json.dumps(value).encode())
        recover()
        raise
    PENDING.unlink()
    FAILED.unlink(missing_ok=True)
    print(f"Backend actief: {commit}", flush=True)


def main():
    for path in (ROOT, OVERRIDE, STATE):
        info = path.lstat()
        if info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH) or path.is_symlink():
            raise ValueError(f"Onveilige eigenaar of permissies: {path}")
    recover()
    try:
        raw = fetch(REQUEST, 4096)
    except HTTPError as error:
        if error.code == 404:
            return
        raise
    publish(request(raw))


if __name__ == "__main__":
    main()
