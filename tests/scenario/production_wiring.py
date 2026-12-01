"""The `wiring_*` scenario family: one `am run --card` under the stand-in, driven only through `am`'s command line.

Re-expresses `tests/e2e/test_production_wiring.py` of the pinned `am`. Every case runs one subtask under a story under
a milestone; the table `CASES` gives each case's setup (the stand-in's switches, the repository) and its check, which
names every way the recording departs from what the run must leave behind.
"""

import hashlib
import json
import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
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
    run_am,
    run_section,
    worktree_facts,
)
from tests.scenario.fake_claude import CRITIC_BLOCK_REASON, CRITIC_BLOCKS_ENV, USAGE_LIMIT_ENV
from tests.scenario.sandbox import Sandbox, add_card, git

AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The seven agent phases of `am`'s task workflow, in the order a clean run walks them."""

RESULT_HEADING = "## Result contract"
"""The heading of the brief's result section, as `am`'s `prompt.RESULT_HEADING` writes it."""

FEEDBACK_SECTION = "\n## feedback\n"
"""How `am`'s `prompt._assemble` heads a brief's feedback section."""

FEEDBACK_TITLE = "Feedback from review"
"""The first line of a feedback section's body, as `am`'s `prompt.FEEDBACK_TITLE` writes it."""

DOCS_SUBJECT = "docs: add spec and plan for {title}"
"""The subject of the commit `am` makes of the spec and the plan (`steps.docs_commit.SUBJECT_TEMPLATE`)."""

TRAILER_PREFIX = "Plan-Hash: "
"""The trailer every branch commit carries (`steps.docs_commit.TRAILER_PREFIX`)."""

SUBTASK_TITLE = "Subtask"
"""The title of the one subtask every case runs."""

IGNORED_DOCUMENTS = "docs/superpowers/\n"
"""The `.gitignore` line that keeps the spec and the plan out of history."""

LIMIT_LEAD = timedelta(seconds=20)
"""The least time between writing a waited-out limit line and the reset it names, so `am` reads a reset to come."""

_SCHEMA = re.compile(r"```json\n(?P<schema>.*?)\n```", re.S)


@dataclass(frozen=True)
class WiringCase:
    """One case: its scenario name, the stand-in's setup, extra `am run` options, and what the run must leave behind."""

    name: str
    leaves: str
    check: Callable[[dict], list[str]]
    critic_blocks: Mapping[str, int] | None = None
    ignore_documents: bool = False
    limit: str | None = None
    run_options: tuple[str, ...] = ()


def _run_entry(value: dict) -> dict:
    return value["commands"][0]


def _section(value: dict) -> dict:
    return value["runs"][0]


def _log_entry(section: dict, phase: str, attempt: int) -> dict | None:
    for entry in section["reads"]["logs"]:
        if entry["argv"][-4:] == ["--phase", phase, "--attempt", str(attempt)]:
            return entry
    return None


def _artifact(section: dict, phase: str, attempt: int, name: str) -> dict:
    entry = _log_entry(section, phase, attempt)
    if entry is None or not answered_ok(entry):
        return {}
    return entry["envelope"]["data"]["artifacts"].get(name) or {}


def brief(section: dict, phase: str, attempt: int) -> str | None:
    """The brief `am` gave `phase`'s attempt `attempt`, from its `am logs` read; None when there is none."""
    artifact = _artifact(section, phase, attempt, "prompt")
    return artifact.get("text") if artifact.get("present") else None


def result(section: dict, phase: str, attempt: int) -> dict | None:
    """The result `phase`'s attempt `attempt` wrote, parsed, from its `am logs` read; None when there is none."""
    artifact = _artifact(section, phase, attempt, "result")
    if not artifact.get("present"):
        return None
    try:
        parsed = json.loads(artifact.get("text") or "")
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def feedback_of(text: str) -> str | None:
    """The body of a brief's feedback section, or None when it has none."""
    start = text.find(FEEDBACK_SECTION)
    if start < 0:
        return None
    body = text[start + len(FEEDBACK_SECTION) :]
    end = body.find("\n## ")
    return body if end < 0 else body[:end]


def _agent_attempts(section: dict) -> list[tuple[str, int]]:
    found = []
    for entry in section["reads"]["logs"]:
        if "--attempt" in entry["argv"]:
            found.append((entry["argv"][-3], int(entry["argv"][-1])))
    return found


def _outcome(value: dict, exit_code: int, status: str, failed_phase: str | None) -> list[str]:
    run = _run_entry(value)
    data = data_of(run)
    failures = []
    if run["exit_code"] != exit_code or not (isinstance(run["envelope"], dict) and run["envelope"].get("ok") is True):
        failures.append(f"run: {printed(run)}, expected exit {exit_code} with ok true")
    if data.get("status") != status:
        failures.append(f"run: data.status is {data.get('status')!r}, expected {status!r}")
    if data.get("failed_phase") != failed_phase:
        failures.append(f"run: data.failed_phase is {data.get('failed_phase')!r}, expected {failed_phase!r}")
    return failures


def _subtask_status(value: dict) -> str | None:
    subtask = value["cards"]["subtask"]
    return next((card["status"] for card in value["board"]["after"] if card["id"] == subtask), None)


def _subtask_done(value: dict) -> list[str]:
    status = _subtask_status(value)
    return [] if status == "done" else [f"board: the subtask is {status!r}, expected 'done'"]


def _walked(value: dict, expected: list[str]) -> list[str]:
    phases = [entry["phase"] for entry in value["observed"]["launches"]]
    return [] if phases == expected else [f"launches: phases {phases}, expected {expected}"]


def _budget(value: dict, expected: dict) -> list[str]:
    budget = value["observed"].get("budget")
    return [] if budget == expected else [f"observed.budget is {budget}, expected {expected}"]


def _attempt_folder(entry: dict) -> str:
    return Path(entry["result_path"]).parent.name


def _clean_run_failures(value: dict) -> list[str]:
    failures = _outcome(value, 0, "done", None) + _subtask_done(value)
    section = _section(value)
    for story in section["final_status"]["stories"]:
        for node in story["subtasks"]:
            agent = {phase["name"]: phase for phase in node["phases"] if phase["kind"] == "agent"}
            if sorted(agent) != sorted(AGENT_PHASES):
                failures.append(f"final_status: agent phases {sorted(agent)}, expected {sorted(AGENT_PHASES)}")
            for name, phase in agent.items():
                statuses = [attempt["status"] for attempt in phase["attempts"]]
                if phase["status"] != "done" or statuses != ["ok"]:
                    failures.append(f"phase {name}: status {phase['status']!r} with attempts {statuses}, expected done with ['ok']")
    return failures


def _documents_committed(value: dict) -> list[str]:
    failures = []
    documents, worktree = value["observed"]["documents"], value["observed"]["worktree"]
    expected_hash = documents["plan_hash"]
    for name in ("spec_path", "plan_path"):
        path = documents[name]
        if not documents[name.replace("_path", "_exists")]:
            failures.append(f"documents: {name} {path!r} is not a file in the worktree")
        if path not in worktree["files"]:
            failures.append(f"documents: {name} {path!r} is not tracked in the worktree")
    commits = worktree["commits"]
    subject = DOCS_SUBJECT.format(title=SUBTASK_TITLE)
    if not commits or commits[0]["subject"] != subject:
        failures.append(f"worktree: the oldest commit is {commits[:1]}, expected the subject {subject!r}")
    else:
        if commits[0]["files"] != sorted([documents["spec_path"], documents["plan_path"]]):
            failures.append(f"worktree: the docs commit touched {commits[0]['files']}, expected the spec and the plan")
        last = commits[0]["body"].splitlines()[-1:] or [""]
        if last[0] != f"{TRAILER_PREFIX}{expected_hash}":
            failures.append(f"worktree: the docs commit ends {last[0]!r}, expected {TRAILER_PREFIX}{expected_hash}")
    return failures


def _every_commit_tagged(value: dict) -> list[str]:
    commits = value["observed"]["worktree"]["commits"]
    if not commits:
        return ["worktree: the branch has no commit over main"]
    untagged = [commit["subject"] for commit in commits if TRAILER_PREFIX.strip() not in commit["body"]]
    return [f"worktree: commits {untagged} carry no Plan-Hash trailer"] if untagged else []


def _hash_agreement(value: dict) -> list[str]:
    failures = []
    section, expected_hash = _section(value), value["observed"]["documents"]["plan_hash"]
    commits = value["observed"]["worktree"]["commits"]
    implement, review = result(section, "implement", 1) or {}, result(section, "review", 1) or {}
    if implement.get("plan_hash") != expected_hash or review.get("plan_hash") != expected_hash:
        failures.append(
            f"results: implement's plan_hash {implement.get('plan_hash')!r} and review's {review.get('plan_hash')!r}, "
            f"expected the plan's {expected_hash!r}"
        )
    if review.get("porcelain") != "":
        failures.append(f"results: review's porcelain is {review.get('porcelain')!r}, expected ''")
    if review.get("commit_count") != len(commits) or review.get("tagged_count") != len(commits):
        failures.append(
            f"results: review counted {review.get('commit_count')!r} commits and {review.get('tagged_count')!r} tagged, "
            f"expected {len(commits)} and {len(commits)}"
        )
    if f"\n## plan_hash\n{expected_hash}\n" not in (brief(section, "implement", 1) or ""):
        failures.append(f"briefs: implement's brief has no plan_hash section holding {expected_hash!r}")
    return failures


def _briefs_carry_the_contract(value: dict) -> list[str]:
    failures = []
    section = _section(value)
    for phase in AGENT_PHASES:
        text = brief(section, phase, 1)
        result_path = _artifact(section, phase, 1, "result").get("path")
        if text is None:
            failures.append(f"briefs: {phase} has no recorded brief")
            continue
        if RESULT_HEADING not in text:
            failures.append(f"briefs: {phase}'s brief has no {RESULT_HEADING!r}")
        if not result_path or result_path not in text:
            failures.append(f"briefs: {phase}'s brief does not name its result path {result_path!r}")
        schema = _SCHEMA.search(text)
        try:
            parsed = json.loads(schema.group("schema")) if schema else None
        except json.JSONDecodeError:
            parsed = None
        if not isinstance(parsed, dict) or "properties" not in parsed:
            failures.append(f"briefs: {phase}'s brief embeds no JSON schema with properties")
    return failures


def _no_feedback_except(value: dict, kept: set[tuple[str, int]]) -> list[str]:
    section = _section(value)
    found = [
        f"{phase}.{attempt}"
        for phase, attempt in _agent_attempts(section)
        if (phase, attempt) not in kept and feedback_of(brief(section, phase, attempt) or "") is not None
    ]
    return [f"briefs: {found} carry a feedback section, expected none"] if found else []


def wiring_card_run_failures(value: dict) -> list[str]:
    """Every check of `wiring_card_run` the recording fails; empty when it passed."""
    failures = _clean_run_failures(value)
    launches, worktree = value["observed"]["launches"], value["observed"]["worktree"]
    failures += _walked(value, list(AGENT_PHASES))
    away = [entry["phase"] for entry in launches if entry["cwd"] != worktree["path"]]
    if away:
        failures.append(f"launches: {away} did not run in the worktree {worktree['path']!r}")
    if worktree["status"] != "" or worktree["stray"] != []:
        failures.append(f"worktree: status {worktree['status']!r} and run files {worktree['stray']}, expected both empty")
    failures += _briefs_carry_the_contract(value)
    failures += _documents_committed(value)
    failures += _every_commit_tagged(value)
    failures += _hash_agreement(value)
    failures += _no_feedback_except(value, set())
    return failures


def _critic_once(critic: str, author: str, walked: list[str]) -> Callable[[dict], list[str]]:
    def failures_of(value: dict) -> list[str]:
        failures = _outcome(value, 0, "done", None) + _subtask_done(value)
        failures += _budget(value, {critic: 0}) + _walked(value, walked)
        folders = [_attempt_folder(entry) for entry in value["observed"]["launches"] if entry["phase"] == author]
        if folders != [f"{author}.1", f"{author}.2"]:
            failures.append(f"launches: {author} ran in {folders}, expected [{author}.1, {author}.2]")
        feedback = feedback_of(brief(_section(value), author, 2) or "")
        if feedback is None:
            failures.append(f"briefs: {author}.2 has no feedback section")
        elif feedback.splitlines()[:1] != [FEEDBACK_TITLE] or f"- {critic}: " not in feedback or CRITIC_BLOCK_REASON not in feedback:
            failures.append(f"briefs: {author}.2's feedback is {feedback!r}, expected {FEEDBACK_TITLE!r} and {critic}'s block reason")
        return failures + _no_feedback_except(value, {(author, 2)})

    return failures_of


wiring_critic_spec_once_failures = _critic_once(
    "validate_spec", "spec", ["explore", "spec", "validate_spec", "spec", "validate_spec", "plan", "validate_plan", "implement", "review"]
)
"""Every check of `wiring_critic_spec_once` the recording fails; empty when it passed."""

wiring_critic_plan_once_failures = _critic_once(
    "validate_plan", "plan", ["explore", "spec", "validate_spec", "plan", "validate_plan", "plan", "validate_plan", "implement", "review"]
)
"""Every check of `wiring_critic_plan_once` the recording fails; empty when it passed."""


def wiring_critic_spec_twice_failures(value: dict) -> list[str]:
    """Every check of `wiring_critic_spec_twice` the recording fails; empty when it passed."""
    failures = _outcome(value, 1, "escalated", "validate_spec")
    detail = data_of(_run_entry(value)).get("detail") or ""
    if "blocked=validation" not in detail or CRITIC_BLOCK_REASON not in detail:
        failures.append(f"run: data.detail is {detail!r}, expected blocked=validation and the block reason")
    failures += _budget(value, {"validate_spec": 0})
    failures += _walked(value, ["explore", "spec", "validate_spec", "spec", "validate_spec"])
    if _subtask_status(value) == "done":
        failures.append("board: the subtask is 'done', expected it not done")
    return failures


def wiring_critic_both_once_failures(value: dict) -> list[str]:
    """Every check of `wiring_critic_both_once` the recording fails; empty when it passed."""
    failures = _outcome(value, 0, "done", None)
    failures += _budget(value, {"validate_plan": 0, "validate_spec": 0})
    walked = ["explore", "spec", "validate_spec", "spec", "validate_spec", "plan", "validate_plan", "plan", "validate_plan"]
    return failures + _walked(value, [*walked, "implement", "review"])


def wiring_ignored_documents_failures(value: dict) -> list[str]:
    """Every check of `wiring_ignored_documents` the recording fails; empty when it passed."""
    failures = _outcome(value, 0, "done", None) + _subtask_done(value)
    documents, worktree = value["observed"]["documents"], value["observed"]["worktree"]
    for name in ("spec", "plan"):
        if not documents[f"{name}_exists"]:
            failures.append(f"documents: {name}_path {documents[f'{name}_path']!r} is not a file in the worktree")
    tracked = [path for path in worktree["files"] if path.startswith("docs/superpowers/")]
    if tracked:
        failures.append(f"worktree: {tracked} are tracked, expected nothing under docs/superpowers/")
    if worktree["status"] != "":
        failures.append(f"worktree: status {worktree['status']!r}, expected ''")
    failures += _every_commit_tagged(value)
    subject = DOCS_SUBJECT.format(title=SUBTASK_TITLE)
    docs = [commit["subject"] for commit in worktree["commits"] if commit["subject"].startswith(subject)]
    if docs:
        failures.append(f"worktree: {docs} is a docs commit, expected none")
    return failures


def _limit_hits(value: dict) -> list[str]:
    hits = value["observed"]["limit"]["table"]["explore"]["hits"]
    return [] if hits == 0 else [f"observed.limit: explore has {hits} hits left, expected 0"]


def wiring_usage_limit_far_failures(value: dict) -> list[str]:
    """Every check of `wiring_usage_limit_far` the recording fails; empty when it passed."""
    failures = _outcome(value, 1, "escalated", "explore")
    detail = data_of(_run_entry(value)).get("detail") or ""
    reset = value["observed"]["limit"]["reset"]
    for piece in ("usage limit hit (weekly", reset, "--max-limit-wait 6h"):
        if piece not in detail:
            failures.append(f"run: data.detail is {detail!r}, expected it to hold {piece!r}")
    failures += _limit_hits(value)
    if value["observed"]["launches"] != []:
        failures.append(f"launches: {value['observed']['launches']}, expected none")
    events = (_section(value)["reads"]["events"]["envelope"] or {}).get("data", {}).get("events", [])
    upserts = [event["payload"]["config"]["max_limit_wait_hours"] for event in events if event["event"] == "run_upsert"]
    if not upserts or upserts[0] != 6:
        failures.append(f"events: run_upsert's max_limit_wait_hours is {upserts[:1]}, expected 6")
    return failures


def wiring_usage_limit_waited_failures(value: dict) -> list[str]:
    """Every check of `wiring_usage_limit_waited` the recording fails; empty when it passed."""
    failures = _outcome(value, 0, "done", None) + _limit_hits(value)
    folders = [_attempt_folder(entry) for entry in value["observed"]["launches"] if entry["phase"] == "explore"]
    if folders != ["explore.2"]:
        failures.append(f"launches: explore ran in {folders}, expected ['explore.2']")
    stdout = _artifact(_section(value), "explore", 1, "stdout")
    if "hit your session limit" not in (stdout.get("text") or ""):
        failures.append(f"logs: explore.1's stdout is {stdout.get('text')!r}, expected the limit line")
    return failures


def _far_limit(now: datetime) -> tuple[str, str]:
    reset = now + timedelta(days=3)
    return f"You've hit your weekly limit · resets {reset:%b} {reset.day}, 8pm (UTC)", f"{reset:%Y-%m-%d}T20:00:00+00:00"


def _waited_limit(now: datetime) -> tuple[str, str]:
    soonest = now + LIMIT_LEAD
    reset = datetime.fromtimestamp(math.ceil(soonest.timestamp() / 60) * 60, UTC)
    clock = f"{int(reset.strftime('%I'))}:{reset:%M}{reset.strftime('%p').lower()}"
    return f"You've hit your session limit · resets {clock} (UTC)", reset.isoformat()


LIMITS = {"far": _far_limit, "waited": _waited_limit}
"""Each usage-limit setup: from the current UTC time, the line the stand-in prints and the reset instant it names."""


def _documents(section: dict, worktree: Path) -> dict:
    spec, plan = result(section, "spec", 1) or {}, result(section, "plan", 1) or {}
    spec_path, plan_path = spec.get("path"), plan.get("path")
    if not isinstance(spec_path, str) or not isinstance(plan_path, str):
        return {}
    plan_file = worktree / plan_path
    return {
        "spec_path": spec_path,
        "plan_path": plan_path,
        "spec_exists": (worktree / spec_path).is_file(),
        "plan_exists": plan_file.is_file(),
        "plan_hash": hashlib.sha256(plan_file.read_bytes()).hexdigest()[:8] if plan_file.is_file() else None,
    }


def run_case(case: WiringCase, sandbox: Sandbox, pin: Pin) -> dict:
    """Run `case` once in `sandbox` against `pin` and return its recording body; a failed check raises `RecordingError`."""
    root = str(sandbox.root)
    milestone = add_card(sandbox, "Milestone 1")
    story = add_card(sandbox, "Story", parent=milestone)
    subtask = add_card(sandbox, SUBTASK_TITLE, parent=story)
    if case.ignore_documents:
        (sandbox.root / ".gitignore").write_text(IGNORED_DOCUMENTS, encoding="utf-8")
        git(sandbox.env, sandbox.root, "add", ".gitignore")
        git(sandbox.env, sandbox.root, "commit", "-m", "ignore docs/superpowers")
    switches: dict[str, str] = {}
    observed: dict = {}
    budget_file = sandbox.base / "critic-blocks.json"
    limit_file = sandbox.base / "usage-limit.json"
    if case.critic_blocks is not None:
        budget_file.write_text(json.dumps(dict(case.critic_blocks)), encoding="utf-8")
        switches[CRITIC_BLOCKS_ENV] = str(budget_file)
    reset = None
    if case.limit is not None:
        line, reset = LIMITS[case.limit](datetime.now(UTC))
        limit_file.write_text(json.dumps({"explore": {"hits": 1, "line": line}}), encoding="utf-8")
        switches[USAGE_LIMIT_ENV] = str(limit_file)
    board_before, git_before = board_state(sandbox), git_state(sandbox)
    run = run_am(
        sandbox, pin, "run", "--card", subtask, "--repo-dir", root, "--base-branch", "main", "--branch-prefix", "m1",
        "--verify", VERIFY, *case.run_options, switches=switches,
    )
    run_id, worktree = data_of(run).get("run_id"), data_of(run).get("worktree")
    if not isinstance(run_id, str) or not isinstance(worktree, str):
        raise RecordingError(f"am run printed no data.run_id and data.worktree: {printed(run)}")
    board_after, git_after = board_state(sandbox), git_state(sandbox)
    section = run_section(sandbox, pin, run_id)
    listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
    ok_data(listing)
    observed["launches"] = fake_log(sandbox, run_id)
    observed["worktree"] = {"path": worktree, **worktree_facts(sandbox.env, Path(worktree))}
    observed["documents"] = _documents(section, Path(worktree))
    if case.critic_blocks is not None:
        observed["budget"] = json.loads(budget_file.read_text(encoding="utf-8"))
    if case.limit is not None:
        observed["limit"] = {"table": json.loads(limit_file.read_text(encoding="utf-8")), "reset": reset}
    body = {
        "cards": {"milestone": milestone, "story": story, "subtask": subtask},
        "commands": [run],
        "streams": [],
        "runs": [section],
        "listing": listing,
        "board": {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)},
        "git": {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)},
        "observed": observed,
    }
    failures = case.check(body)
    if failures:
        raise RecordingError(failures[0])
    return body


CASES = (
    WiringCase(
        "wiring_card_run",
        leaves="done on the board; seven phases ok in the worktree; briefs carry the contract; docs commit first; "
        "Plan-Hash agreed; no feedback",
        check=wiring_card_run_failures,
    ),
    WiringCase(
        "wiring_critic_spec_once",
        critic_blocks={"validate_spec": 1},
        leaves="done; spec runs twice, the second brief carries validate_spec's feedback",
        check=wiring_critic_spec_once_failures,
    ),
    WiringCase(
        "wiring_critic_plan_once",
        critic_blocks={"validate_plan": 1},
        leaves="done; plan runs twice, the second brief carries validate_plan's feedback",
        check=wiring_critic_plan_once_failures,
    ),
    WiringCase(
        "wiring_critic_spec_twice",
        critic_blocks={"validate_spec": 2},
        leaves="escalated at validate_spec with blocked=validation; the subtask not done",
        check=wiring_critic_spec_twice_failures,
    ),
    WiringCase(
        "wiring_critic_both_once",
        critic_blocks={"validate_spec": 1, "validate_plan": 1},
        leaves="done; spec and plan each loop once",
        check=wiring_critic_both_once_failures,
    ),
    WiringCase(
        "wiring_ignored_documents",
        ignore_documents=True,
        leaves="done; the documents on disk but untracked; every commit tagged; no docs commit",
        check=wiring_ignored_documents_failures,
    ),
    WiringCase(
        "wiring_usage_limit_far",
        limit="far",
        run_options=("--max-limit-wait", "6"),
        leaves="escalated at explore naming the weekly reset and --max-limit-wait 6h; nothing launched",
        check=wiring_usage_limit_far_failures,
    ),
    WiringCase(
        "wiring_usage_limit_waited",
        limit="waited",
        run_options=("--max-limit-wait", "1"),
        leaves="done after waiting out the session reset; explore dispatched again as explore.2",
        check=wiring_usage_limit_waited_failures,
    ),
)
"""The family's cases, in the order they are recorded."""


def _scenario(case: WiringCase) -> Callable[[Sandbox, Pin], dict]:
    return lambda sandbox, pin: run_case(case, sandbox, pin)


SCENARIOS = {case.name: _scenario(case) for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the run must leave behind."""
