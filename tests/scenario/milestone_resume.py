"""The `resume_*` scenario family: a milestone run killed with c1 in `plan` and d3 in `implement`, after C's merged base
was built, and resumed under the same run id.

Re-expresses `tests/e2e/test_milestone_resume.py` of the pinned `am`, on its merged-base board: A (a1) and B (b1)
independent, C (c1) blocked by both and run on their merged base, D (d1, d2, d3) a sibling lane. Up to three lanes run
at once, so the case is recorded in the lane form (`lanes.lane_form`). Its first `am run` passes `--isolation none` so
the held stand-in outlives the killed `am`.
"""

from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    git_state,
    kill_am,
    launches_by_card,
    milestone_args,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import lane_form
from tests.scenario.milestone_run import (
    MilestoneCase,
    all_done,
    checked,
    each_phase,
    lane_order_failures,
    listed_run,
    main_unmoved,
    phase_counts,
    phases_of,
    properties_failures,
    recorded_runs,
    run_properties,
    short_of,
    sides,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import INTEGRATION_BRANCH, PREFIX, branch_of

MERGED_BASE_TITLES = {
    "milestone": "Milestone 7: a merged base under a fake claude",
    "A": "Story A: one blocker of story C",
    "B": "Story B: the other blocker of story C",
    "C": "Story C: blocked by stories A and B",
    "D": "Story D: a sibling lane beside them",
    "a1": "a1: only subtask of story A",
    "b1": "b1: only subtask of story B",
    "c1": "c1: only subtask of story C",
    "d1": "d1: first subtask of story D",
    "d2": "d2: second subtask of story D",
    "d3": "d3: third subtask of story D",
}
"""The merged-base board's cards by name, with the titles of `am`'s `merged_base_board` (conftest l. 430-479)."""

MERGED_BASE_ORDER = ("A", "B", "C", "D")
"""The merged-base board's stories in census order."""

SUBTASKS = ("a1", "b1", "c1", "d1", "d2", "d3")
"""The merged-base board's subtasks in census order."""

IMPLEMENT_SUBJECT = "feat: implement this card"
"""The subject of the commit the stand-in's implement makes."""

MAX_CONCURRENT = "3"
"""A, B and D run at once; C waits for its blockers without holding a slot."""


def build_merged_base_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the merged-base board in conftest's order, and return its cards' ids by name.

    `brd` reports `blocked_by` sorted by card id and ids are random; `am` merges C's base from its blockers in that
    order (pin `dag.story_root`, l. 388-394). So B is deleted and added again, before C exists, until A's id sorts
    before B's: every pass then merges A then B, and `bases` reads `[A, B]`. The redraws have no bound: a bound would
    fail the board whenever A's id happens to sort near the top.
    """
    write_union_attribute(sandbox)
    titles = MERGED_BASE_TITLES
    cards = {"milestone": add_card(sandbox, titles["milestone"])}
    cards["A"] = add_card(sandbox, titles["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    while cards["B"] < cards["A"]:
        brd(sandbox, "delete", cards["B"])
        cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    cards["C"] = add_card(sandbox, titles["C"], parent=cards["milestone"], blocked_by=[cards["A"], cards["B"]])
    cards["D"] = add_card(sandbox, titles["D"], parent=cards["milestone"])
    cards["a1"] = add_card(sandbox, titles["a1"], parent=cards["A"])
    cards["b1"] = add_card(sandbox, titles["b1"], parent=cards["B"])
    cards["c1"] = add_card(sandbox, titles["c1"], parent=cards["C"])
    cards["d1"] = add_card(sandbox, titles["d1"], parent=cards["D"])
    cards["d2"] = add_card(sandbox, titles["d2"], parent=cards["D"], blocked_by=[cards["d1"]])
    cards["d3"] = add_card(sandbox, titles["d3"], parent=cards["D"], blocked_by=[cards["d2"]])
    return cards


def base_branch_of(cards: dict[str, str]) -> str:
    """The branch `am` builds story C's merged base on, `<prefix>/base-<C's short id>` (pin `dag.py` l. 334-340)."""
    return f"{PREFIX}/base-{short_of(cards['C'])}"


def merges_over_main(state: dict, branch: str) -> int | None:
    """How many merge commits `branch`'s log in a `git_state` holds that `main`'s does not; None without the branch."""
    log = state["log"].get(branch)
    if log is None:
        return None
    on_main = {commit["sha"] for commit in state["log"].get("main", [])}
    return sum(1 for commit in log if len(commit["parents"]) > 1 and commit["sha"] not in on_main)


def _run_events(value: dict) -> list[dict]:
    return data_of(value["runs"][0]["reads"]["events"]).get("events") or [] if value["runs"] else []


def resume_killed_milestone_failures(value: dict) -> list[str]:
    """Every check of `resume_killed_milestone` the recording fails; empty when it passed."""
    cards = value["cards"]
    held, killed, after_kill, resume, again = value["commands"]
    held_data, done = data_of(held), data_of(resume)
    lease = (held_data.get("control") or {}).get("lease") or {}
    run_id = (held_data.get("run") or {}).get("id")
    after, between, base = value["git"]["after"], value["observed"]["between"], base_branch_of(cards)
    failures = lane_order_failures(value)
    if (held_data.get("run") or {}).get("status") != "started" or lease.get("live") is not True:
        failures.append(f"held: {printed(held)}, expected the run started with a live lease")
    if killed["exit_code"] != -9 or killed["envelope"] is not None:
        failures.append(f"kill: {printed(killed)}, expected exit -9 and no envelope")
    if (data_of(after_kill).get("run") or {}).get("status") != "started":
        failures.append(f"after the kill: {printed(after_kill)}, expected the run still started")
    if INTEGRATION_BRANCH in between["branches"] or base not in between["branches"] or between["base_merges"] != 1:
        failures.append(f"between: branches {between['branches']} with {between['base_merges']} merges on {base}, "
                        f"expected the base with one merge and no {INTEGRATION_BRANCH}")
    whole = {name: each_phase() for name in ("a1", "b1", "d1", "d2")}
    expected_between = {**whole, "d3": each_phase("implement"), "c1": each_phase("plan")}
    if phase_counts(between["launches"]) != expected_between:
        failures.append(f"between launches: {phase_counts(between['launches'])}, expected {expected_between}")
    if not answered_ok(resume) or done.get("done") is not True or "escalated" in done or done.get("resumed") is not True or (
        done.get("run_id") != run_id
    ):
        failures.append(f"resume: {printed(resume)}, expected exit 0, done, not escalated, resumed, the same run id")
    if lease.get("pid") is None or (done.get("took_over") or {}).get("pid") != lease.get("pid"):
        failures.append(f"took over: {done.get('took_over')}, expected the pid of the held lease {lease.get('pid')!r}")
    if set(done.get("completed") or []) != {cards["c1"], cards["d3"]}:
        failures.append(f"completed: {done.get('completed')}, expected c1 and d3")
    if done.get("bases") != [{"story": cards["C"], "branch": base, "blockers": [cards["A"], cards["B"]]}]:
        failures.append(f"bases: {done.get('bases')}, expected story C on {base} merged from A then B")
    integrated = done.get("integrated") or {}
    if set(integrated.get("merged") or []) != {cards[name] for name in MERGED_BASE_ORDER} or integrated.get("resolved") != []:
        failures.append(f"integrated: {integrated}, expected A, B, C and D merged and nothing resolved")
    expected_final = {name: each_phase() for name in SUBTASKS}
    expected_final["c1"] = {**expected_final["c1"], "plan": 2}
    expected_final["d3"] = {**expected_final["d3"], "implement": 2}
    if phase_counts(value["observed"]["launches"][0]) != expected_final:
        failures.append(f"launches: {phase_counts(value['observed']['launches'][0])}, expected {expected_final}")
    if after["branches"].get(base) != between["base"] or merges_over_main(after, base) != 1:
        failures.append(f"base: {base} at {after['branches'].get(base)} with {merges_over_main(after, base)} merges, "
                        f"expected {between['base']} and one merge")
    if base not in after["contains"].get(branch_of(after["branches"], cards["c1"]), []):
        failures.append(f"contains: {base} is not in c1's branch")
    d2, d3 = branch_of(after["branches"], cards["d2"]), branch_of(after["branches"], cards["d3"])
    on_d2 = {commit["sha"] for commit in after["log"].get(d2, [])}
    subjects = [commit["subject"] for commit in after["log"].get(d3, []) if commit["sha"] not in on_d2]
    if subjects.count(IMPLEMENT_SUBJECT) != 1:
        failures.append(f"d3: d2..d3 subjects {subjects}, expected exactly one {IMPLEMENT_SUBJECT!r}")
    if value["observed"]["worktrees"] != {"c1": "", "d3": ""}:
        failures.append(f"worktrees: {value['observed']['worktrees']}, expected c1's and d3's clean")
    failures += all_done(value) + main_unmoved(value)
    if value["observed"]["remotes"] != []:
        failures.append(f"remotes: {value['observed']['remotes']}, expected none")
    message = ((again["envelope"] or {}).get("error") or {}).get("message", "")
    if not refused_as(again, "NotResumableError") or "finished" not in message:
        failures.append(f"again: {printed(again)}, expected exit 3 refused with NotResumableError saying finished")
    rows = data_of(value["listing"]).get("runs") or []
    if [(row.get("id"), row.get("status")) for row in rows] != [(run_id, "done")]:
        failures.append(f"listing: {[(row.get('id'), row.get('status')) for row in rows]}, expected the one run, done")
    upserts = [event for event in _run_events(value) if event.get("event") == "run_upsert"]
    payload = upserts[-1].get("payload") or {} if upserts else {}
    shown = (payload.get("branch_prefix"), payload.get("base_branch"), (payload.get("config") or {}).get("max_concurrent_stories"))
    if shown != (PREFIX, "main", int(MAX_CONCURRENT)):
        failures.append(f"run_upsert: prefix, base and concurrency {shown}, expected ({PREFIX!r}, 'main', {MAX_CONCURRENT})")
    failures += properties_failures(value)
    return failures


def resume_killed_milestone(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the merged-base milestone with `--isolation none`, `SIGKILL` `am` while c1's plan and d3's implement are held,
    let both orphans finish, then resume twice; return the body in the lane form."""
    cards = build_merged_base_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["c1"], "plan"), (cards["d3"], "implement")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", MAX_CONCURRENT, "--isolation", "none")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["c1"], "plan")
        holds.wait_held(cards["d3"], "implement")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        killed = kill_am(process, args)
        holds.release_all()

        def orphans_logged() -> bool | None:
            launches = launches_by_card(sandbox, run_id, cards)
            return True if "plan" in phases_of(launches, "c1") and "implement" in phases_of(launches, "d3") else None

        wait_until(orphans_logged, "c1's plan and d3's implement orphans to log")
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    after_kill = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    state, base = git_state(sandbox), base_branch_of(cards)
    between = {
        "base": state["branches"].get(base),
        "base_merges": merges_over_main(state, base),
        "branches": sorted(state["branches"]),
        "launches": launches_by_card(sandbox, run_id, cards),
    }
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    again = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
    finished = git_state(sandbox)
    trees = {name: worktree_of(finished, branch_of(finished["branches"], cards[name])) for name in ("c1", "d3")}
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    body = {
        "cards": cards,
        "commands": [held, killed, after_kill, resume, again],
        "streams": [],
        "runs": runs,
        "listing": listing,
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards)],
            "between": between,
            "worktrees": {
                name: None if path is None else git(sandbox.env, Path(path), "status", "--porcelain") for name, path in trees.items()
            },
            "remotes": git(sandbox.env, sandbox.root, "remote").splitlines(),
            "properties": run_properties(runs, {cards["C"]: [cards["A"], cards["B"]]}),
        },
    }
    return checked(lane_form(body, [cards[name] for name in MERGED_BASE_ORDER]), resume_killed_milestone_failures)


CASES = (
    MilestoneCase(
        "resume_killed_milestone",
        runs="am run --milestone --max-concurrent 3 --isolation none, SIGKILL with c1 in plan and d3 in implement; am resume twice",
        leaves="started after the kill, the base merged once; resumed done under the same id, only the two phases again; refused after",
        scenario=resume_killed_milestone,
        check=resume_killed_milestone_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
