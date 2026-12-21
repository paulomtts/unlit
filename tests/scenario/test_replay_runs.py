"""The replay: each replayed scenario run against `unlit` gives its recording's expected form, and the support the replay
rests on (the shims, the sandbox, the renaming back, the expectations, the replay map) does what it says."""

import copy
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import (
    contract_run,
    detached_board_pause_resume,
    detached_pause_resume,
    detached_run,
    drive,
    recorder,
    recording,
    sandbox,
    store_contention,
)
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import CARD_SHAPE_LABEL, CARD_SHAPE_MESSAGE, EXPECTATIONS, SCHEMA_DESCRIPTIONS, expected_form
from tests.scenario.replay_seams import (
    CARD_SHAPE_REFUSED,
    SEAMS,
    UNLIT_BOARDS,
    UNLIT_PAUSE_RUNS,
    UNLIT_RUN_DIR,
    UNLIT_RUNS,
    UNLIT_STORE_NAME,
    check_form,
    unlit_boards_folder,
    unlit_run_dir,
    unlit_runs_folder,
)
from tests.scenario.replay_subject import (
    CHECK_SEAMS,
    CHECKED_ONLY,
    REPLAYED,
    REPOSITORY,
    SHIM_FOLDER,
    as_am,
    build_replay_sandbox,
    in_am_form,
    install_shims,
    replay,
    replay_pin,
)

DIFF_LINES = 200
"""The most lines of the diff between the expected form and the replay a failure shows."""

REPORTED = ("AM_VERIFY_JSON", "UNLIT_VERIFY_JSON", "REPLAY_PROBE")
"""The variables the shims' test target reports."""

TARGET_BODY = """import json
import os
import sys

print(json.dumps({"argv": sys.argv[1:], "env": {name: os.environ.get(name) for name in NAMES}}))
sys.exit(3 if sys.argv[1:2] == ["fail"] else 0)
"""

DEVIATIONS = REPOSITORY / "docs" / "project" / "engine-deviations.md"
"""The document whose sections decide every expectation."""

REPLAY_MAP = REPOSITORY / "docs" / "project" / "engine-test-map" / "replay.md"
"""The replay map: one row per scenario."""

VERDICTS = frozenset({"replayed", "deviation", "left"})
"""The verdicts a row of the replay map may hold."""

LEFT_NOTE = re.compile(r"card 03\.5\.9\.[2-7], ")
"""How a `left` row's note starts: the card of S9 that replays it."""

DEVIATION_LINK = re.compile(r"\(\.\./engine-deviations\.md#(?P<anchor>[^)\s]+)\)")
"""A link from the replay map into a section of `engine-deviations.md`."""

STORY_BOARD = {"before": [
    {"id": "<uuid:1>", "parent_id": None, "status": "todo", "blocked_by": []},
    {"id": "<uuid:2>", "parent_id": "<uuid:1>", "status": "todo", "blocked_by": ["<uuid:3>"]},
    {"id": "<uuid:3>", "parent_id": "<uuid:1>", "status": "Done", "blocked_by": []},
    {"id": "<uuid:4>", "parent_id": "<uuid:1>", "status": "Canceled", "blocked_by": []},
    {"id": "<uuid:5>", "parent_id": "<uuid:3>", "status": "todo", "blocked_by": []},
    {"id": "<uuid:6>", "parent_id": "<uuid:2>", "status": "todo", "blocked_by": []},
]}
"""A recorded board: milestone 1, its live stories 3 then 2 (2 waits on 3), story 4 out of play, subtasks 5 and 6."""

CI = REPOSITORY / ".github" / "workflows" / "ci.yml"
"""The repository's CI workflow."""

BWRAP_STEPS = (
    "      - run: sudo apt-get update && sudo apt-get install -y bubblewrap",
    "      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then"
    " sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi",
    "      - run: bwrap --unshare-pid --dev-bind / / true",
)
"""The `scenario` job's steps that install `bwrap` and prove it can make a PID namespace, in order."""


def _anchors(text: str) -> set[str]:
    return {re.sub(r"[^\w\- ]", "", line[3:].strip().lower()).replace(" ", "-") for line in text.splitlines() if line.startswith("## ")}


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    if isinstance(value, dict):
        return [text for key, item in value.items() for text in [key, *_strings(item)]]
    return []


def _map_rows() -> list[dict[str, str]]:
    lines = REPLAY_MAP.read_text(encoding="utf-8").split("\n## Scenarios\n", 1)[1].split("\n## ", 1)[0].splitlines()
    table = [line for line in lines if line.startswith("|")]
    header = [cell.strip().replace("`", "") for cell in table[0].strip("|").split("|")]
    return [dict(zip(header, (cell.strip() for cell in line.strip("|").split("|")), strict=True)) for line in table[2:]]


def _apply_seams(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for module, attribute in [CHECK_SEAMS[name]] if name in CHECK_SEAMS else []:
        monkeypatch.setattr(module, attribute, in_am_form(getattr(module, attribute)))
    for seam in SEAMS.get(name, ()):
        if isinstance(seam.owner, dict):
            monkeypatch.setitem(seam.owner, seam.name, seam.wrap(seam.owner[seam.name]))
        else:
            monkeypatch.setattr(seam.owner, seam.name, seam.wrap(getattr(seam.owner, seam.name)))


@pytest.mark.parametrize("name", list(REPLAYED))
def test_the_replay_matches_its_recording(name, tmp_path, monkeypatch):
    _apply_seams(name, monkeypatch)

    value = replay(name, tmp_path)

    assert recorder.CHECKS[name](check_form(name)(value)) == []
    expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
    diff = difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm="")
    assert replayed == expected, "\n".join(list(diff)[:DIFF_LINES])


@pytest.mark.parametrize("name", list(CHECKED_ONLY))
def test_a_scenario_whose_form_is_left_still_passes_its_checks(name, tmp_path, monkeypatch):
    _apply_seams(name, monkeypatch)

    value = replay(name, tmp_path)

    assert recorder.CHECKS[name](check_form(name)(value)) == []


def test_a_checked_only_scenario_is_never_also_replayed():
    assert set(CHECKED_ONLY) & set(REPLAYED) == set()


def test_the_detached_board_reads_unlits_boards_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        unlit_boards_folder(built),
        SEAMS["detached_board"],
        (UNLIT_BOARDS.owner, UNLIT_BOARDS.name),
        UNLIT_BOARDS.wrap(detached_run.boards_folder),
    ) == (built.data_home / "unlit" / "boards", (UNLIT_BOARDS,), (detached_run, "boards_folder"), unlit_boards_folder)


@pytest.mark.parametrize(
    "shim, args, added, code, argv, reported",
    [
        pytest.param("am", ["run", "--card", "x"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["run", "--card", "x"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": '["true"]', "REPLAY_PROBE": "kept"},
                     id="am-moves-the-verify-list-to-unlit"),
        pytest.param("am", ["run"], {"AM_VERIFY_JSON": ""}, 0, ["run"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": "", "REPLAY_PROBE": "kept"},
                     id="am-keeps-an-empty-verify-list-empty"),
        pytest.param("am", ["runs"], {}, 0, ["runs"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-without-a-verify-list-adds-none"),
        pytest.param("am", ["run", "--verify", "git rev-parse --verify HEAD"], {}, 0,
                     ["run", "--verify", "git rev-parse --verify HEAD"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-an-argument-with-spaces-on-whole"),
        pytest.param("am", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-back-the-exit-code"),
        pytest.param("brd", ["list"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["list"],
                     {"AM_VERIFY_JSON": '["true"]', "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-changes-no-variable"),
        pytest.param("brd", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-hands-back-the-exit-code"),
    ],
)
def test_the_shims_hand_unlit_the_arguments_and_the_verify_list(shim, args, added, code, argv, reported, tmp_path):
    target = tmp_path / "target"
    target.write_text(f"#!{sys.executable}\nNAMES = {REPORTED!r}\n{TARGET_BODY}", encoding="utf-8")
    target.chmod(0o755)
    am, brd = install_shims(tmp_path / SHIM_FOLDER, target=target)
    env = {name: value for name, value in os.environ.items() if name not in REPORTED}
    env.update({"REPLAY_PROBE": "kept", **added})

    completed = subprocess.run(
        [str({"am": am, "brd": brd}[shim]), *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        check=False,
    )

    assert (completed.returncode, json.loads(completed.stdout)) == (code, {"argv": argv, "env": reported}), completed.stderr


def test_a_replay_sandbox_answers_am_and_brd_as_unlit(tmp_path):
    built = build_replay_sandbox(tmp_path)

    found = [shutil.which(name, path=built.env["PATH"]) for name in ("am", "brd")]
    listing = drive.run_am(built, replay_pin(), "runs", "--repo-dir", str(built.root))

    assert [Path(path) for path in found] == [tmp_path / SHIM_FOLDER / "am", tmp_path / SHIM_FOLDER / "brd"]
    assert drive.answered_ok(listing), drive.printed(listing)
    assert listing["envelope"]["data"]["runs"] == []
    assert sandbox.brd(built, "list") == []
    assert drive.run_dir(built, "x").parent.resolve() == (built.data_home / "unlit" / "runs").resolve()


@pytest.mark.parametrize("name", list(REPLAYED))
def test_as_am_undoes_as_unlit(name):
    loaded = recording.load(recording.RECORDINGS_DIR / f"{name}.json")

    assert as_am(as_unlit(loaded)) == loaded


@pytest.mark.parametrize(
    "text, expected",
    [
        pytest.param("unlit-key: a", "am-key: a", id="the-key-prefix"),
        pytest.param("UNLIT_RUN_ID", "AM_RUN_ID", id="a-variable"),
        pytest.param("run unlit status", "run am status", id="the-word"),
        pytest.param("unlit-docs-commit-x", "unlit-docs-commit-x", id="not-inside-a-hyphenated-name"),
        pytest.param("x_unlit", "x_unlit", id="not-after-an-underscore"),
        pytest.param("unlitted", "unlitted", id="not-inside-a-longer-word"),
        pytest.param("data/unlit/runs", "data/am/runs", id="between-slashes"),
    ],
)
def test_as_am_renames_each_form_back(text, expected):
    assert as_am(text) == expected


def test_as_am_rebuilds_lists_and_dicts_and_leaves_its_input():
    value = {"UNLIT_X": ["unlit", 3, None, True, {"unlit": 1.5}]}
    kept = copy.deepcopy(value)

    renamed = as_am(value)

    assert (renamed, value) == ({"AM_X": ["am", 3, None, True, {"am": 1.5}]}, kept)


CRITIC_AM, CRITIC_UNLIT = SCHEMA_DESCRIPTIONS[3]

CLAIMED_RUN = {
    "argv": ["run", "--card", "<uuid:4>"],
    "envelope": {"error": {"message": "card <uuid:4> is being driven by run <run:1>", "type": "ClaimedError"}, "ok": False},
    "exit_code": 3,
    "stderr": "",
    "stdout": None,
}
"""A command before the milestone dry run, which the card-shape rewrite leaves as it is."""

PREVIEWED = {
    "argv": ["run", "--milestone", "<uuid:1>", "--dry-run"],
    "envelope": {"data": {"levels": [], "max_concurrent": 4}, "ok": True},
    "exit_code": 0,
    "stderr": "",
    "stdout": None,
}
"""The milestone dry run as recorded: a preview at exit 0."""

REFUSED = {
    "argv": ["run", "--milestone", "<uuid:1>", "--dry-run"],
    "envelope": {"error": {"message": CARD_SHAPE_MESSAGE, "type": "CardShapeError"}, "ok": False},
    "exit_code": 3,
    "stderr": "",
    "stdout": None,
}
"""The same dry run as `unlit` answers it: the card-shape refusal at exit 3, its argv, stderr and stdout kept."""


def dry_run_body(scenario: str, dry_run: dict, label: str = CARD_SHAPE_LABEL) -> dict:
    """A small replayed body of `scenario`: a claimed card run, then `dry_run` under `label`."""
    return {
        "cards": {"M": "<uuid:1>"},
        "commands": [CLAIMED_RUN, dry_run],
        "observed": {"created": {label: []}, "labels": ["claimed", label]},
        "scenario": scenario,
    }


@pytest.mark.parametrize(
    "name, before, after",
    [
        pytest.param("run-tree", "<tmp>/sandbox/data/agent-manager/runs/x", "<tmp>/sandbox/data/unlit/runs/x",
                     id="run-tree-rewrites-the-run-tree"),
        pytest.param("run-tree", "<tmp>/sandbox/agent-manager", "<tmp>/sandbox/agent-manager",
                     id="run-tree-leaves-another-agent-manager"),
        pytest.param("iso-datetime", {"started_at": "<time:3:space-offset>"}, {"started_at": "<time:3:iso-offset>"},
                     id="iso-datetime-rewrites-a-started-at"),
        pytest.param("iso-datetime", {"at": "<time:3:space-offset>"}, {"at": "<time:3:space-offset>"},
                     id="iso-datetime-leaves-another-key"),
        pytest.param("iso-datetime", {"ended_at": "<lane-time:space-offset>"}, {"ended_at": "<lane-time:iso-offset>"},
                     id="iso-datetime-rewrites-a-lane-ended-at"),
        pytest.param("iso-datetime", {"ts": "<lane-time:space-offset>"}, {"ts": "<lane-time:space-offset>"},
                     id="iso-datetime-leaves-a-lane-time-under-another-key"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:iso-z>"}, {"started_at": "<lane-time:iso-z>"},
                     id="iso-datetime-leaves-a-lane-iso-z"),
        pytest.param("iso-datetime", {"ended_at": "<lane-time:iso-offset>"}, {"ended_at": "<lane-time:iso-offset>"},
                     id="iso-datetime-leaves-a-lane-iso-offset"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:space-naive>"}, {"started_at": "<lane-time:space-naive>"},
                     id="iso-datetime-leaves-a-lane-space-naive"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:space-offset> late"},
                     {"started_at": "<lane-time:space-offset> late"},
                     id="iso-datetime-leaves-a-lane-time-inside-a-longer-string"),
        pytest.param("iso-datetime", {"runs": [{"started_at": "<lane-time:space-offset>", "ts": "<lane-time:space-offset>"}]},
                     {"runs": [{"started_at": "<lane-time:iso-offset>", "ts": "<lane-time:space-offset>"}]},
                     id="iso-datetime-rewrites-a-lane-time-inside-a-list"),
        pytest.param("repo-docs-root",
                     "## repo_docs\nno CLAUDE.md or AGENTS.md at <tmp>/sandbox/project/.claude/worktrees/m1/task-subtask-<uuid8:3>\n",
                     "## repo_docs\nno CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n",
                     id="repo-docs-root-rewrites-the-worktree"),
        pytest.param("repo-docs-root", "no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n",
                     "no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n", id="repo-docs-root-leaves-the-repository"),
        pytest.param("result-schemas", [f'"description": "{CRITIC_AM}"'], [f'"description": "{CRITIC_UNLIT}"'],
                     id="result-schemas-rewrites-an-am-description"),
        pytest.param("result-schemas", ["The `critic` phase's result file."], ["The `critic` phase's result file."],
                     id="result-schemas-leaves-an-unrelated-string"),
        pytest.param("card-shape-refusal", dry_run_body("contract_run", PREVIEWED), dry_run_body("contract_run", REFUSED),
                     id="card-shape-refusal-rewrites-the-dry-run"),
        pytest.param("card-shape-refusal", dry_run_body("contract_runs", PREVIEWED), dry_run_body("contract_runs", PREVIEWED),
                     id="card-shape-refusal-leaves-another-scenarios-dry-run"),
        pytest.param("card-shape-refusal", dry_run_body("contract_run", PREVIEWED, "dry-run-no-board"),
                     dry_run_body("contract_run", PREVIEWED, "dry-run-no-board"),
                     id="card-shape-refusal-leaves-a-body-without-the-label"),
        pytest.param("card-shape-refusal", [dry_run_body("contract_run", PREVIEWED)], [dry_run_body("contract_run", PREVIEWED)],
                     id="card-shape-refusal-leaves-a-body-inside-a-list"),
        pytest.param("card-shape-refusal", "dry-run-creates-nothing", "dry-run-creates-nothing",
                     id="card-shape-refusal-leaves-a-string"),
        pytest.param("relaunch-flags", ["branch: c1/task-x-<uuid8:4>\nrelaunch: `unlit run --card <uuid:4>`"],
                     ["branch: c1/task-x-<uuid8:4>\nrelaunch: `unlit run --card <uuid:4> --branch-prefix c1 --base-branch main`"],
                     id="relaunch-flags-gives-a-cancel-comment-its-branches-prefix"),
        pytest.param("relaunch-flags", {"scenario": "integrate_red_suite", "body": "next: `unlit run --milestone <uuid:1>`"},
                     {"scenario": "integrate_red_suite",
                      "body": "next: `unlit run --milestone <uuid:1> --branch-prefix m3 --base-branch main`"},
                     id="relaunch-flags-gives-a-run-end-comment-the-scenarios-prefix"),
        pytest.param("relaunch-flags", {"scenario": "contract_run", "body": "next: `unlit run --milestone <uuid:1>`"},
                     {"scenario": "contract_run", "body": "next: `unlit run --milestone <uuid:1>`"},
                     id="relaunch-flags-leaves-another-scenarios-run-end"),
        pytest.param("relaunch-flags", "start new work with `unlit run --card`", "start new work with `unlit run --card`",
                     id="relaunch-flags-leaves-a-refusal"),
        pytest.param("escalated-resume", "(found: <uuid:3>=escalated); `unlit status <run:2>` shows the run as it stands",
                     "(found: <uuid:3>=escalated); `unlit status <run:2>` shows the run as it stands; it has no verification"
                     " suite, and a resume cannot add one to the walk it continues: start it again with `unlit run --card"
                     " <uuid:3> --branch-prefix c1 --base-branch main --verify <command>`",
                     id="escalated-resume-adds-the-advice"),
        pytest.param("escalated-resume",
                     {"scenario": "contract_run",
                      "body": "next: `unlit resume <run:2>`\nwhy: `unlit logs <run:2> <uuid:3> --phase explore`"},
                     {"scenario": "contract_run",
                      "body": "next: `unlit run --card <uuid:3> --branch-prefix c1 --base-branch main --verify <command>`"
                      "\nwhy: `unlit logs <run:2> <uuid:3> --phase explore`"},
                     id="escalated-resume-gives-the-comment-the-relaunch"),
        pytest.param("escalated-resume", "(found: <uuid:3>=done); `unlit status <run:2>` shows the run as it stands",
                     "(found: <uuid:3>=done); `unlit status <run:2>` shows the run as it stands",
                     id="escalated-resume-leaves-a-done-run"),
        pytest.param("story-cards-claimed",
                     {"board": STORY_BOARD, "events": [{"claims": ["card:<uuid:1>", "card:<uuid:5>", "branch:m3-integrate"]}]},
                     {"board": STORY_BOARD, "events": [{"claims": [
                         "card:<uuid:1>", "card:<uuid:3>", "card:<uuid:2>", "card:<uuid:5>", "branch:m3-integrate",
                     ]}]},
                     id="story-cards-claimed-adds-every-live-story-to-a-milestone-run-in-census-order"),
        pytest.param("story-cards-claimed",
                     {"board": STORY_BOARD, "control": {"lease": None, "requests": [], "claims": [
                         "branch:m3-integrate", "card:<uuid:1>", "card:<uuid:5>",
                     ]}},
                     {"board": STORY_BOARD, "control": {"lease": None, "requests": [], "claims": [
                         "branch:m3-integrate", "card:<uuid:1>", "card:<uuid:2>", "card:<uuid:3>", "card:<uuid:5>",
                     ]}},
                     id="story-cards-claimed-keeps-a-status-control-block-sorted"),
        pytest.param("story-cards-claimed",
                     {"board": STORY_BOARD, "events": [
                         {"claims": ["card:<uuid:1>", "card:<uuid:2>", "card:<uuid:6>", "branch:m3/task-b"]},
                         {"claims": ["card:<uuid:6>"]},
                     ]},
                     {"board": STORY_BOARD, "events": [
                         {"claims": ["card:<uuid:2>", "card:<uuid:6>", "branch:m3/task-b"]}, {"claims": ["card:<uuid:6>"]},
                     ]},
                     id="story-cards-claimed-drops-the-milestone-from-a-story-run-and-leaves-a-card-run"),
        pytest.param("story-cards-claimed",
                     {"board": {"before": [], "after": STORY_BOARD["before"]},
                      "events": [{"claims": ["card:<uuid:1>", "branch:m3-integrate"]}]},
                     {"board": {"before": [], "after": STORY_BOARD["before"]},
                      "events": [{"claims": ["card:<uuid:1>", "card:<uuid:3>", "card:<uuid:2>", "branch:m3-integrate"]}]},
                     id="story-cards-claimed-reads-a-card-made-after-the-board-was-first-read"),
        pytest.param("story-cards-claimed", {"events": [{"claims": ["card:<uuid:1>"]}]},
                     {"events": [{"claims": ["card:<uuid:1>"]}]},
                     id="story-cards-claimed-leaves-a-value-with-no-board"),
    ],
)
def test_each_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)


def test_each_expectation_names_a_section_of_the_deviations():
    anchors = _anchors(DEVIATIONS.read_text(encoding="utf-8"))

    assert [each.deviation for each in EXPECTATIONS if each.deviation not in anchors] == []


def test_every_schema_description_pair_is_found_in_a_replayed_recording():
    texts = [
        text for name in REPLAYED for text in _strings(as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json")))
    ]

    assert [am_text for am_text, _ in SCHEMA_DESCRIPTIONS if not any(am_text in text for text in texts)] == []


def test_the_replay_map_has_one_row_per_scenario():
    rows = _map_rows()
    anchors = _anchors(DEVIATIONS.read_text(encoding="utf-8"))

    assert [row["scenario"].strip("`") for row in rows] == list(recorder.SCENARIOS)
    assert [row["verdict"] for row in rows if row["verdict"] not in VERDICTS] == []
    assert tuple(row["scenario"].strip("`") for row in rows if row["verdict"] != "left") == REPLAYED
    assert [row["scenario"] for row in rows if row["verdict"] == "left" and not LEFT_NOTE.match(row["note"])] == []
    linked = [found["anchor"] for row in rows if row["verdict"] == "deviation" for found in DEVIATION_LINK.finditer(row["note"])]
    assert linked != [] and [anchor for anchor in linked if anchor not in anchors] == []


def test_the_paused_and_resumed_detached_board_reads_unlits_runs_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        unlit_runs_folder(built),
        SEAMS["detached_board_pause_resume"],
        (UNLIT_RUNS.owner, UNLIT_RUNS.name),
        UNLIT_RUNS.wrap(detached_board_pause_resume.runs_folder),
    ) == (built.data_home / "unlit" / "runs", (UNLIT_RUNS,), (detached_board_pause_resume, "runs_folder"), unlit_runs_folder)


def test_the_paused_and_resumed_detached_board_check_is_given_am_s_names():
    module, attribute = CHECK_SEAMS["detached_board_pause_resume"]

    assert (module, attribute, callable(getattr(module, attribute))) == (
        detached_board_pause_resume, "detached_board_pause_resume_failures", True,
    )


def test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios():
    lines = CI.read_text(encoding="utf-8").split("\n  scenario:\n", 1)[1].splitlines()
    steps = [line for line in lines if line.startswith("      - ")]
    scenarios = steps.index("      - run: uv run pytest tests/scenario -q")

    assert [step for step in steps[:scenarios] if step in BWRAP_STEPS] == list(BWRAP_STEPS)


def test_the_detached_milestone_reads_unlits_run_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        unlit_run_dir(built, "r"),
        SEAMS["detached_milestone"],
        (UNLIT_RUN_DIR.owner, UNLIT_RUN_DIR.name),
        UNLIT_RUN_DIR.wrap(detached_run.run_dir),
    ) == (built.data_home / "unlit" / "runs" / "r", (UNLIT_RUN_DIR,), (detached_run, "run_dir"), unlit_run_dir)


def test_the_detached_milestone_pause_resume_reads_unlits_runs_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        SEAMS["detached_milestone_pause_resume"],
        (UNLIT_PAUSE_RUNS.owner, UNLIT_PAUSE_RUNS.name),
        UNLIT_PAUSE_RUNS.wrap(detached_pause_resume.runs_folder),
        unlit_runs_folder(built),
    ) == (
        (UNLIT_PAUSE_RUNS,), (detached_pause_resume, "runs_folder"), unlit_runs_folder, built.data_home / "unlit" / "runs",
    )


def test_the_detached_milestone_seams_change_only_their_own_modules(monkeypatch):
    kept = (drive.run_dir, detached_pause_resume.run_dir, detached_run.runs_folder)

    _apply_seams("detached_milestone", monkeypatch)
    _apply_seams("detached_milestone_pause_resume", monkeypatch)

    assert (detached_run.run_dir, detached_pause_resume.runs_folder) == (unlit_run_dir, unlit_runs_folder)
    assert (drive.run_dir, detached_pause_resume.run_dir, detached_run.runs_folder) == kept


def test_each_check_seam_names_a_check_of_its_scenario():
    assert set(CHECK_SEAMS) == {
        "one_card_run",
        "detached_board_pause_resume",
        "story_detached_pause_resume",
        "detached_milestone_pause_resume",
        "live_pause_resume",
        "live_reset_relaunch",
    }
    assert [name for name in CHECK_SEAMS if name not in REPLAYED and name not in CHECKED_ONLY] == []
    assert [name for name, (module, attribute) in CHECK_SEAMS.items() if getattr(module, attribute) is not recorder.CHECKS[name]] == []


def test_the_busy_store_scenario_locks_unlits_store(tmp_path, monkeypatch):
    built = build_replay_sandbox(tmp_path)

    _apply_seams("store_busy_exit_3", monkeypatch)

    assert (
        SEAMS["store_busy_exit_3"],
        (UNLIT_STORE_NAME.owner, UNLIT_STORE_NAME.name),
        UNLIT_STORE_NAME in SEAMS["contract_status"],
        store_contention.store_path(built).resolve(),
    ) == (
        (UNLIT_STORE_NAME,), (store_contention, "STORE_NAME"), True, (built.data_home / "unlit" / "runs.db").resolve(),
    )


def test_the_contract_run_seam_expects_the_card_shape_refusal_for_its_dry_run_alone(monkeypatch):
    kept = {label: expect for label, expect in contract_run.RUN_EXPECTS.items() if label != CARD_SHAPE_LABEL}

    _apply_seams("contract_run", monkeypatch)

    assert (
        contract_run.RUN_EXPECTS[CARD_SHAPE_LABEL],
        {label: expect for label, expect in contract_run.RUN_EXPECTS.items() if label != CARD_SHAPE_LABEL},
        CARD_SHAPE_LABEL in contract_run.RUN_CREATED,
    ) == (CARD_SHAPE_REFUSED, kept, True)
