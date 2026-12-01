"""The seam recording format: what one seam of `am` returned for each case a driver ran, and the check that a value is well formed.

A seam recording is written with `recording.dump` and read with `recording.load`, like a scenario recording. `problems`
names every way a value departs from the format; an empty list means it is well formed.
"""

import re

from tests.scenario.recording import PIN_COMMIT, RECORDINGS_DIR

SEAM_FORMAT = 1
"""The format's version, held by every seam recording under `format`."""

SEAMS_DIR = RECORDINGS_DIR / "seams"
"""The folder holding one `<seam>.json` per recorded seam."""

SEAM_TOP_KEYS = frozenset({"format", "seam", "am", "cases"})
"""The keys of a seam recording, exactly."""

CASE_KEYS = frozenset({"id", "call", "given", "returned", "raised", "observed"})
"""The keys of one case, exactly."""

RAISED_KEYS = frozenset({"type", "message"})
"""The keys of a case's `raised`, exactly, when it is not null."""

_SHA = re.compile(r"[0-9a-f]{40}")


def problems(value: object, name: str) -> list[str]:
    """One line per way `value` departs from the format of the seam recording `name`; empty when well formed.

    Each line starts with the field it is about, then a colon; a case's line names its index and, when it has one, its id.
    """
    if not isinstance(value, dict):
        return [f"seam recording: a {type(value).__name__}, not an object"]
    found = []
    if set(value) != SEAM_TOP_KEYS:
        found.append(f"seam recording: keys {sorted(value)}, expected {sorted(SEAM_TOP_KEYS)}")
    if "format" in value and (type(value["format"]) is not int or value["format"] != SEAM_FORMAT):
        found.append(f"format: {value['format']!r}, expected {SEAM_FORMAT}")
    if "seam" in value and value["seam"] != name:
        found.append(f"seam: {value['seam']!r}, expected {name!r}")
    if "am" in value:
        found += _am_problems(value["am"])
    if "cases" in value:
        found += _cases_problems(value["cases"])
    return found


def _am_problems(am: object) -> list[str]:
    if not isinstance(am, dict) or set(am) != {"commit"}:
        return [f"am: {am!r}, expected {{'commit': <sha>}}"]
    commit = am["commit"]
    if not isinstance(commit, str) or not _SHA.fullmatch(commit) or not commit.startswith(PIN_COMMIT):
        return [f"am.commit: {commit!r} is not a 40-hex sha starting with {PIN_COMMIT}"]
    return []


def _cases_problems(cases: object) -> list[str]:
    if not isinstance(cases, list) or not cases:
        return ["cases: not a non-empty list"]
    found: list[str] = []
    seen: set[str] = set()
    for index, case in enumerate(cases):
        where = f"cases[{index}]"
        if not isinstance(case, dict):
            found.append(f"{where}: not an object")
            continue
        case_id = case.get("id")
        if isinstance(case_id, str) and case_id:
            where = f"cases[{index}] ({case_id})"
        if set(case) != CASE_KEYS:
            found.append(f"{where}: keys {sorted(case)}, expected {sorted(CASE_KEYS)}")
            continue
        found += _case_problems(case, where, seen)
    return found


def _case_problems(case: dict, where: str, seen: set[str]) -> list[str]:
    found: list[str] = []
    case_id = case["id"]
    if not isinstance(case_id, str) or not case_id:
        found.append(f"{where}: id {case_id!r} is not a non-empty string")
    elif case_id in seen:
        found.append(f"{where}: id {case_id!r} is repeated")
    else:
        seen.add(case_id)
    if not isinstance(case["call"], str) or not case["call"]:
        found.append(f"{where}: call {case['call']!r} is not a non-empty string")
    for key in ("given", "observed"):
        if not isinstance(case[key], dict):
            found.append(f"{where}: {key} is not an object")
    raised = case["raised"]
    if raised is not None and not (
        isinstance(raised, dict) and set(raised) == RAISED_KEYS and all(isinstance(raised[key], str) for key in RAISED_KEYS)
    ):
        found.append(f"{where}: raised {raised!r} is neither null nor {{'type': str, 'message': str}}")
    if raised is not None and case["returned"] is not None:
        found.append(f"{where}: both returned and raised are set")
    return found
