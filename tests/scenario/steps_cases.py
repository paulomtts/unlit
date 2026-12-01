"""The steps seam's cases, one per test of `am`'s `tests/steps/` (but `test_reducers.py`), and the checks their answers pass.

`STEPS_CASES` is sent to the steps driver without `expect` and `checks`, which stay here; `steps_failures` reads a
driver answer, raw or masked as committed, against them.
"""

import json
import re

from tests.scenario.steps_cases_docs_commit import DOCS_COMMIT_CASES
from tests.scenario.steps_cases_integrate import INTEGRATE_CASES
from tests.scenario.steps_cases_plan_check import PLAN_CHECK_CASES
from tests.scenario.steps_cases_rollup import ROLLUP_CASES
from tests.scenario.steps_cases_stale_base import STALE_BASE_CASES
from tests.scenario.steps_cases_verify import VERIFY_CASES
from tests.scenario.steps_cases_worktree import WORKTREE_CASES

STEP_GROUPS = ("worktree", "stale_base", "verify", "plan_check", "docs_commit", "integrate", "rollup")
"""The groups of the steps seam, in the order their cases run; a case's `call` is its group."""

STEP_FUNCTIONS: dict[str, tuple[str, ...]] = {
    "worktree": ("ensure", "run_git", "fast_forward_base", "worktree_paths", "branch_exists"),
    "stale_base": (
        "ensure",
        "run_git",
        "fast_forward_base",
        "worktree_paths",
        "branch_exists",
        "commit_documents",
        "plan_hash",
        "with_trailer",
    ),
    "verify": ("run_suite", "run_command", "last_line", "plain_text", "command_diagnostic", "exit_label"),
    "plan_check": ("find_validated_plan", "has_validated_plan", "mark_validated", "matches_card", "pick_plan"),
    "docs_commit": ("commit_documents", "plan_hash", "with_trailer"),
    "integrate": ("merge_tip", "measure_merge", "merge_completed_gate"),
    "rollup": ("set_status", "stored_status", "rollup_status"),
}
"""The public functions each group's calls may name."""

SETUP_KINDS = frozenset(
    {"repo", "bare", "git", "capture", "commit", "write", "write_bytes", "mkdir", "remove", "symlink", "chmod", "env", "path_prepend"}
    | {"board", "card", "brd", "snapshot"}
)
"""The action kinds that build or look at a case's state."""

CALL_KINDS = frozenset({"call", "threads", "holding"})
"""The action kinds that call `am`."""

ACTION_KINDS = SETUP_KINDS | CALL_KINDS
"""Every action kind the steps driver runs."""

ACTION_OPTIONS: dict[str, frozenset[str]] = {
    "git": frozenset({"expect_failure", "capture", "raw"}),
    "call": frozenset({"args", "runner", "env"}),
    "threads": frozenset({"order"}),
}
"""The keys an action may hold beside its kind; some are kinds' names too (`env`, `capture`)."""

CHECK_OPS = (
    "equals",
    "differs",
    "same_as",
    "differs_from",
    "contains",
    "lacks",
    "starts_with",
    "ends_with",
    "matches",
    "length",
    "keys",
    "count_containing",
    "each_lacks",
    "has_item",
    "in_order",
    "absent",
)
"""Every op a check may use."""

STEPS_CASES: list[dict] = [
    *WORKTREE_CASES,
    *STALE_BASE_CASES,
    *VERIFY_CASES,
    *PLAN_CHECK_CASES,
    *DOCS_COMMIT_CASES,
    *INTEGRATE_CASES,
    *ROLLUP_CASES,
]
"""Every case of the steps seam, in the order the driver runs them; `expect` and `checks` are never sent or recorded."""

def action_kind(action: object) -> str | None:
    """The kind of `action`, as the steps driver reads it: its one key that names a kind and allows every other key as an
    option; None when there is none."""
    if not isinstance(action, dict):
        return None
    for kind in action:
        if kind in ACTION_KINDS and set(action) - {kind} <= ACTION_OPTIONS.get(kind, frozenset()):
            return kind
    return None


def calls_of(actions: list[dict]) -> list[dict]:
    """Every `call` action of `actions`, those inside `threads` and `holding` included, in `do` order."""
    found: list[dict] = []
    for action in actions:
        kind = action_kind(action)
        if kind == "call":
            found.append(action)
        elif kind == "threads":
            for calls in action["threads"]:
                found += calls_of(calls)
        elif kind == "holding":
            found += calls_of(action["holding"]["do"])
    return found


ABSENT = object()
"""What `value_at` gives for a path that does not exist."""


def value_at(answer: object, path: list) -> object:
    """The value at `path` (keys and indexes) in `answer`, or `ABSENT`."""
    value = answer
    for step in path:
        if isinstance(value, dict) and isinstance(step, str) and step in value:
            value = value[step]
        elif isinstance(value, list) and type(step) is int and -len(value) <= step < len(value):
            value = value[step]
        else:
            return ABSENT
    return value


def same(first: object, second: object) -> bool:
    """Whether two plain values are equal as JSON (so `1` and `True` differ)."""
    return json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def holds(container: object, item: object) -> bool:
    """A string holding the substring, or a list holding an element equal to `item`."""
    if isinstance(container, str):
        return isinstance(item, str) and item in container
    if isinstance(container, list):
        return any(same(element, item) for element in container)
    return False


def _edge(value: object, expected: object, first: bool) -> bool:
    if isinstance(value, str) and isinstance(expected, str):
        return value.startswith(expected) if first else value.endswith(expected)
    if isinstance(value, list) and isinstance(expected, list) and len(expected) <= len(value):
        part = value[: len(expected)] if first else value[len(value) - len(expected) :]
        return same(part, expected)
    return False


def _has_item(value: object, check: dict, answer: dict) -> bool:
    if not isinstance(value, list):
        return False
    wanted = dict(check.get("where", {}))
    for field, other in check.get("where_same", {}).items():
        wanted[field] = value_at(answer, other)
    if any(item is ABSENT for item in wanted.values()):
        return False
    return any(isinstance(item, dict) and all(key in item and same(item[key], want) for key, want in wanted.items()) for item in value)


def _in_order(value: object, parts: list[str]) -> bool:
    if not isinstance(value, str):
        return False
    start = 0
    for part in parts:
        found = value.find(part, start)
        if found < 0:
            return False
        start = found + len(part)
    return True


def passes(check: dict, answer: dict) -> bool:
    """Whether `answer` (`{"returned": [...], "observed": {...}}`) passes `check`."""
    op, value = check["op"], value_at(answer, check["path"])
    if op == "absent":
        return value is ABSENT
    if value is ABSENT:
        return False
    expected = check.get("value")
    if op == "equals":
        return same(value, expected)
    if op == "differs":
        return not same(value, expected)
    if op in ("same_as", "differs_from"):
        other = value_at(answer, check["other"])
        return other is not ABSENT and same(value, other) == (op == "same_as")
    if op == "contains":
        return holds(value, expected)
    if op == "lacks":
        return isinstance(value, str | list) and not holds(value, expected)
    if op in ("starts_with", "ends_with"):
        return _edge(value, expected, op == "starts_with")
    if op == "matches":
        return isinstance(value, str) and re.fullmatch(expected, value) is not None
    if op == "length":
        return isinstance(value, list | dict | str) and len(value) == expected
    if op == "keys":
        return isinstance(value, dict) and sorted(value) == expected
    if op == "count_containing":
        return isinstance(value, list) and sum(all(holds(element, item) for item in expected) for element in value) == check["count"]
    if op == "each_lacks":
        return isinstance(value, list) and not any(holds(element, item) for element in value for item in expected)
    if op == "has_item":
        return _has_item(value, check, answer)
    if op == "in_order":
        return _in_order(value, expected)
    raise ValueError(f"unknown check op {op!r}")


def _shown(entry: object) -> str:
    if isinstance(entry, dict) and isinstance(entry.get("raised"), dict):
        raised = entry["raised"]
        return f"raised {raised.get('type')}: {raised.get('message')}"
    if isinstance(entry, dict) and "returned" in entry:
        return f"returned {entry['returned']!r}"
    return f"{entry!r}"


def _entry_failure(case_id: str, index: int, expect: str, entry: object) -> str | None:
    raised = entry.get("raised") if isinstance(entry, dict) else None
    if expect == "returned":
        if isinstance(entry, dict) and "returned" in entry:
            return None
        return f"{case_id}: call {index}: expected returned, got {_shown(entry)}"
    wanted = expect.removeprefix("raised:")
    if isinstance(raised, dict) and raised.get("type") == wanted:
        return None
    return f"{case_id}: call {index}: expected {expect}, got {_shown(entry)}"


def _shown_path(path: list) -> str:
    return ".".join(str(step) for step in path)


def case_failures(case: dict, answer: dict) -> list[str]:
    """Every way `answer` misses `case`'s `expect` and `checks`, one line each starting `<id>: `."""
    case_id = case["id"]
    raised = answer.get("raised")
    if raised is not None:
        return [f"{case_id}: setup failed: {raised.get('type')}: {raised.get('message')}"]
    entries = answer.get("returned")
    if not isinstance(entries, list):
        return [f"{case_id}: returned {entries!r}, not a list of calls"]
    failures = []
    if len(entries) != len(case["expect"]):
        failures.append(f"{case_id}: {len(entries)} calls answered, expected {len(case['expect'])}")
    for index, (expect, entry) in enumerate(zip(case["expect"], entries, strict=False)):
        failure = _entry_failure(case_id, index, expect, entry)
        if failure:
            failures.append(failure)
    body = {"returned": entries, "observed": answer.get("observed") or {}}
    for number, check in enumerate(case["checks"]):
        if not passes(check, body):
            got = value_at(body, check["path"])
            shown = "nothing" if got is ABSENT else repr(got)
            failures.append(f"{case_id}: check {number} ({check['op']} at {_shown_path(check['path'])}): got {shown}")
    return failures


def steps_failures(value: dict) -> list[str]:
    """Every check of `STEPS_CASES` the driver's answer `value` (`{"cases": [...]}`, raw or masked) fails; empty when it passed.

    Each line starts with the id of the case it is about. Answers for other ids, or in another order, give one line
    naming the first difference and nothing else.
    """
    answers = value["cases"]
    asked = [case["id"] for case in STEPS_CASES]
    got = [answer.get("id") for answer in answers]
    if got != asked:
        index = next((i for i, (a, b) in enumerate(zip(got, asked, strict=False)) if a != b), min(len(got), len(asked)))
        if index < len(got):
            expected = asked[index] if index < len(asked) else "no case"
            return [f"{got[index]}: answered at position {index}, where {expected} was asked"]
        return [f"{asked[index]}: not answered"]
    failures = []
    for case, answer in zip(STEPS_CASES, answers, strict=True):
        failures += case_failures(case, answer)
    return failures
