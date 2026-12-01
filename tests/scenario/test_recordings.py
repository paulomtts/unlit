"""Every committed recording, read without `am`: well formed, in canonical text, of a registered scenario, and passing."""

import copy
import re

import pytest

from tests.scenario.pin_inventory import AM_TESTS, CONTRACT_TESTS, SEAM_ENTRY_PREFIXES, UNRECORDED
from tests.scenario.recorder import CHECKS, SCENARIOS, one_card_run_failures
from tests.scenario.recording import RECORDINGS_DIR, dump, load, problems

RECORDINGS = sorted(RECORDINGS_DIR.glob("*.json"))
"""The committed recordings, by file name."""

NOT_RECORDED = RECORDINGS_DIR.parent / "NOT_RECORDED.md"
"""The list of scenarios that cannot be recorded, with the reason for each; absent when there is none."""

TEST_MAP = RECORDINGS_DIR.parent / "TEST_MAP.md"
"""Each `am` test against the scenario that proves it, or `not recorded` with the reason."""

MAP_ROW = re.compile(r"^\| `(?P<test>test_\w+)(?:\[[^\]]+\])?` \| (?P<scenario>`\w+`|not recorded) \| (?P<proof>.+) \|$")
"""One row of a test map table: the `am` test, its scenario or `not recorded`, and what proves it."""

RAW_VALUES = [
    ("a uuid", re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")),
    ("a run id", re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}")),
    ("a time", re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})?")),
    ("a sha", re.compile(r"(?<![A-Za-z0-9])[0-9a-f]{40}(?![A-Za-z0-9])")),
    ("a 32-hex token", re.compile(r"(?<![A-Za-z0-9])[0-9a-f]{32}(?![A-Za-z0-9])")),
    ("a /tmp/ path", re.compile(r"/tmp/")),
    ("a live run's raw pid", re.compile(r"in pid \d+ on ")),
    ("a dead lease's raw pid", re.compile(r"held by pid \d+ on ")),
]
"""What a masked recording never holds, outside `am.commit`, each with the words a failure names it by."""

FIELD_PLACEHOLDERS = {"pid": re.compile(r"<pid:\d+>"), "host": re.compile(r"<host>"), "duration": re.compile(r"<duration>")}
"""The only string each masked field may hold; null is kept too."""

MASK_PLACEHOLDERS = ["<tmp>", "<run:1>", "<uuid:3>", "<uuid8:3>", "<time:1:", "<sha:1>", "<hex32:1>", "<pid:1>", "<host>", "<duration>"]
"""One placeholder of each mask `one_card_run` meets, all of which its masked recording holds; it meets no `timeout-seconds`,
no `stale-stamp` and no `docs-scratch`."""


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


def _masked_fields(value, path):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FIELD_PLACEHOLDERS:
                yield f"{path}.{key}", key, item
            yield from _masked_fields(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _masked_fields(item, f"{path}[{index}]")


def _raw_values(value, stem):
    body = {key: item for key, item in value.items() if key != "am"}
    patterns = [*RAW_VALUES, ("the sandbox's folder name", re.compile(re.escape(f"unlit-{stem}-")))]
    for path, text in _texts(body, "recording"):
        for words, pattern in patterns:
            found = pattern.search(text)
            if found:
                yield f"{path} holds {words}: {found.group(0)!r}"
    for path, key, item in _masked_fields(body, "recording"):
        if item is not None and not (isinstance(item, str) and FIELD_PLACEHOLDERS[key].fullmatch(item)):
            yield f"{path} is {item!r}, not a placeholder"


def test_at_least_one_recording_is_committed():
    assert RECORDINGS != []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_well_formed(path):
    found = problems(load(path), path.stem)

    assert found == [], "\n".join([f"{path.name}:", *found])


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_in_canonical_text(path):
    assert path.read_text(encoding="utf-8") == dump(load(path)), f"{path.name} is not in dump's canonical text"


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_holds_no_raw_varying_value(path):
    found = next(_raw_values(load(path), path.stem), None)

    assert found is None, f"{path.name}: {found}"


def test_the_one_card_recording_shows_each_mask():
    text = (RECORDINGS_DIR / "one_card_run.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in MASK_PLACEHOLDERS if placeholder not in text] == []


def test_each_recording_names_a_registered_scenario():
    assert [path.stem for path in RECORDINGS if path.stem not in SCENARIOS] == []


def test_the_one_card_recording_shows_a_passing_run():
    assert one_card_run_failures(load(RECORDINGS_DIR / "one_card_run.json")) == []


def test_a_one_card_recording_with_an_escalated_run_fails_its_checks():
    escalated = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    escalated["commands"][0]["envelope"]["data"]["status"] = "escalated"

    assert one_card_run_failures(escalated) == ["run: data.status is 'escalated', expected 'done'"]


def test_no_scenario_is_both_recorded_and_listed_as_not_recorded():
    listed = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []

    assert [path.stem for path in RECORDINGS if f"## {path.stem}" in listed] == []


def test_a_one_card_recording_whose_agent_log_read_was_refused_fails_its_checks():
    refused = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    read = next(entry for entry in refused["reads"]["logs"] if "--attempt" in entry["argv"])
    read["exit_code"] = 3
    read["envelope"] = {"ok": False, "error": {"type": "UnknownAttemptError", "message": "no attempt"}}

    failures = one_card_run_failures(refused)

    assert len(failures) == 1
    assert failures[0].startswith(f"am {' '.join(read['argv'])}: exit 3")
    assert failures[0].endswith("expected ok")


def _phase(value, kind):
    return next(phase for phase in value["final_status"]["stories"][0]["subtasks"][0]["phases"] if phase["kind"] == kind)


def _refuse(entry, error_type):
    entry["exit_code"] = 3
    entry["envelope"] = {"ok": False, "error": {"type": error_type, "message": "refused"}}


def _branch(value):
    return value["commands"][0]["envelope"]["data"]["branch"]


def _subtask_change(value):
    subtask = value["cards"]["subtask"]
    return next(change for change in value["board"]["changes"] if change["id"] == subtask)


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(
            lambda r: r["commands"][0]["envelope"]["data"].update(failed_phase="verify"),
            "run: data.failed_phase",
            id="a run with a failed phase fails",
        ),
        pytest.param(lambda r: r["commands"][0].update(exit_code=1), "run: exit 1", id="a run that exits 1 fails"),
        pytest.param(lambda r: _refuse(r["reads"]["status"], "E"), "status: exit 3", id="a refused status read fails"),
        pytest.param(lambda r: _refuse(r["reads"]["runs"], "E"), "runs: exit 3", id="a refused runs read fails"),
        pytest.param(lambda r: _refuse(r["reads"]["events"], "E"), "events: exit 3", id="a refused events read fails"),
        pytest.param(lambda r: r["final_status"].update(run="failed"), "final_status.run", id="a run not done fails"),
        pytest.param(
            lambda r: r["final_status"]["stories"][0]["subtasks"].append({"card_id": "x", "status": "done", "phases": []}),
            "final_status: [2] subtasks",
            id="a second subtask fails",
        ),
        pytest.param(
            lambda r: r["final_status"]["stories"][0].update(status="escalated"), "story ", id="a story not done fails"
        ),
        pytest.param(
            lambda r: r["final_status"]["stories"][0]["subtasks"][0].update(status="escalated"),
            "subtask ",
            id="a subtask not done fails",
        ),
        pytest.param(lambda r: _phase(r, "agent").update(status="failed"), "phase ", id="a phase not done fails"),
        pytest.param(
            lambda r: _phase(r, "agent")["attempts"][0].update(exit_code=1),
            "phase ",
            id="an attempt that exits 1 fails",
        ),
        pytest.param(lambda r: r["events"][1].update(seq=5), "events: seq", id="an event seq that skips fails"),
        pytest.param(
            lambda r: r["events"][1].update(gseq=r["events"][0]["gseq"]),
            "events: gseq",
            id="a gseq that does not increase fails",
        ),
        pytest.param(lambda r: r["events"][0].update(event="nope"), "events: unknown kinds", id="an unknown event kind fails"),
        pytest.param(lambda r: r["board"]["after"][0].update(status="todo"), "board.after", id="a card not done fails"),
        pytest.param(
            lambda r: _subtask_change(r).update(comments_added=[]),
            "board: the subtask gained",
            id="a subtask without am's comment fails",
        ),
        pytest.param(
            lambda r: _subtask_change(r)["comments_added"][0].update(author="someone"),
            "board: the subtask gained",
            id="a comment by another author fails",
        ),
        pytest.param(
            lambda r: _subtask_change(r)["comments_added"][0].update(body="no key"),
            "board: the subtask gained",
            id="a comment without the am key fails",
        ),
        pytest.param(
            lambda r: r["git"]["changes"]["created"].append("stray"),
            "git.changes.created",
            id="a branch created besides the run's fails",
        ),
        pytest.param(
            lambda r: r["git"]["after"]["branches"].update(main="0" * 40), "git: main moved", id="a moved main fails"
        ),
        pytest.param(
            lambda r: r["git"]["after"]["contains"].update({_branch(r): []}),
            "git.after.contains",
            id="a run branch that does not hold main fails",
        ),
        pytest.param(
            lambda r: _refuse(next(e for e in r["reads"]["logs"] if "--attempt" not in e["argv"] and e["exit_code"] == 3), "E"),
            "am logs",
            id="a deterministic log read refused with another error fails",
        ),
    ],
)
def test_each_pass_check_of_one_card_run_names_its_failure(change, start):
    value = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    change(value)

    failures = one_card_run_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_passes_its_check(path):
    assert CHECKS[path.stem](load(path)) == []


def _map_sections():
    sections, current = {}, None
    for line in TEST_MAP.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = sections.setdefault(line[3:].strip(), [])
        elif current is not None and MAP_ROW.match(line):
            current.append(MAP_ROW.match(line).groupdict())
    return sections


def test_the_map_has_a_row_for_every_am_test_in_its_order():
    sections = _map_sections()

    for file, tests in {**AM_TESTS, **CONTRACT_TESTS}.items():
        assert list(dict.fromkeys(row["test"] for row in sections[file])) == tests, file


def test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped():
    named = {row["scenario"].strip("`") for rows in _map_sections().values() for row in rows if row["scenario"] != "not recorded"}
    recorded = {path.stem for path in RECORDINGS}

    assert sorted(named - recorded) == []
    assert sorted(recorded - named - {"one_card_run"}) == []


def test_every_test_left_unrecorded_has_a_reason_and_an_entry():
    rows = [(section, row) for section, found in _map_sections().items() for row in found if row["scenario"] == "not recorded"]
    headings = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
    listed = [name for name in headings if not name.startswith(SEAM_ENTRY_PREFIXES)]

    assert [(section, row["test"]) for section, row in rows] == list(UNRECORDED)
    for section, row in rows:
        cited = [name for name in listed if f"`{name}`" in row["proof"]]
        assert cited == [name for name in [UNRECORDED[(section, row["test"])]] if name is not None], row["test"]
    assert sorted(listed) == sorted({name for name in UNRECORDED.values() if name is not None})
    assert [name for name in listed if name in SCENARIOS] == []


LANE_RECORDINGS = (
    "milestone_parked_continues",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "parallel_relaunch_after_escalation",
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "detached_board_pause_resume",
    "live_pause_resume",
    "live_cancel_relaunch",
    "live_reset_relaunch",
    "multi_two_prefixes",
    "store_two_processes_in_order",
)
"""The recordings made in the lane form or the board form: their lanes or runs ran at once."""


@pytest.mark.parametrize("name", LANE_RECORDINGS)
def test_the_lane_recordings_hold_their_properties(name):
    path = RECORDINGS_DIR / f"{name}.json"
    value = load(path)

    assert value["observed"]["order"] == "lanes"
    assert "<time:" not in path.read_text(encoding="utf-8")
    assert [held for properties in value["observed"]["properties"] for held in properties.values() if held is not True] == []


def test_the_one_lane_recording_has_story_a_before_story_b():
    value = load(RECORDINGS_DIR / "parallel_one_lane.json")

    assert value["observed"]["properties"][0]["a_before_b"] is True


def test_not_recorded_names_each_entry_once():
    listed = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]

    assert sorted({name for name in listed if listed.count(name) > 1}) == []
