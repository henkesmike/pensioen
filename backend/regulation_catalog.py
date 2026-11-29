"""Persistent names, visibility and voice-over references for the public catalogue."""
import json
import re

from . import settings
from .storage import COMMIT_RE, PublicError, atomic_json, file_lock, load_json, read_regulations

STATIC_CODES = frozenset("ABCDE")
STATIC_E = {
    "id": "regeling-e", "code": "E", "naam": "Fictieve regeling E",
    "partnerpensioen": {"percentage_pensioengevend_salaris": 45, "uitloop_maanden": 1},
}


def read_catalog():
    rules, state = read_regulations()
    if not any(rule["code"] == "E" for rule in rules):
        rules = [*rules, STATIC_E]
    overrides = state.setdefault("beheer", {})
    return {rule["code"]: rule for rule in rules}, state, overrides


def save_catalog(state):
    atomic_json(settings.SUPPLEMENT, state)


def voice_commit(settings_for_rule):
    commit = settings_for_rule.get("voice_commit")
    return commit if isinstance(commit, str) and COMMIT_RE.fullmatch(commit) else None


def catalogue():
    rules, _, overrides = read_catalog()
    return [
        {"code": code, "naam": details.get("naam", f"Regeling {code}" if code in STATIC_CODES else rule["naam"]),
         "percentage": rule["partnerpensioen"]["percentage_pensioengevend_salaris"],
         "maanden": rule["partnerpensioen"]["uitloop_maanden"],
         "voiceOver": code in STATIC_CODES or voice_commit(details) is not None}
        for code, rule in sorted(rules.items(), key=lambda item: (len(item[0]), item[0]))
        if not (details := overrides.get(code, {})).get("verwijderd")
    ]


def get_rule(code, rules, overrides):
    if not isinstance(code, str) or code not in rules or overrides.get(code, {}).get("verwijderd"):
        raise PublicError(404, "Regeling niet gevonden.")
    return rules[code]


def name_from(payload, *, required=True):
    name = payload.get("naam")
    if name is None and not required:
        return None
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80 or not name.strip().isprintable():
        raise PublicError(400, "Vul een naam van 1 tot en met 80 tekens in.")
    return name.strip()


def generated_playback(code):
    rules, _, overrides = read_catalog()
    get_rule(code, rules, overrides)
    commit = voice_commit(overrides.get(code, {}))
    if commit is None:
        raise PublicError(404, "De voice-over is nog niet beschikbaar.")
    playback = load_json(settings.VOICES / f"{commit}.json", {})
    if playback.get("code") != code:
        raise PublicError(404, "De voice-over is nog niet beschikbaar.")
    return playback["playback"]


def record_voice(code, commit, output):
    match = re.search(r"^const variants = (.+);$", output, re.MULTILINE)
    if not match:
        raise RuntimeError("De gegenereerde film bevat geen varianten.")
    playback = json.loads(match[1])[code]
    atomic_json(settings.VOICES / f"{commit}.json", {"code": code, "playback": playback})

def recover_existing_voices():
    """Keep completed jobs from the previous management workflow available."""
    with file_lock(settings.ADMIN / "catalogus.lock"):
        rules, state, overrides = read_catalog()
        changed = False
        for path in settings.JOBS.glob("*.json"):
            try:
                job = load_json(path, {})
            except (OSError, ValueError):
                continue
            if not isinstance(job, dict):
                continue
            code, commit = job.get("code"), job.get("commit")
            if (job.get("state") != "preview-ready" or code not in rules or code in STATIC_CODES
                    or not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit)):
                continue
            details = overrides.setdefault(code, {})
            if details.get("verwijderd") or voice_commit(details):
                continue
            target = settings.PREVIEWS / commit / "partnerpensioen-demo.html"
            try:
                record_voice(code, commit, target.read_text(encoding="utf-8"))
            except (OSError, RuntimeError, ValueError, KeyError):
                continue
            details["voice_commit"] = commit
            changed = True
        if changed:
            save_catalog(state)
