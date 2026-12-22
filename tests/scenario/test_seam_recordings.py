"""Every committed seam recording, read without `am`: well formed, canonical, of a registered seam, masked, and passing."""

import re
from pathlib import Path

import pytest

from tests.scenario.pin_inventory import LAUNCHER_NOT_RECORDED, STEPS_IN_PART, STEPS_NOT_RECORDED
from tests.scenario.recording import dump, load
from tests.scenario.seam_recorder import SEAMS, launcher_failures
from tests.scenario.seam_recording import SEAMS_DIR, problems
from tests.scenario.steps_cases import steps_failures

SEAM_RECORDINGS = sorted(SEAMS_DIR.glob("*.json"))
"""The committed seam recordings, by file name."""

NOT_RECORDED = Path(__file__).parent / "NOT_RECORDED.md"
"""The list of what cannot be recorded, with the reason for each."""

RAW_VALUES = [
    ("a /tmp/ path", re.compile(r"/tmp/")),
    ("a virtual environment's path", re.compile(r"/\.venv/")),
    ("the pass folder's name", re.compile(r"unlit-seam-")),
    ("a uuid", re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")),
    ("a 40-hex run", re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")),
    ("a timed-out command's seconds", re.compile(r"timed out after \d+\.\d+ seconds")),
    ("a stale ref's time stamp", re.compile(r"/[0-9a-f]{8}-\d{8}T\d{6}Z")),
    ("docs_commit's scratch folder", re.compile(r"/agent-manager-docs-commit-(?!<scratch>)")),
]
"""What a masked seam recording never holds, outside `am`, each with the words a failure names it by."""


def _texts(value, path):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield f"{path}.{key} (the key)", key
            yield from _texts(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _texts(item, f"{path}[{index}]")


def _durations(value, path):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "duration":
                yield f"{path}.{key}", item
            yield from _durations(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _durations(item, f"{path}[{index}]")


def _raw_values(value):
    body = {key: item for key, item in value.items() if key != "am"}
    for path, text in _texts(body, "recording"):
        for words, pattern in RAW_VALUES:
            found = pattern.search(text)
            if found:
                yield f"{path} holds {words}: {found.group(0)!r}"
    for path, item in _durations(body, "recording"):
        if item not in ("<duration>", None):
            yield f"{path} is {item!r}, not <duration>"


def _listed(prefix):
    lines = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []
    return [line.removeprefix(prefix) for line in lines if line.startswith(prefix)]


def test_at_least_one_seam_recording_is_committed():
    assert SEAM_RECORDINGS != []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_is_well_formed(path):
    found = problems(load(path), path.stem)

    assert found == [], "\n".join([f"{path.name}:", *found])


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_is_in_canonical_text(path):
    assert path.read_text(encoding="utf-8") == dump(load(path)), f"{path.name} is not in dump's canonical text"


def test_each_seam_recording_names_a_registered_seam():
    assert [path.stem for path in SEAM_RECORDINGS if path.stem not in SEAMS] == []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_holds_no_raw_varying_value(path):
    found = next(_raw_values(load(path)), None)

    assert found is None, f"{path.name}: {found}"


def test_the_launcher_recording_passes_its_checks():
    assert launcher_failures(load(SEAMS_DIR / "launcher.json")) == []


def test_the_launcher_recording_shows_its_placeholders():
    text = (SEAMS_DIR / "launcher.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in ("<duration>", "<seconds>", "<tmp>/work/", "<python>") if placeholder not in text] == []


def test_no_launcher_case_is_both_recorded_and_listed():
    recorded = {case["id"] for case in load(SEAMS_DIR / "launcher.json")["cases"]}
    listed = _listed("## launcher: ")

    assert [name for name in listed if name in recorded] == []
    assert [name for name in listed if name not in LAUNCHER_NOT_RECORDED] == []
    assert sorted(listed) == sorted(LAUNCHER_NOT_RECORDED)


def test_the_steps_recording_passes_its_checks():
    assert steps_failures(load(SEAMS_DIR / "steps.json")) == []


def test_the_steps_recording_shows_its_placeholders():
    text = (SEAMS_DIR / "steps.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in ("<case>/", "<sha:", "<stamp>", "<card:", "<scratch>") if placeholder not in text] == []


def test_no_steps_case_is_both_recorded_and_listed():
    recorded = {case["id"] for case in load(SEAMS_DIR / "steps.json")["cases"]}
    not_recorded = _listed("## steps: ")
    in_part = _listed("## steps, in part: ")

    assert [name for name in not_recorded if name in recorded] == []
    assert sorted(not_recorded) == sorted(STEPS_NOT_RECORDED)
    assert sorted(in_part) == sorted(STEPS_IN_PART)
    assert [case_id for case_id in STEPS_IN_PART.values() if case_id not in recorded] == []
