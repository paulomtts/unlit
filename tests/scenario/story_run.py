"""The `story_*` scenario family: `am run --story` refused, walked story by story, and detached, paused and resumed.

Re-expresses `tests/e2e/test_story_run.py` of the pinned `am`, on its board: one milestone and three stories, A (a1
then a2), B blocked by A (b1), C blocked by B (c1). Every step waits for the one before it, by an exit, a file the
stand-in writes or a status read, never by sleeping, so no case depends on an order between processes.
"""

import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Pin,
    RecordingError,
    answered_ok,
    board_changes,
    board_state,
    data_of,
    fake_log,
    git_changes,
    git_state,
    ok_data,
    printed,
    refused_as,
    run_am,
    run_dir,
    run_section,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import HOLD_DIR_ENV, HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.sandbox import Sandbox, add_card

PREFIX = "m3"
"""The branch prefix every story run is given."""

INTEGRATION_BRANCH = "m3-integrate"
"""The branch an integrating run would make for `PREFIX`; a story run never makes it."""

REPORT_NAME = "report.json"
"""The file a detached run writes its final envelope to, in its run folder."""

TITLES = {
    "milestone": "Milestone 3: run a milestone under a fake claude",
    "A": "Story A: the first level",
    "B": "Story B: blocked by story A",
    "C": "Story C: blocked by story B",
    "a1": "a1: first subtask of story A",
    "a2": "a2: second subtask of story A",
    "b1": "b1: only subtask of story B",
    "c1": "c1: only subtask of story C",
}
"""The board's cards by name, with the titles of `am`'s own milestone board."""

B_TITLE_PIECE = "blocked by story A"
"""A piece of story B's title that names no other story, to select B by title."""

NEVER_IN_A_STORY_RUN = ("integrated", "escalated")
"""Keys a story run that ends done or parked never answers with."""

PARKED_NEVER = ("escalated", "failed_phase", "integrated", "done")
"""Keys a paused run's report never holds."""


@dataclass(frozen=True)
class StoryCase:
    """One case: its scenario name, what it runs, and what the runs must leave behind."""

    name: str
    runs: str
    leaves: str
    scenario: Callable[[Sandbox, Pin], dict]
    check: Callable[[dict], list[str]]


def build_board(sandbox: Sandbox) -> dict[str, str]:
    """Add the milestone board to the sandbox and return its cards' ids by name."""
    cards = {"milestone": add_card(sandbox, TITLES["milestone"])}
    cards["A"] = add_card(sandbox, TITLES["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, TITLES["B"], parent=cards["milestone"], blocked_by=[cards["A"]])
    cards["C"] = add_card(sandbox, TITLES["C"], parent=cards["milestone"], blocked_by=[cards["B"]])
    cards["a1"] = add_card(sandbox, TITLES["a1"], parent=cards["A"])
    cards["a2"] = add_card(sandbox, TITLES["a2"], parent=cards["A"], blocked_by=[cards["a1"]])
    cards["b1"] = add_card(sandbox, TITLES["b1"], parent=cards["B"])
    cards["c1"] = add_card(sandbox, TITLES["c1"], parent=cards["C"])
    return cards


def _story_run(sandbox: Sandbox, pin: Pin, story: str, *options: str, switches: dict | None = None) -> dict:
    return run_am(
        sandbox, pin, "run", "--story", story, "--repo-dir", str(sandbox.root), "--base-branch", "main",
        "--branch-prefix", PREFIX, "--verify", VERIFY, *options, switches=switches,
    )


def _short(card: str) -> str:
    """A card id's short form as it appears in a branch name: its first 8 hex, or `<uuid8:N>` for a masked `<uuid:N>`."""
    if card.startswith("<uuid:"):
        return card.replace("<uuid:", "<uuid8:")
    return card.replace("-", "")[:8]


def branch_of(branches: dict, card: str) -> str | None:
    """The branch in `branches` made for `card`, whose name ends with the card's short id; None when there is none."""
    return next((name for name in branches if name.endswith(f"-{_short(card)}")), None)


def _statuses(board: list[dict], cards: dict[str, str]) -> dict[str, str | None]:
    by_id = {card["id"]: card["status"] for card in board}
    return {name: by_id.get(card) for name, card in cards.items() if name != "milestone"}


def _launch_counts(launches: list[dict]) -> Counter:
    return Counter((Path(entry["result_path"]).parents[1].name, entry["phase"]) for entry in launches)


def _each_phase_once(cards: list[str]) -> Counter:
    return Counter((card, phase) for card in cards for phase in AGENT_PHASES)


def _done_story(entry: dict, completed: set[str], where: str) -> list[str]:
    data = data_of(entry)
    failures = []
    if not answered_ok(entry) or data.get("done") is not True:
        failures.append(f"{where}: {printed(entry)}, expected exit 0 with data.done true")
    if set(data.get("completed") or []) != completed:
        failures.append(f"{where}: data.completed is {data.get('completed')}, expected {sorted(completed)}")
    present = [key for key in NEVER_IN_A_STORY_RUN if key in data]
    if present:
        failures.append(f"{where}: data holds {present}, expected neither")
    return failures


def _absent_branches(branches: dict, value: dict, names: list[str]) -> list[str]:
    cards = value["cards"]
    found = [name for name in names if branch_of(branches, cards[name]) is not None]
    if INTEGRATION_BRANCH in branches:
        found.append(INTEGRATION_BRANCH)
    return [f"git: branches of {found} exist, expected none"] if found else []


def _main_unmoved(value: dict) -> list[str]:
    moved = value["git"]["changes"]["moved"]
    return [f"git: main moved {moved['main']}, expected it unchanged"] if "main" in moved else []


def _board_is(statuses: dict, expected: dict, where: str) -> list[str]:
    got = {name: statuses.get(name) for name in expected}
    return [] if got == expected else [f"{where}: statuses {got}, expected {expected}"]


AFTER_A = {"A": "done", "a1": "done", "a2": "done", "B": "todo", "b1": "todo", "C": "blocked", "c1": "blocked"}
"""The board once story A alone is done."""

AFTER_B = {**AFTER_A, "B": "done", "b1": "done", "C": "todo", "c1": "todo"}
"""The board once stories A and B are done."""


def _listing_rows(value: dict) -> list[dict]:
    return data_of(value["listing"]).get("runs") or []


def story_blocked_refused_failures(value: dict) -> list[str]:
    """Every check of `story_blocked_refused` the recording fails; empty when it passed."""
    failures = []
    entry, cards = value["commands"][0], value["cards"]
    if not refused_as(entry, "StoryBlockedError"):
        failures.append(f"run: {printed(entry)}, expected exit 3 refused with StoryBlockedError")
    message = ((entry["envelope"] or {}).get("error") or {}).get("message", "")
    if cards["A"] not in message or cards["B"] not in message:
        failures.append(f"run: the refusal {message!r} does not name stories A and B")
    if value["runs"] != [] or _listing_rows(value) != []:
        failures.append(f"runs: {len(value['runs'])} recorded and {len(_listing_rows(value))} listed, expected none")
    if value["observed"]["runs_dir"] != []:
        failures.append(f"observed.runs_dir is {value['observed']['runs_dir']}, expected []")
    branches, changes = list(value["git"]["after"]["branches"]), value["git"]["changes"]
    if branches != ["main"] or changes != {"created": [], "deleted": [], "moved": {}}:
        failures.append(f"git: branches {branches} and changes {changes}, expected main alone and unmoved")
    if value["board"]["changes"] != []:
        failures.append(f"board: {value['board']['changes']} changed, expected nothing")
    return failures


def story_two_in_sequence_failures(value: dict) -> list[str]:
    """Every check of `story_two_in_sequence` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second = value["commands"]
    failures = _done_story(first, {cards["a1"], cards["a2"]}, "story A") + _done_story(second, {cards["b1"]}, "story B")
    between, after = value["observed"]["between"], value["git"]["after"]
    a1, a2, b1 = (branch_of(after["branches"], cards[name]) for name in ("a1", "a2", "b1"))
    if None in (a1, a2, b1):
        failures.append(f"git: branches of a1, a2, b1 are {[a1, a2, b1]}, expected all three")
    else:
        if a1 not in after["contains"][a2]:
            failures.append(f"git: {a2} does not contain {a1}")
        if a2 not in after["contains"][b1]:
            failures.append(f"git: {b1} is not rooted on {a2}")
        if any(between["branches"].get(name) != after["branches"][name] for name in (a1, a2)):
            failures.append("git: story B's run moved story A's branches")
    failures += _absent_branches(after["branches"], value, ["c1"]) + _main_unmoved(value)
    failures += _board_is(between["statuses"], AFTER_A, "board after story A")
    failures += _board_is(_statuses(value["board"]["after"], cards), AFTER_B, "board after story B")
    runs = {row["id"]: row for row in _listing_rows(value)}
    expected = {data_of(first).get("run_id"): cards["A"], data_of(second).get("run_id"): cards["B"]}
    if set(runs) != set(expected):
        failures.append(f"listing: runs {sorted(runs)}, expected {sorted(expected)}")
    for run_id, story in expected.items():
        row = runs.get(run_id, {})
        shown = (row.get("story_id"), row.get("milestone_id"), row.get("status"), row.get("lease"))
        if shown != (story, cards["milestone"], "done", None):
            failures.append(f"listing: run {run_id} shows {shown}, expected its story, the milestone, done and no lease")
    launched = [_launch_counts(launches) for launches in value["observed"]["launches"]]
    if launched != [_each_phase_once([cards["a1"], cards["a2"]]), _each_phase_once([cards["b1"]])]:
        failures.append(f"launches: {[sorted(counts.items()) for counts in launched]}, expected every agent phase once per own subtask")
    return failures


def story_detached_pause_resume_failures(value: dict) -> list[str]:
    """Every check of `story_detached_pause_resume` the recording fails; empty when it passed."""
    cards = value["cards"]
    detach, held_listing, held_status, pause, handled, parked_listing, stopped, resume = value["commands"]
    failures = []
    data = data_of(detach)
    if not answered_ok(detach) or set(data) != {"run_id", "pid", "log", "detached"} or data.get("detached") is not True:
        failures.append(f"detach: {printed(detach)}, expected run_id, pid, log and detached true")
    run_id = data.get("run_id")
    rows = data_of(held_listing).get("runs") or []
    lease = (rows[0].get("lease") or {}) if len(rows) == 1 else {}
    if len(rows) != 1 or (rows[0]["id"], rows[0]["story_id"], rows[0]["milestone_id"]) != (run_id, cards["A"], cards["milestone"]):
        failures.append(f"held listing: {rows}, expected one row of the run, story A, the milestone")
    if lease.get("pid") != data.get("pid") or lease.get("live") is not True:
        failures.append(f"held listing: lease {lease}, expected live and held by the detached pid")
    run = data_of(held_status).get("run") or {}
    if (run.get("status"), run.get("story_id")) != ("started", cards["A"]):
        failures.append(f"held status: run {run.get('status')!r} of {run.get('story_id')!r}, expected started of story A")
    if data_of(pause).get("effective") != "pause":
        failures.append(f"pause: {printed(pause)}, expected effective pause")
    requests = (data_of(handled).get("control") or {}).get("requests") or []
    if [request.get("command") for request in requests] != ["pause"] or requests[0].get("handled_at") is None:
        failures.append(f"handled status: requests {requests}, expected one handled pause")
    if any(row.get("lease") is not None for row in data_of(parked_listing).get("runs") or []):
        failures.append("parked listing: the run still holds a lease")
    report = value["observed"]["report"]
    parked = report.get("data") or {}
    if report.get("ok") is not True or parked.get("paused") is not True or parked.get("run_id") != run_id:
        failures.append(f"report: {report}, expected ok, paused, the run id")
    if parked.get("resume") != f"am resume {run_id}" or any(key in parked for key in PARKED_NEVER):
        failures.append(f"report: {parked}, expected resume 'am resume {run_id}' and none of {PARKED_NEVER}")
    if (data_of(stopped).get("run") or {}).get("status") != "stopped":
        failures.append(f"stopped status: {printed(stopped)}, expected the run stopped")
    done = data_of(resume)
    failures += _done_story(resume, set(done.get("completed") or []), "resume")
    if done.get("resumed") is not True or done.get("run_id") != run_id:
        failures.append(f"resume: {printed(resume)}, expected resumed true and the same run id")
    completed = set(done.get("completed") or [])
    if not {cards["a1"], cards["a2"]} <= completed or completed & {cards["b1"], cards["c1"]}:
        failures.append(f"resume: completed {sorted(completed)}, expected a1 and a2 and neither b1 nor c1")
    final = ok_data(value["runs"][0]["reads"]["status"])["run"] if value["runs"] else {}
    if (final.get("status"), final.get("story_id")) != ("done", cards["A"]):
        failures.append(f"final status: run {final.get('status')!r} of {final.get('story_id')!r}, expected done of story A")
    rows = _listing_rows(value)
    if [(row["id"], row["lease"]) for row in rows] != [(run_id, None)]:
        failures.append(f"listing: {[(row['id'], row['lease']) for row in rows]}, expected the one run with no lease")
    failures += _absent_branches(value["git"]["after"]["branches"], value, ["b1", "c1"]) + _main_unmoved(value)
    failures += _board_is(_statuses(value["board"]["after"], cards), AFTER_A, "board")
    launched = {card for card, _phase in _launch_counts(value["observed"]["launches"])}
    if launched != {cards["a1"], cards["a2"]}:
        failures.append(f"launches: cards {sorted(launched)}, expected a1 and a2")
    return failures


def _sides(before: tuple[list, dict], sandbox: Sandbox) -> tuple[dict, dict]:
    board_before, git_before = before
    board_after, git_after = board_state(sandbox), git_state(sandbox)
    board = {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)}
    return board, {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)}


def _run_id(entry: dict) -> str:
    run_id = data_of(entry).get("run_id")
    if not isinstance(run_id, str):
        raise RecordingError(f"am {' '.join(entry['argv'])} printed no data.run_id: {printed(entry)}")
    return run_id


def _checked(body: dict, check: Callable[[dict], list[str]]) -> dict:
    failures = check(body)
    if failures:
        raise RecordingError(failures[0])
    return body


def story_blocked_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story B while A is open; return the recording body of the refusal."""
    cards = build_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    refused = _story_run(sandbox, pin, cards["B"])
    board, git_section = _sides(before, sandbox)
    listing = run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))
    runs_folder = sandbox.data_home / "agent-manager" / "runs"
    runs_dir = sorted(path.name for path in runs_folder.iterdir()) if runs_folder.is_dir() else []
    body = {
        "cards": cards,
        "commands": [refused],
        "streams": [],
        "runs": [],
        "listing": listing,
        "board": board,
        "git": git_section,
        "observed": {"runs_dir": runs_dir},
    }
    return _checked(body, story_blocked_refused_failures)


def story_two_in_sequence(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story A by id, then story B by a piece of its title; return the recording body of both runs."""
    cards = build_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    first = _story_run(sandbox, pin, cards["A"])
    first_id = _run_id(first)
    between = {"statuses": _statuses(board_state(sandbox), cards), "branches": git_state(sandbox)["branches"]}
    second = _story_run(sandbox, pin, B_TITLE_PIECE)
    second_id = _run_id(second)
    board, git_section = _sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, second],
        "streams": [],
        "runs": [run_section(sandbox, pin, first_id, logs=False), run_section(sandbox, pin, second_id, logs=False)],
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"between": between, "launches": [fake_log(sandbox, first_id), fake_log(sandbox, second_id)]},
    }
    return _checked(body, story_two_in_sequence_failures)


def _handled_pause(sandbox: Sandbox, pin: Pin, run_id: str) -> bool | None:
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))
    requests = (data_of(status).get("control") or {}).get("requests") or []
    commands = [request.get("command") for request in requests]
    return True if commands == ["pause"] and requests[0].get("handled_at") is not None else None


def _lease_released(sandbox: Sandbox, pin: Pin, run_id: str) -> bool | None:
    listing = run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))
    rows = [row for row in data_of(listing).get("runs") or [] if row.get("id") == run_id]
    return True if rows and rows[0].get("lease") is None else None


def story_detached_pause_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story A detached with a1's implement held, pause it, let it park, and resume it in the foreground; return
    the recording body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    hold = sandbox.base / "hold"
    hold.mkdir()
    for name in ("a2", "b1", "c1"):
        (hold / f"{short_id(cards[name])}{RELEASE_SUFFIX}").write_text("", encoding="utf-8")
    switches = {HOLD_DIR_ENV: str(hold)}
    before = board_state(sandbox), git_state(sandbox)
    detach = _story_run(sandbox, pin, cards["A"], "--detach", switches=switches)
    run_id, pid = _run_id(detach), data_of(detach).get("pid")
    try:
        wait_until(lambda: True if (hold / f"{short_id(cards['a1'])}{HOLD_SUFFIX}").exists() else None, "a1's implement to be held")
        held_listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
        held_status = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        pause = run_am(sandbox, pin, "pause", run_id, "--repo-dir", root)
        wait_until(lambda: _handled_pause(sandbox, pin, run_id), "the detached run to apply the pause")
        handled = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        (hold / f"{short_id(cards['a1'])}{RELEASE_SUFFIX}").write_text("", encoding="utf-8")
        report_path = run_dir(sandbox, run_id) / REPORT_NAME
        wait_until(lambda: True if report_path.exists() else None, "the paused run's report.json")
        wait_until(lambda: _lease_released(sandbox, pin, run_id), "the detached run to release its lease")
    except BaseException:
        if isinstance(pid, int):
            stop_group(pid)
        raise
    parked_listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
    stopped = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY, switches=switches)
    board, git_section = _sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [detach, held_listing, held_status, pause, handled, parked_listing, stopped, resume],
        "streams": [],
        "runs": [run_section(sandbox, pin, run_id, logs=False)],
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": fake_log(sandbox, run_id), "report": json.loads(report_path.read_text(encoding="utf-8"))},
    }
    return _checked(body, story_detached_pause_resume_failures)


CASES = (
    StoryCase(
        "story_blocked_refused",
        runs="am run --story B while A is open",
        leaves="exit 3, StoryBlockedError naming A and B; no run, no run folder, no branch, no card moved",
        scenario=story_blocked_refused,
        check=story_blocked_refused_failures,
    ),
    StoryCase(
        "story_two_in_sequence",
        runs="am run --story A by id, then am run --story by a piece of B's title",
        leaves="each done with its own subtasks only; B rooted on A's tip; A unmoved; no integration; listed per story",
        scenario=story_two_in_sequence,
        check=story_two_in_sequence_failures,
    ),
    StoryCase(
        "story_detached_pause_resume",
        runs="am run --story A --detach with a1's implement held; pause; release; resume",
        leaves="listed and held by the detached pid; parked with report.json; resumed to done with a1 and a2 only",
        scenario=story_detached_pause_resume,
        check=story_detached_pause_resume_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
