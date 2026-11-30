"""The `board_*` scenario family: `am run --board` over boards of one-story milestones: two at once, one at a time, in a
chain, one escalated, refused up front, and stacked on a blocker's integrate branch.

Re-expresses `tests/e2e/test_run_board.py` of the pinned `am`. Each milestone holds one story holding one subtask, so a
milestone's run holds one slot at a time. A board's runs share one store: the cases that dispatch two milestones in one
level are recorded in the board form (`lanes.board_form`), the others plainly. `am` gives each milestone its default
prefix, the stem of its card, since no command chooses one per milestone as `am`'s test does.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    launches_by_card,
    ok_data,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import LANE_PROPERTIES, board_form, phases_meet, spans_disjoint, story_before
from tests.scenario.milestone_run import (
    MilestoneCase,
    board_statuses,
    checked,
    contained,
    lane_order_failures,
    listed_run,
    main_unmoved,
    mark_review_fail,
    recorded_runs,
    run_properties,
    short_of,
    sides,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.parallel_milestone import arrived, rendezvous_switches
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import branch_of

LABELS = ("A", "B", "C", "X", "Y")
"""The milestone labels the family's boards use."""

MILESTONE_SLUGS = {
    "A": "milestone-a-a-board-run",
    "B": "milestone-b-a-board-run",
    "C": "milestone-c-a-board-run",
    "X": "milestone-x-a-board-run",
    "Y": "milestone-y-a-board-run",
}
"""The slug of each milestone's title, by label, by `am`'s rule (pin `dag.py` l. 58-87): the title lower-cased, every run
of other characters as `-`, cut to 24 characters at a dash. With the milestone's short id it is the prefix `am run
--board` gives the milestone when no `--branch-prefix` is given (`dag.task_stem`, pin `cli.py` l. 1483-1498)."""

SUBTASK_SLUGS = {
    "A": "a1-the-only-subtask-of",
    "B": "b1-the-only-subtask-of",
    "C": "c1-the-only-subtask-of",
    "X": "x1-the-only-subtask-of",
    "Y": "y1-the-only-subtask-of",
}
"""The slug of each milestone's subtask's title, by the milestone's label, by the rule `MILESTONE_SLUGS` cites."""

HOLD_PREFIX = "hold"
"""The branch prefix of the card run whose live claim on b1 refuses the board in `board_claim_refused`."""

JOURNAL_SKIPPED = frozenset({"lease_acquired", "lease_released"})
"""The kinds `am events` holds and `am`'s journal lines (`eventlines.run_lines`) do not, with every `control_*` kind."""

CONTROL_PREFIX = "control_"
"""The start of every control kind of `am events`."""

SYNTHETIC_STORIES = frozenset({"integrate", "bases"})
"""The fixed story ids any milestone's journal may record (pin `integration.py` l. 41, `bases.py` l. 46)."""

CLAIM_HOLDER_FORM = re.compile(r"\(pid (?:\d+|<pid>) on [^,()\s]+, heartbeat (?:\d+(?:\.\d+)?|<age>)s ago\)")
"""The holder a `ClaimedError` message names, raw or masked by `claim-holder`."""

CLAIM_PID = re.compile(r"\(pid (\d+) on [^,()\s]+, heartbeat ")
"""The raw pid a `ClaimedError` message names."""


def milestone_title(label: str) -> str:
    """Milestone `label`'s title, as `am`'s `_milestone` writes it (board l. 101-116)."""
    return f"Milestone {label}: a board run under a fake claude"


def story_title(label: str) -> str:
    """The title of milestone `label`'s only story."""
    return f"Story {label}: the only story of milestone {label}"


def subtask_title(label: str) -> str:
    """The title of milestone `label`'s only subtask."""
    return f"{label.lower()}1: the only subtask of story {label}"


def story_name(label: str) -> str:
    """The name `cards` gives milestone `label`'s story."""
    return f"{label}.story"


def subtask_name(label: str) -> str:
    """The name `cards` gives milestone `label`'s subtask."""
    return f"{label.lower()}1"


def prefix_of(cards: Mapping[str, str], label: str) -> str:
    """The branch prefix `am` gives milestone `label`: its title's slug and its short id, raw or masked."""
    return f"{MILESTONE_SLUGS[label]}-{short_of(cards[label])}"


def integrate_of(cards: Mapping[str, str], label: str) -> str:
    """Milestone `label`'s integrate branch, `<prefix>-integrate`."""
    return f"{prefix_of(cards, label)}-integrate"


def task_branch_of(cards: Mapping[str, str], label: str) -> str:
    """The branch of milestone `label`'s subtask, `<prefix>/task-<subtask slug>-<subtask short id>`."""
    return f"{prefix_of(cards, label)}/task-{SUBTASK_SLUGS[label]}-{short_of(cards[subtask_name(label)])}"


def add_milestone(sandbox: Sandbox, cards: dict[str, str], label: str, blocked_by: Sequence[str] = ()) -> None:
    """Add milestone `label`, blocked by the milestones `blocked_by` names, then its story, then its subtask, to the
    board and to `cards`."""
    cards[label] = add_card(sandbox, milestone_title(label), blocked_by=[cards[name] for name in blocked_by])
    cards[story_name(label)] = add_card(sandbox, story_title(label), parent=cards[label])
    cards[subtask_name(label)] = add_card(sandbox, subtask_title(label), parent=cards[story_name(label)])


def build_milestones(sandbox: Sandbox, plan: Sequence[tuple[str, Sequence[str]]]) -> dict[str, str]:
    """Write the union attribute, add each `(label, blocked_by)` of `plan` in order, and return the cards' ids by name.

    `brd` answers cards in creation order and `am` keeps it, so `plan`'s order is the order of the board's levels and
    of the payload's `milestones`."""
    write_union_attribute(sandbox)
    cards: dict[str, str] = {}
    for label, blocked_by in plan:
        add_milestone(sandbox, cards, label, blocked_by)
    return cards


def build_two_blocker_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute and add A, B, then C blocked by both; return the cards' ids by name.

    `brd` reports `blocked_by` sorted by card id, and ids are random; `am` names C's blockers in that order. So B is
    deleted and added again, before its story, its subtask and C exist, until A's id sorts before B's. The redraws have
    no bound, as in `milestone_resume.build_merged_base_board`: a bound would fail the board whenever A's id sorts near
    the top."""
    write_union_attribute(sandbox)
    cards: dict[str, str] = {}
    add_milestone(sandbox, cards, "A")
    cards["B"] = add_card(sandbox, milestone_title("B"))
    while cards["B"] < cards["A"]:
        brd(sandbox, "delete", cards["B"])
        cards["B"] = add_card(sandbox, milestone_title("B"))
    cards[story_name("B")] = add_card(sandbox, story_title("B"), parent=cards["B"])
    cards[subtask_name("B")] = add_card(sandbox, subtask_title("B"), parent=cards[story_name("B")])
    add_milestone(sandbox, cards, "C", ("A", "B"))
    return cards


def board_args(sandbox: Sandbox, concurrency: int) -> tuple[str, ...]:
    """`am run --board` over the sandbox's board, with `--max-concurrent` always given and no `--branch-prefix`."""
    return (
        "run", "--board", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--verify", VERIFY,
        "--max-concurrent", str(concurrency),
    )


def entries_of(entry: dict) -> dict[str, dict]:
    """Each entry of a board command's `data.milestones`, by its `milestone_id`."""
    return {item.get("milestone_id"): item for item in data_of(entry).get("milestones") or [] if isinstance(item, dict)}


def payload_run_ids(entry: dict) -> list[str]:
    """The `run_id` of each dispatched entry of a board command's `data.milestones`, in payload order."""
    return [
        item["run_id"]
        for item in data_of(entry).get("milestones") or []
        if isinstance(item, dict) and isinstance(item.get("run_id"), str)
    ]


def runs_by_label(entry: dict, cards: Mapping[str, str], labels: Sequence[str]) -> dict[str, str | None]:
    """The `run_id` the board payload gives each milestone of `labels`, by label; None for one it dispatched no run for."""
    entries = entries_of(entry)
    return {label: (entries.get(cards[label]) or {}).get("run_id") for label in labels}


def board_run_order(entries: Sequence[dict], run_ids: Sequence[str] = ()) -> list[str]:
    """The run ids of each board command of `entries` in payload order, then each of `run_ids` not among them; each once."""
    return list(dict.fromkeys([*(run_id for entry in entries for run_id in payload_run_ids(entry)), *run_ids]))


def run_dir_names(sandbox: Sandbox, run_order: Sequence[str] = ()) -> list[str]:
    """The names of the run folders under the sandbox's data folder: those of `run_order` in that order, then the
    others by name."""
    folder = sandbox.data_home / "agent-manager" / "runs"
    names = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    positions = {run_id: index for index, run_id in enumerate(run_order)}
    return sorted(names, key=lambda name: positions.get(name, len(positions)))


def error_message(entry: dict) -> str:
    """The `error.message` of a command entry's envelope; `""` when it has none."""
    return str((((entry["envelope"] or {}).get("error")) or {}).get("message") or "")


def listing_rows(value: dict) -> list[dict]:
    """The rows of the body's final `am runs`."""
    return data_of(value["listing"]).get("runs") or []


def status_of(value: dict, run_id: str | None) -> dict:
    """The `data` of the recorded `am status` of run `run_id`; `{}` when the body holds no such run."""
    return next((data_of(run["reads"]["status"]) for run in value["runs"] if run["run"] == run_id), {})


def run_base(value: dict, run_id: str | None) -> str | None:
    """Run `run_id`'s `base_branch`, from its recorded `am status` (in place of `am`'s private `_load_run`)."""
    return (status_of(value, run_id).get("run") or {}).get("base_branch")


def story_bases(value: dict, run_id: str | None, story: str) -> list:
    """The `base_branch` of each subtask of `story` in run `run_id`'s recorded `am status`, in order."""
    stories = status_of(value, run_id).get("stories") or []
    return [node.get("base_branch") for found in stories if found.get("card_id") == story for node in found.get("subtasks") or []]


def story_before_runs(
    statuses: Mapping[str, dict], cards: Mapping[str, str], runs: Mapping[str, str | None], earlier: str, later: str
) -> bool:
    """`lanes.story_before` of milestone `earlier`'s story in its run against milestone `later`'s in its own, from each
    run's raw `am status` data in `statuses` (by run id); false when either run is missing."""
    return story_before(
        statuses.get(runs[earlier], {}), cards[story_name(earlier)], statuses.get(runs[later], {}), cards[story_name(later)]
    )


def journal_lines(value: dict, run_id: str | None) -> list[dict]:
    """Run `run_id`'s recorded `am events` lines without the lease and control kinds: `am`'s journal lines."""
    run = next((found for found in value["runs"] if found["run"] == run_id), None)
    events = [] if run is None else data_of(run["reads"]["events"]).get("events") or []
    return [
        line
        for line in events
        if line.get("event") not in JOURNAL_SKIPPED and not str(line.get("event")).startswith(CONTROL_PREFIX)
    ]


def real_stories(lines: list[dict]) -> set[str]:
    """The stories journal `lines` name, without the synthetic `integrate` and `bases`."""
    return {line["story"] for line in lines if line.get("story") is not None} - SYNTHETIC_STORIES


def journal_problem(lines: list[dict], run_id: str, milestone: str, story: str) -> str | None:
    """What is wrong with one milestone run's journal `lines` (board l. 241-260), or None: none at all, a first line
    that is not a `run_upsert` naming `milestone`, a line of another run, a `run_upsert` naming another milestone, a
    `story_upsert` naming a milestone, or no line of its own `story`."""
    if not lines:
        return "no lines"
    head = lines[0]
    if head.get("event") != "run_upsert" or (head.get("payload") or {}).get("milestone_id") != milestone:
        return f"first line {head.get('event')} {head.get('payload')}, expected a run_upsert naming its milestone"
    if {line.get("run_id") for line in lines} != {run_id}:
        return f"lines of runs {sorted(map(str, {line.get('run_id') for line in lines}))}, expected only {run_id}"
    if any(line.get("event") == "run_upsert" and (line.get("payload") or {}).get("milestone_id") != milestone for line in lines):
        return "a run_upsert naming another milestone"
    if any(line.get("event") == "story_upsert" and "milestone_id" in (line.get("payload") or {}) for line in lines):
        return "a story_upsert naming a milestone"
    if story not in real_stories(lines):
        return f"stories {sorted(real_stories(lines))}, expected its own story among them"
    return None


def holder_is_the_lease(refused: dict, rows: list[dict], run_id: str) -> bool:
    """Whether the raw pid a `ClaimedError` message names is the `pid` of run `run_id`'s lease in the raw `am runs`
    `rows`; false when the message names no holder or the run has no lease."""
    found = CLAIM_PID.search(error_message(refused))
    lease = next((row.get("lease") for row in rows if row.get("id") == run_id), None)
    return found is not None and isinstance(lease, dict) and lease.get("pid") == int(found.group(1))


def claim_view(sandbox: Sandbox, pin: Pin, cards: Mapping[str, str]) -> tuple[dict, list[dict]]:
    """What a refused board must leave as it found it: the run ids `am runs` lists, the run folders, the sorted branch
    names and each card's board status; and the raw `am runs` rows. A probe: the rows are never recorded, since the
    live holder's heartbeat moves between two reads."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    view = {
        "runs": [row.get("id") for row in rows],
        "run_dirs": run_dir_names(sandbox),
        "branches": sorted(git_state(sandbox)["branches"]),
        "board": board_statuses(board_state(sandbox), cards),
    }
    return view, rows


def board_ok_failures(entry: dict, where: str = "run") -> list[str]:
    """A failure, named `where`, when a board command did not exit 0 with an ok envelope, `data.ok` and `data.board`."""
    data = data_of(entry)
    if answered_ok(entry) and data.get("ok") is True and data.get("board") is True:
        return []
    return [f"{where}: {printed(entry)}, expected exit 0, data.ok and data.board"]


def levels_failures(entry: dict, cards: Mapping[str, str], levels: Sequence[Sequence[str]]) -> list[str]:
    """A failure when a board command's `data.levels` is not `levels`, each a list of milestone labels, level 0 first."""
    expected = [{"level": index, "milestones": [cards[label] for label in labels]} for index, labels in enumerate(levels)]
    found = data_of(entry).get("levels")
    return [] if found == expected else [f"levels: {found}, expected {expected}"]


def done_failures(entry: dict, cards: Mapping[str, str], labels: Sequence[str]) -> list[str]:
    """One failure per milestone of `labels` whose entry in a board command's payload is not `done`."""
    entries = entries_of(entry)
    return [
        f"{label}: entry {entries.get(cards[label])}, expected done"
        for label in labels
        if (entries.get(cards[label]) or {}).get("status") != "done"
    ]


def branch_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """One failure per milestone of `labels` whose subtask's branch in `git.after` is not the planned one."""
    branches = value["git"]["after"]["branches"]
    failures = []
    for label in labels:
        planned, found = task_branch_of(value["cards"], label), branch_of(branches, value["cards"][subtask_name(label)])
        if found != planned:
            failures.append(f"branch: {subtask_name(label)}'s branch is {found!r}, planned {planned!r}")
    return failures


def board_properties_failures(value: dict, extra: Sequence[str] = ()) -> list[str]:
    """One failure per run whose `observed.properties` set lacks one of `LANE_PROPERTIES` (and, for the last run, one
    of `extra`), or holds one not true."""
    held = value["observed"].get("properties")
    if not isinstance(held, list) or not held or len(held) != len(value["runs"]):
        return [f"properties: {held!r}, expected one set per run"]
    failures = []
    for index, properties in enumerate(held):
        wanted = (*LANE_PROPERTIES, *(extra if index == len(held) - 1 else ()))
        missing = [name for name in wanted if name not in properties]
        false = [name for name, holds in properties.items() if holds is not True]
        if missing or false:
            failures.append(f"properties[{index}]: missing {missing}, not true {false}")
    return failures


def board_body(
    sandbox: Sandbox,
    pin: Pin,
    cards: dict[str, str],
    commands: list[dict],
    before: tuple[list, dict],
    run_order: Sequence[str],
    cross: Callable[[Mapping[str, dict]], dict[str, bool]] | None = None,
    observed: Mapping[str, object] | None = None,
) -> dict:
    """A board case's body: `commands`; each run of `run_order` recorded once, in that order; the final `am runs`; the
    board and git before and after; and `observed`: one `launches_by_card` per run, the run folders, one
    `order_properties` set per run with `cross`'s properties (given each run's raw `am status` data by run id) added to
    the last, then `observed`'s own keys."""
    runs = recorded_runs(sandbox, pin, run_order)
    properties = run_properties(runs, {})
    if properties and cross is not None:
        properties[-1].update(cross({run["run"]: ok_data(run["reads"]["status"]) for run in runs}))
    board, git_section = sides(before, sandbox)
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run["run"], cards) for run in runs],
            "run_dirs": run_dir_names(sandbox, run_order),
            "properties": properties,
            **(observed or {}),
        },
    }


def b_worktree_fact(sandbox: Sandbox, cards: Mapping[str, str]) -> dict:
    """Whether b1's worktree is left, and if so whether the last commit touching `IMPLEMENTATION.md` on a1's branch is
    in that worktree's `HEAD` log (board l. 430-434): `{"exists": false}` or `{"exists": true, "holds_a": <bool>}`."""
    state = git_state(sandbox)
    tree = worktree_of(state, branch_of(state["branches"], cards["b1"]))
    if tree is None or not Path(tree).is_dir():
        return {"exists": False}
    a_branch = branch_of(state["branches"], cards["a1"])
    a_commit = "" if a_branch is None else git(sandbox.env, sandbox.root, "log", "-1", "--format=%H", a_branch, "--", "IMPLEMENTATION.md")
    held = git(sandbox.env, Path(tree), "log", "--format=%H", "HEAD").split()
    return {"exists": True, "holds_a": bool(a_commit.strip()) and a_commit.strip() in held}


def board_blocked_pair_failures(value: dict) -> list[str]:
    """Every check of `board_blocked_pair` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"]])
    order = [item.get("milestone_id") for item in data_of(run).get("milestones") or []]
    if order != [cards["A"], cards["B"]]:
        failures.append(f"entries: {order}, expected A then B")
    failures += done_failures(run, cards, ("A", "B"))
    failures += branch_failures(value, ("A", "B"))
    failures += board_properties_failures(value, ("blocker_before_dependent",))
    return failures


def board_two_blockers_refused_failures(value: dict) -> list[str]:
    """Every check of `board_two_blockers_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    message = error_message(run)
    failures = []
    if not refused_as(run, "MilestoneBlockersError"):
        failures.append(f"refusal: {printed(run)}, expected exit 3 and MilestoneBlockersError")
    if cards["C"] not in message or "chain them" not in message:
        failures.append(f"message: {message!r}, expected C's id and 'chain them'")
    if listing_rows(value) != []:
        failures.append(f"listing: {listing_rows(value)}, expected no run")
    if value["observed"].get("run_dirs") != []:
        failures.append(f"run dirs: {value['observed'].get('run_dirs')}, expected none")
    if value["runs"] != []:
        failures.append(f"runs: {len(value['runs'])} recorded, expected none, so no stand-in launched")
    if sorted(value["git"]["after"]["branches"]) != ["main"]:
        failures.append(f"git: branches {sorted(value['git']['after']['branches'])}, expected only main")
    before, after = board_statuses(value["board"]["before"], cards), board_statuses(value["board"]["after"], cards)
    if after != before:
        failures.append(f"board: statuses {after}, expected unchanged from {before}")
    return failures


def board_stacks_on_blocker_failures(value: dict) -> list[str]:
    """Every check of `board_stacks_on_blocker` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    entries, runs = entries_of(run), runs_by_label(run, cards, ("A", "B"))
    a_integrate, b_integrate = integrate_of(cards, "A"), integrate_of(cards, "B")
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"]])
    failures += done_failures(run, cards, ("A", "B"))
    integrated = ((entries.get(cards["B"]) or {}).get("integrated") or {}).get("branch")
    if integrated != b_integrate:
        failures.append(f"integrated: B into {integrated!r}, expected {b_integrate!r}")
    bases = (run_base(value, runs["A"]), run_base(value, runs["B"]))
    subtask_bases = story_bases(value, runs["B"], cards[story_name("B")])
    if bases != ("main", a_integrate) or not subtask_bases or any(base != a_integrate for base in subtask_bases):
        failures.append(f"base: runs on {bases}, B's subtasks on {subtask_bases}, expected main, then A's integrate branch")
    failures += contained(
        value,
        [
            ("a1", "b1", True),
            (a_integrate, "b1", True),
            (a_integrate, b_integrate, True),
            ("b1", a_integrate, False),
            ("main", "b1", True),
            ("a1", "main", False),
            (a_integrate, "main", False),
        ],
    )
    fact = value["observed"].get("b_worktree")
    if fact not in ({"exists": False}, {"exists": True, "holds_a": True}):
        failures.append(f"b worktree: {fact}, expected none, or one whose HEAD holds A's commit")
    failures += branch_failures(value, ("A", "B"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("blocker_before_dependent",))
    return failures


def board_three_chain_failures(value: dict) -> list[str]:
    """Every check of `board_three_chain` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    runs = runs_by_label(run, cards, ("A", "B", "C"))
    integrate = {label: integrate_of(cards, label) for label in ("A", "B", "C")}
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"], ["C"]])
    failures += done_failures(run, cards, ("A", "B", "C"))
    bases = tuple(run_base(value, runs[label]) for label in ("A", "B", "C"))
    if bases != ("main", integrate["A"], integrate["B"]):
        failures.append(f"base: runs on {bases}, expected main, A's integrate branch, B's integrate branch")
    failures += contained(
        value,
        [
            ("a1", "c1", True),
            ("b1", "c1", True),
            (integrate["A"], "c1", True),
            (integrate["B"], "c1", True),
            (integrate["B"], integrate["C"], True),
            (integrate["A"], integrate["B"], True),
            ("main", "c1", True),
            ("c1", "b1", False),
            ("b1", "a1", False),
        ],
    )
    failures += branch_failures(value, ("A", "B", "C"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("a_before_b", "b_before_c"))
    return failures


def board_relaunch_stacks_failures(value: dict) -> list[str]:
    """Every check of `board_relaunch_stacks` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second = value["commands"]
    between = value["observed"]["between"]
    entries = entries_of(second)
    run_b = (entries.get(cards["B"]) or {}).get("run_id")
    a_integrate = integrate_of(cards, "A")
    failures = board_ok_failures(first, "first")
    if a_integrate not in between["branches"] or between["a_status"] == "merged":
        failures.append(f"between: branches {between['branches']}, A {between['a_status']!r}, expected A's integrate branch, A not merged")
    if board_ok_failures(second) or set(entries) != {cards["B"]} or (entries.get(cards["B"]) or {}).get("status") != "done":
        failures.append(f"second: {printed(second)}, expected exit 0, data.ok, B alone and done")
    failures += levels_failures(second, cards, [["B"]])
    if run_base(value, run_b) != a_integrate:
        failures.append(f"base: B's run on {run_base(value, run_b)!r}, expected {a_integrate!r}")
    a_runs = [row.get("id") for row in listing_rows(value) if row.get("milestone_id") == cards["A"]]
    if len(a_runs) != 1:
        failures.append(f"listing: A's runs {a_runs}, expected exactly one")
    failures += contained(value, [("a1", "b1", True), (a_integrate, "b1", True), (a_integrate, integrate_of(cards, "B"), True)])
    branches = value["git"]["after"]["branches"]
    tips = (branches.get(a_integrate), branches.get(task_branch_of(cards, "A")))
    if tips != (between["integrate_tip"], between["a1_tip"]):
        failures.append(f"tips: A's integrate and a1's branch at {tips}, expected {(between['integrate_tip'], between['a1_tip'])}")
    failures += branch_failures(value, ("A", "B"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value)
    return failures


def board_two_independent_failures(value: dict) -> list[str]:
    """Every check of `board_two_independent` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    entries, runs = entries_of(run), runs_by_label(run, cards, ("X", "Y"))
    failures = lane_order_failures(value)
    failures += board_ok_failures(run)
    failures += levels_failures(run, cards, [["X", "Y"]])
    if set(entries) != {cards["X"], cards["Y"]}:
        failures.append(f"entries: {sorted(map(str, entries))}, expected X and Y")
    for label in ("X", "Y"):
        entry = entries.get(cards[label]) or {}
        shown = (entry.get("status"), entry.get("done"), (entry.get("integrated") or {}).get("branch"))
        if shown != ("done", True, integrate_of(cards, label)):
            failures.append(f"{label}: entry {entry}, expected done into {integrate_of(cards, label)!r}")
    if None in runs.values() or runs["X"] == runs["Y"]:
        failures.append(f"run ids: {runs}, expected two different runs")
    else:
        milestones = {row.get("id"): row.get("milestone_id") for row in listing_rows(value)}
        stories = {}
        for label in ("X", "Y"):
            if milestones.get(runs[label]) != cards[label]:
                failures.append(f"listing: run {runs[label]} is of milestone {milestones.get(runs[label])!r}, expected {label}'s")
            lines = journal_lines(value, runs[label])
            problem = journal_problem(lines, runs[label], cards[label], cards[story_name(label)])
            if problem:
                failures.append(f"journal {label}: {problem}")
            stories[label] = real_stories(lines)
        if stories["X"] & stories["Y"]:
            failures.append(f"stories: {sorted(stories['X'] & stories['Y'])} in both runs, expected none")
    statuses = board_statuses(value["board"]["after"], cards)
    if (statuses["x1"], statuses["y1"]) != ("done", "done"):
        failures.append(f"board: x1 {statuses['x1']!r}, y1 {statuses['y1']!r}, expected both done")
    if value["observed"].get("rendezvous") != 2:
        failures.append(f"rendezvous: {value['observed'].get('rendezvous')} markers, expected 2")
    failures += branch_failures(value, ("X", "Y"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("implements_meet",))
    return failures


def board_escalated_blocks_dependent_failures(value: dict) -> list[str]:
    """Every check of `board_escalated_blocks_dependent` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    data, entries, runs = data_of(run), entries_of(run), runs_by_label(run, cards, ("A", "C"))
    failures = lane_order_failures(value)
    if run["exit_code"] != 1 or (run["envelope"] or {}).get("ok") is not True or data.get("ok") is not False:
        failures.append(f"run: {printed(run)}, expected exit 1 with data.ok false")
    failures += levels_failures(run, cards, [["A", "C"], ["B"]])
    a = entries.get(cards["A"]) or {}
    shown = (a.get("status"), a.get("escalated"), a.get("story"), a.get("subtask"), a.get("failed_phase"))
    if shown != ("escalated", True, cards[story_name("A")], cards["a1"], "review"):
        failures.append(f"A: entry {a}, expected escalated at a1's review in A's story")
    failures += done_failures(run, cards, ("C",))
    expected_b = {"milestone_id": cards["B"], "status": "blocked", "blocked_by": [cards["A"]]}
    if entries.get(cards["B"]) != expected_b:
        failures.append(f"B: entry {entries.get(cards['B'])}, expected {expected_b}")
    listed = [(row.get("id"), row.get("milestone_id")) for row in listing_rows(value)]
    if len(listed) != 2 or {run_id for run_id, _ in listed} != {runs["A"], runs["C"]} or any(m == cards["B"] for _, m in listed):
        failures.append(f"listing: {listed}, expected exactly A's and C's runs, none of B")
    if value["observed"].get("run_dirs") != [runs["A"], runs["C"]]:
        failures.append(f"run dirs: {value['observed'].get('run_dirs')}, expected exactly A's and C's runs")
    after, b_branch = value["git"]["after"], task_branch_of(cards, "B")
    if b_branch in after["branches"] or worktree_of(after, b_branch) is not None:
        failures.append(f"git: {b_branch} or its worktree exists, expected B never dispatched")
    b1_after = board_statuses(value["board"]["after"], cards)["b1"]
    if b1_after != value["observed"].get("b1_before"):
        failures.append(f"b1: status {b1_after!r}, expected unchanged {value['observed'].get('b1_before')!r}")
    failures += branch_failures(value, ("A", "C"))
    failures += board_properties_failures(value)
    return failures


def board_one_slot_failures(value: dict) -> list[str]:
    """Every check of `board_one_slot` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    failures = lane_order_failures(value)
    failures += board_ok_failures(run)
    failures += done_failures(run, cards, ("X", "Y"))
    failures += branch_failures(value, ("X", "Y"))
    failures += board_properties_failures(value, ("spans_disjoint",))
    return failures


def board_claim_refused_failures(value: dict) -> list[str]:
    """Every check of `board_claim_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    refused, finished = value["commands"]
    card_run = data_of(finished).get("run_id")
    message = error_message(refused)
    between = value["observed"]["between"]
    failures = []
    if not refused_as(refused, "ClaimedError"):
        failures.append(f"refusal: {printed(refused)}, expected exit 3 and ClaimedError")
    if not message.startswith(f"card {cards['b1']} is being driven by run {card_run}"):
        failures.append(f"message: {message!r}, expected b1 driven by the card run {card_run}")
    if CLAIM_HOLDER_FORM.search(message) is None:
        failures.append(f"holder form: {message!r}, expected (pid ... on ..., heartbeat ...s ago)")
    if value["observed"].get("holder_is_the_lease") is not True:
        failures.append("holder: the pid the message names is not the card run's lease pid")
    if between["after"] != between["before"]:
        failures.append(f"between: {between['after']} after the refused board, expected {between['before']}")
    if between["before"]["runs"] != [card_run]:
        failures.append(f"before: runs {between['before']['runs']}, expected only the card run")
    if not answered_ok(finished) or data_of(finished).get("status") != "done":
        failures.append(f"card run: {printed(finished)}, expected exit 0, done")
    failures += board_properties_failures(value)
    return failures


def board_blocked_pair(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A and B blocked by A on two slots; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    runs = runs_by_label(run, cards, ("A", "B"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {"blocker_before_dependent": story_before_runs(statuses, cards, runs, "A", "B")},
    )
    return checked(body, board_blocked_pair_failures)


def board_two_blockers_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, B and C blocked by both on one slot, which `am` refuses before anything is written; return the body."""
    cards = build_two_blocker_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": [],
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"run_dirs": run_dir_names(sandbox)},
    }
    return checked(body, board_two_blockers_refused_failures)


def board_stacks_on_blocker(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A and B blocked by A on one slot; return the body, with b1's worktree read after the run."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    runs = runs_by_label(run, cards, ("A", "B"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {"blocker_before_dependent": story_before_runs(statuses, cards, runs, "A", "B")},
        observed={"b_worktree": b_worktree_fact(sandbox, cards)},
    )
    return checked(body, board_stacks_on_blocker_failures)


def board_three_chain(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, B blocked by A and C blocked by B on two slots; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",)), ("C", ("B",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    runs = runs_by_label(run, cards, ("A", "B", "C"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {
            "a_before_b": story_before_runs(statuses, cards, runs, "A", "B"),
            "b_before_c": story_before_runs(statuses, cards, runs, "B", "C"),
        },
    )
    return checked(body, board_three_chain_failures)


def board_relaunch_stacks(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A alone, set it `done` when it is not, read what it left, add B blocked by A, and run the board again;
    return the body."""
    cards = build_milestones(sandbox, (("A", ()),))
    before = board_state(sandbox), git_state(sandbox)
    first = run_am(sandbox, pin, *board_args(sandbox, 1))
    a_status = board_statuses(board_state(sandbox), cards)["A"]
    if a_status != "done":
        brd(sandbox, "update", cards["A"], "--status", "done")
    state = git_state(sandbox)
    between = {
        "a_status": a_status,
        "set_done": a_status != "done",
        "integrate_tip": state["branches"].get(integrate_of(cards, "A")),
        "a1_tip": state["branches"].get(task_branch_of(cards, "A")),
        "branches": sorted(state["branches"]),
    }
    add_milestone(sandbox, cards, "B", ("A",))
    second = run_am(sandbox, pin, *board_args(sandbox, 1))
    body = board_body(sandbox, pin, cards, [first, second], before, board_run_order([first, second]), observed={"between": between})
    return checked(body, board_relaunch_stacks_failures)


def board_two_independent(sandbox: Sandbox, pin: Pin) -> dict:
    """Run X and Y on two slots with an implement rendezvous of 2; return the body in the board form."""
    cards = build_milestones(sandbox, (("X", ()), ("Y", ())))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2), switches=rendezvous_switches(sandbox, 2))
    runs, order = runs_by_label(run, cards, ("X", "Y")), board_run_order([run])
    body = board_body(
        sandbox, pin, cards, [run], before, order,
        cross=lambda statuses: {
            "implements_meet": phases_meet(statuses.get(runs["X"], {}), cards["x1"], statuses.get(runs["Y"], {}), cards["y1"], "implement")
        },
        observed={"rendezvous": arrived(sandbox)},
    )
    return checked(board_form(body, order), board_two_independent_failures)


def board_escalated_blocks_dependent(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, C and B blocked by A on two slots with A's review failing; return the body in the board form."""
    cards = build_milestones(sandbox, (("A", ()), ("C", ()), ("B", ("A",))))
    marker = mark_review_fail(sandbox, task_branch_of(cards, "A"))
    b1_before = board_statuses(board_state(sandbox), cards)["b1"]
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    marker.unlink()
    order = board_run_order([run])
    body = board_body(sandbox, pin, cards, [run], before, order, observed={"b1_before": b1_before})
    return checked(board_form(body, order), board_escalated_blocks_dependent_failures)


def board_one_slot(sandbox: Sandbox, pin: Pin) -> dict:
    """Run X and Y on one shared slot; return the body in the board form."""
    cards = build_milestones(sandbox, (("X", ()), ("Y", ())))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    runs, order = runs_by_label(run, cards, ("X", "Y")), board_run_order([run])
    body = board_body(
        sandbox, pin, cards, [run], before, order,
        cross=lambda statuses: {
            "spans_disjoint": spans_disjoint(
                statuses.get(runs["X"], {}), cards[story_name("X")], statuses.get(runs["Y"], {}), cards[story_name("Y")]
            )
        },
    )
    return checked(board_form(body, order), board_one_slot_failures)


def board_claim_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Hold `am run --card b1` in explore, read what is there, run the board on one slot (refused by the live claim),
    read again, then release and finish the card run; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["b1"], "explore")])
    card_args = (
        "run", "--card", cards["b1"], "--repo-dir", root, "--base-branch", "main", "--branch-prefix", HOLD_PREFIX,
        "--verify", VERIFY,
    )
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *card_args, switches=holds.switches)
    try:
        holds.wait_held(cards["b1"], "explore")
        card_run = wait_until(lambda: listed_run(sandbox, pin), "the card run to be listed")
        seen_before, rows = claim_view(sandbox, pin, cards)
        refused = run_am(sandbox, pin, *board_args(sandbox, 1))
        seen_after, _ = claim_view(sandbox, pin, cards)
        holds.release_all()
        finished = finish_am(process, card_args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    body = board_body(
        sandbox, pin, cards, [refused, finished], before, [card_run],
        observed={
            "between": {"before": seen_before, "after": seen_after},
            "holder_is_the_lease": holder_is_the_lease(refused, rows, card_run),
        },
    )
    return checked(body, board_claim_refused_failures)


CASES = (
    MilestoneCase(
        "board_two_independent",
        runs="am run --board --max-concurrent 2 over X and Y with an implement rendezvous of 2",
        leaves="done; one level [X, Y]; two runs, each journal its own milestone's; implements meet; board form",
        scenario=board_two_independent,
        check=board_two_independent_failures,
    ),
    MilestoneCase(
        "board_blocked_pair",
        runs="am run --board --max-concurrent 2 over A and B blocked by A",
        leaves="done; levels [A], [B]; entries A then B; A's story ends before B's starts",
        scenario=board_blocked_pair,
        check=board_blocked_pair_failures,
    ),
    MilestoneCase(
        "board_escalated_blocks_dependent",
        runs="am run --board --max-concurrent 2 over A, C and B blocked by A, with A's review failing",
        leaves="exit 1; A escalated at review, C done, B blocked by A and never dispatched; board form",
        scenario=board_escalated_blocks_dependent,
        check=board_escalated_blocks_dependent_failures,
    ),
    MilestoneCase(
        "board_one_slot",
        runs="am run --board --max-concurrent 1 over X and Y",
        leaves="done; the two stories' spans do not overlap; board form",
        scenario=board_one_slot,
        check=board_one_slot_failures,
    ),
    MilestoneCase(
        "board_claim_refused",
        runs="am run --card b1 held in explore; am run --board --max-concurrent 1; the card run released",
        leaves="exit 3 ClaimedError naming the card run, the holder its lease; nothing changed around it; the card run done",
        scenario=board_claim_refused,
        check=board_claim_refused_failures,
    ),
    MilestoneCase(
        "board_two_blockers_refused",
        runs="am run --board --max-concurrent 1 over A, B and C blocked by both (B redrawn until A's id sorts first)",
        leaves="exit 3 MilestoneBlockersError naming C; no run, run folder or branch; the board unchanged",
        scenario=board_two_blockers_refused,
        check=board_two_blockers_refused_failures,
    ),
    MilestoneCase(
        "board_stacks_on_blocker",
        runs="am run --board --max-concurrent 1 over A and B blocked by A",
        leaves="done; B's run and subtask on A's integrate branch; B's branches hold A's commits; main unmoved",
        scenario=board_stacks_on_blocker,
        check=board_stacks_on_blocker_failures,
    ),
    MilestoneCase(
        "board_three_chain",
        runs="am run --board --max-concurrent 2 over A, B blocked by A, C blocked by B",
        leaves="done; each run on the integrate branch of the one before; containment one way; main unmoved",
        scenario=board_three_chain,
        check=board_three_chain_failures,
    ),
    MilestoneCase(
        "board_relaunch_stacks",
        runs="am run --board over A alone; A set done; B blocked by A added; am run --board again",
        leaves="A's integrate branch kept; B alone dispatched on it; A run once; A's branches unmoved",
        scenario=board_relaunch_stacks,
        check=board_relaunch_stacks_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
