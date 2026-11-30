"""Build and store Partnerpensioen candidates with the packaged generator."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from . import settings
from .regulation_catalog import get_rule, read_catalog, record_voice, save_catalog
from .storage import COMMIT_RE, PublicError, atomic_json, file_lock, update_job

REPOSITORY = Path(__file__).resolve().parent.parent
MAX_HTML = 8 * 1024 * 1024
BUILD_TIMEOUT = 300


def source_commit():
    if not COMMIT_RE.fullmatch(settings.SOURCE_COMMIT):
        raise PublicError(503, "De voice-overbouwer is nog niet klaar. Probeer het later opnieuw.")
    return settings.SOURCE_COMMIT


def create_candidate(job_id, rule, all_additions):
    temp_dir = None
    try:
        settings.JOBS.mkdir(parents=True, exist_ok=True)
        settings.PREVIEWS.mkdir(parents=True, exist_ok=True)
        settings.CANDIDATES.mkdir(parents=True, exist_ok=True)
        temp_dir = Path(tempfile.mkdtemp(prefix=f".request-{job_id}-", dir=settings.JOBS))
        additions_path = temp_dir / "aanvullende-regelingen.json"
        output_path = temp_dir / "partnerpensioen-demo.html"
        if not settings.REFERENCE.is_file() or not settings.CACHE.is_dir():
            raise RuntimeError("De privébron of audiocache ontbreekt op de server.")
        atomic_json(additions_path, {"schema_version": 1, "regelingen": all_additions})
        command = [
            sys.executable, "-B", "-m", "backend.partnerpensioen.build", str(settings.REFERENCE), str(output_path),
            "--cache", str(settings.CACHE), "--additional-regulations", str(additions_path),
            "--tts-usage-file", str(settings.USAGE), "--tts-daily-limit", str(settings.DAILY_TTS_LIMIT),
        ]
        environment = {
            "PATH": "/usr/bin:/bin", "HOME": str(settings.BASE), "LANG": "C.UTF-8",
            "ELEVENLABS_API_KEY": os.environ.get("ELEVENLABS_API_KEY", ""),
        }
        if not environment["ELEVENLABS_API_KEY"]:
            raise RuntimeError("De server heeft geen ElevenLabs-sleutel voor deze beheerfunctie.")
        with file_lock(settings.BUILD_LOCK):
            source_version = source_commit()
            subprocess.run(command, check=True, timeout=BUILD_TIMEOUT, env=environment, cwd=REPOSITORY,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if not output_path.is_file() or output_path.stat().st_size > MAX_HTML:
                raise RuntimeError("De gegenereerde preview ontbreekt of is te groot.")
            digest = hashlib.sha256(output_path.read_bytes()).hexdigest()
            candidate_id = hashlib.sha256(f"{job_id}:{digest}".encode()).hexdigest()[:40]
            final_dir = settings.PREVIEWS / candidate_id
            staging_dir = settings.PREVIEWS / f".{candidate_id}.{job_id}"
            if staging_dir.exists():
                shutil.rmtree(staging_dir)
            staging_dir.mkdir(mode=0o2750)
            candidate_html = staging_dir / "partnerpensioen-demo.html"
            shutil.copyfile(output_path, candidate_html)
            candidate_html.chmod(0o640)
            staging_dir.chmod(0o2750)

            os.replace(staging_dir, final_dir)
            metadata = {"commit": candidate_id, "sha256": digest, "source_commit": source_version,
                        "request_id": job_id}
            atomic_json(settings.CANDIDATES / f"{candidate_id}.json", metadata)
            with file_lock(settings.ADMIN / "catalogus.lock"):
                rules, state, overrides = read_catalog()
                code = rule["code"]
                current = get_rule(code, rules, overrides)
                if current["partnerpensioen"] != rule["partnerpensioen"]:
                    raise PublicError(409, "De parameters zijn tijdens de generatie gewijzigd. Maak de voice-over opnieuw.")
                record_voice(code, candidate_id, output_path.read_text(encoding="utf-8"),
                             build_code=all_additions[0]["code"])
                overrides.setdefault(code, {})["voice_commit"] = candidate_id
                save_catalog(state)
            atomic_json(settings.ACTIVE_CANDIDATE, {"commit": candidate_id, "job_id": job_id})
        update_job(job_id, state="preview-ready", code=rule["code"], commit=candidate_id,
                   sha256=digest, preview_url=f"/_candidate/{candidate_id}/partnerpensioen-demo.html")
    except Exception as error:
        # Expose a stable, non-secret error message; keep stack traces and API responses private.
        if isinstance(error, subprocess.CalledProcessError):
            detail = error.stderr.decode("utf-8", "replace") if error.stderr else ""
            message = ("De voice-over kon niet worden gemaakt. "
                       + ("De dagelijkse API-limiet is bereikt." if "Daglimiet" in detail else
                          "Controleer de voice-overdienst of probeer het later opnieuw."))
        elif isinstance(error, PublicError):
            message = error.message
        else:
            message = "De voice-over kon niet worden gemaakt."
        update_job(job_id, state="failed", code=rule["code"], error=message)
        raise
    finally:
        if temp_dir is not None and temp_dir.exists():
            shutil.rmtree(temp_dir)
