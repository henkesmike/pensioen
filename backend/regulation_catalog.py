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


PARAMETERS = (
    {"key": "percentage", "id": "percentage", "label": "Dekkingspercentage van pensioengevend salaris",
     "field": "percentage_pensioengevend_salaris", "min": 1, "max": 100, "unit": "%"},
    {"key": "months", "id": "maanden", "label": "Duur van voorlopige dekking",
     "field": "uitloop_maanden", "min": 1, "max": 120, "unit": "maanden"},
)


def parameter_values(payload):
    if set(payload) != {parameter["key"] for parameter in PARAMETERS}:
        raise PublicError(400, "Vul alle regelingsparameters in.")
    values = {}
    for parameter in PARAMETERS:
        value = payload[parameter["key"]]
        minimum, maximum = parameter["min"], parameter["max"]
        if type(value) is not int or not minimum <= value <= maximum:
            raise PublicError(400, f"{parameter['label']}: vul een heel getal van {minimum} tot en met {maximum} in.")
        values[parameter["field"]] = value
    return values


def voice_source(code, details):
    if voice_commit(details):
        return "generated"
    if code in STATIC_CODES and "partnerpensioen" not in details:
        return "static"
    return None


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
    result = []
    for code in sorted(rules, key=lambda item: (len(item), item)):
        details = overrides.get(code, {})
        if details.get("verwijderd"):
            continue
        rule = get_rule(code, rules, overrides)
        values = rule["partnerpensioen"]
        source = voice_source(code, details)
        result.append({
            "code": code, "naam": rule["naam"], "voiceOver": source is not None, "voiceSource": source,
            "parameters": {parameter["key"]: values[parameter["field"]] for parameter in PARAMETERS},
            "percentage": values["percentage_pensioengevend_salaris"], "maanden": values["uitloop_maanden"],
        })
    return result


def get_rule(code, rules, overrides):
    if not isinstance(code, str) or code not in rules:
        raise PublicError(404, "Regeling niet gevonden.")
    details = overrides.get(code, {})
    if details.get("verwijderd"):
        raise PublicError(404, "Regeling niet gevonden.")
    rule = rules[code]
    return {**rule, "naam": details.get("naam", f"Regeling {code}" if code in STATIC_CODES else rule["naam"]),
            "partnerpensioen": details.get("partnerpensioen", rule["partnerpensioen"])}


def check_duplicate(values, rules, overrides, exclude=None):
    for code in rules:
        if code != exclude and not overrides.get(code, {}).get("verwijderd"):
            if get_rule(code, rules, overrides)["partnerpensioen"] == values:
                raise PublicError(409, "Deze combinatie bestaat al.")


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


def record_voice(code, commit, output, *, build_code=None):
    match = re.search(r"^const variants = (.+);$", output, re.MULTILINE)
    if not match:
        raise RuntimeError("De gegenereerde film bevat geen varianten.")
    playback = json.loads(match[1])[build_code or code]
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
            if details.get("verwijderd") or "partnerpensioen" in details or voice_commit(details):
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
