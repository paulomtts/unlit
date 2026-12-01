"""The `board_down_comments` scenario: `am`'s milestone board run while `brd comment` is down, then run twice more.

Re-expresses `tests/e2e/test_board_comments.py` of the pinned `am`. `BrdShim` puts a `brd` first on the sandbox's
`PATH` that fails every `brd comment ...` call while a flag file exists and hands every other call to the real `brd`.
The switch is a file, not a variable, because only the stand-in's `FAKE_CLAUDE_*` variables reach `am`. The three runs
go one after another, so the case is recorded plainly.
"""

import re
import shlex
import shutil
from collections.abc import Mapping
from pathlib import Path

from tests.scenario.drive import (
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    git_state,
    launches_by_card,
    milestone_args,
    printed,
    run_am,
)
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import branch_of, build_board

BRD_DOWN_FLAG = "brd-down"
"""The flag file, in the sandbox's base folder, whose presence makes the shim fail `brd comment ...`."""

SHIM_MESSAGE = "brd shim: the board is down for comments"
"""What the shim prints to stderr when it fails a call."""

SHIM_SCRIPT = """#!/bin/sh
if [ -e {flag} ] && [ "$1" = "comment" ]; then
    echo {message} >&2
    exit 1
fi
exec {real} "$@"
"""
"""The shim: exit 1 with stderr only on `brd comment ...` while the flag exists (what `am`'s `board._run` turns into
`BoardError`, comments l. 57-63); otherwise `exec` the real `brd` with the same arguments and stdin."""

COMMENT_ATTEMPTS = 3
"""How many times `am` tries to post one comment (pin `store/outbox.py` l. 11)."""

COMMENT_CAP = 1500
"""The most characters one outcome comment holds (pin `comments.py` l. 32)."""

KEY_LINE = "am-key: "
"""How every outcome comment's last line starts."""

WARNING_START = "board comment "
"""How every comment warning in a payload's `warnings` starts."""

WARNING = re.compile(
    rf"board comment (?P<key>\S+) on card (?P<card>\S+) not posted \(attempt 1 of {COMMENT_ATTEMPTS}\), will retry: (?P<error>.*)",
    re.DOTALL,
)
"""A first failed post's warning (pin `comments.py` l. 407-416)."""

ORDER = ("a1", "a2", "b1", "c1")
"""The milestone board's subtasks in census order."""

STORIES = ("A", "B", "C")
"""The milestone board's stories."""


class BrdShim:
    """A `brd` first on the sandbox's `PATH` that fails only `brd comment ...` while it is down; up when made.

    The real `brd` is found on the sandbox's `PATH` before the shim is written and its absolute path is baked in, so the
    shim never calls itself. No real `brd` there, or only a shim already written, raises `RecordingError` naming `brd`.
    """

    def __init__(self, sandbox: Sandbox) -> None:
        self.path = sandbox.bin_dir / "brd"
        self.flag = sandbox.base / BRD_DOWN_FLAG
        real = shutil.which("brd", path=sandbox.env.get("PATH", ""))
        if real is None or Path(real).resolve() == self.path.resolve():
            raise RecordingError("no real brd on the sandbox's PATH to put the brd shim in front of")
        script = SHIM_SCRIPT.format(flag=shlex.quote(str(self.flag)), message=shlex.quote(SHIM_MESSAGE), real=shlex.quote(real))
        self.path.write_text(script, encoding="utf-8")
        self.path.chmod(0o755)

    def down(self) -> None:
        """Fail every `brd comment ...` call from now on."""
        self.flag.touch()

    def up(self) -> None:
        """Pass every call to the real `brd` again; already up is fine."""
        self.flag.unlink(missing_ok=True)


def comment_warnings(entry: dict) -> list[str]:
    """The comment warnings of a command entry's `data.warnings`, in order."""
    return [item for item in data_of(entry).get("warnings") or [] if isinstance(item, str) and item.startswith(WARNING_START)]


def key_of(body: str) -> str | None:
    """A comment's `am-key`, read off its last line; None when the last line is not one."""
    lines = body.rstrip().splitlines()
    return lines[-1].removeprefix(KEY_LINE) if lines and lines[-1].startswith(KEY_LINE) else None


def comments_of(board: list[dict], card: str) -> list[dict]:
    """The comments of `card` in a `board_state`, oldest first; `[]` for a card it does not hold."""
    return next((found["comments"] for found in board if found["id"] == card), [])


def run_end_prefix(run_id: str | None, milestone: str) -> str:
    """The start of run `run_id`'s run-end key on the milestone, `<run>/<milestone>/run-end:`, its token after it."""
    return f"{run_id}/{milestone}/run-end:"


def _scoped(key: str | None, prefix: str) -> bool:
    return key is not None and key.startswith(prefix) and len(key) > len(prefix)


def shape_problem(
    comment: dict, run_id: str | None, *, key: str | None = None, prefix: str | None = None, branch: str | None = None
) -> str | None:
    """What is wrong with one outcome comment of run `run_id`, or None: not by `am`, a first line other than
    `am · done · run <run_id>`, a key other than `key`, a key not `prefix` and a non-empty token, no line
    `branch: <branch>`, or more than `COMMENT_CAP` characters (comments l. 160-185)."""
    body = comment.get("body") or ""
    lines = body.rstrip().splitlines()
    found = key_of(body)
    if comment.get("author") != "am":
        return f"author {comment.get('author')!r}, expected am"
    if not lines or lines[0] != f"am · done · run {run_id}":
        return f"first line {lines[:1]}, expected 'am · done · run {run_id}'"
    if key is not None and found != key:
        return f"key {found!r}, expected {key!r}"
    if prefix is not None and not _scoped(found, prefix):
        return f"key {found!r}, expected {prefix!r} and a token"
    if branch is not None and f"branch: {branch}" not in lines:
        return f"no line 'branch: {branch}'"
    if len(body) > COMMENT_CAP:
        return f"{len(body)} characters, expected at most {COMMENT_CAP}"
    return None


def _parsed(entry: dict) -> list[dict]:
    return [found.groupdict() for found in map(WARNING.fullmatch, comment_warnings(entry)) if found is not None]


def _run_end_key(entry: dict, milestone: str, run_id: str | None) -> str | None:
    ends = [item["key"] for item in _parsed(entry) if item["card"] == milestone and _scoped(item["key"], run_end_prefix(run_id, milestone))]
    return ends[0] if len(ends) == 1 else None


def _warning_failures(entry: dict, cards: Mapping[str, str], run_id: str | None) -> list[str]:
    warnings, parsed = comment_warnings(entry), _parsed(entry)
    failures = []
    if len(warnings) != len(ORDER) + 1:
        failures.append(f"run 1 warnings: {len(warnings)} comment warnings, expected {len(ORDER) + 1}: {warnings}")
    for name in ORDER:
        named = [item for item in parsed if item["key"] == f"{run_id}/{cards[name]}/done" and item["card"] == cards[name]]
        if len(named) != 1:
            failures.append(f"run 1 warnings: {name}'s done key named {len(named)} times at attempt 1, expected once")
    milestone = cards["milestone"]
    ends = [item for item in parsed if item["card"] == milestone and _scoped(item["key"], run_end_prefix(run_id, milestone))]
    if len(ends) != 1:
        failures.append(f"run 1 warnings: the run-end key named {len(ends)} times at attempt 1, expected once with a token")
    unmessaged = [item for item in warnings if SHIM_MESSAGE not in item]
    if unmessaged:
        failures.append(f"run 1 warnings: {unmessaged} without the shim's message")
    return failures


def _after_second_failures(value: dict, r1: str | None, r2: str | None, end_key: str | None) -> list[str]:
    cards = value["cards"]
    after = value["observed"]["after_second"]
    branches = value["git"]["after"]["branches"]
    failures = []
    for name in ORDER:
        found = comments_of(after, cards[name])
        branch = branch_of(branches, cards[name]) or "(no branch in git)"
        problem = (
            f"{len(found)} comments, expected 1"
            if len(found) != 1
            else shape_problem(found[0], r1, key=f"{r1}/{cards[name]}/done", branch=branch)
        )
        if problem:
            failures.append(f"after run 2: {name}'s done comment: {problem}")
    commented = [name for name in STORIES if comments_of(after, cards[name])]
    if commented:
        failures.append(f"after run 2: stories {commented} have comments, expected none")
    milestone = cards["milestone"]
    ends = comments_of(after, milestone)
    problem = (
        f"{len(ends)} comments, expected 2"
        if len(ends) != 2
        else shape_problem(ends[0], r1, key=end_key, prefix=run_end_prefix(r1, milestone))
        or shape_problem(ends[1], r2, prefix=run_end_prefix(r2, milestone))
    )
    if problem:
        failures.append(f"after run 2: the milestone: {problem}")
    return failures


def _third_end_failures(value: dict, r3: str | None) -> list[str]:
    milestone = value["cards"]["milestone"]
    final, earlier = comments_of(value["board"]["after"], milestone), comments_of(value["observed"]["after_second"], milestone)
    if len(final) != 3:
        problem = f"{len(final)} comments, expected 3"
    elif final[:2] != earlier:
        problem = "its first two comments changed"
    else:
        problem = shape_problem(final[2], r3, prefix=run_end_prefix(r3, milestone))
    return [f"run 3: the milestone: {problem}"] if problem else []


def board_down_comments_failures(value: dict) -> list[str]:
    """Every check of `board_down_comments` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second, third = value["commands"]
    down, relaunch, again = data_of(first), data_of(second), data_of(third)
    r1, r2, r3 = down.get("run_id"), relaunch.get("run_id"), again.get("run_id")
    observed, board_after = value["observed"], value["board"]["after"]
    failures = []
    if not answered_ok(first) or down.get("done") is not True or "escalated" in down or down.get("completed") != [cards[n] for n in ORDER]:
        failures.append(f"run 1: {printed(first)}, expected exit 0, done, not escalated, a1, a2, b1, c1 completed")
    final = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    if final != "done":
        failures.append(f"run 1 status: {final!r}, expected done")
    failures += _warning_failures(first, cards, r1)
    unsettled = [card["id"] for card in observed["between"] if card["status"] != "done" or card["comments"]]
    if unsettled:
        failures.append(f"between: {unsettled} not done or commented, expected every card done and none commented")
    relaunched = (relaunch.get("done"), relaunch.get("completed"))
    if not answered_ok(second) or relaunched != (True, []) or r2 == r1 or comment_warnings(second):
        failures.append(f"run 2: {printed(second)}, expected exit 0, done, nothing completed, a new run id, no comment warning")
    failures += _after_second_failures(value, r1, r2, _run_end_key(first, cards["milestone"], r1))
    if not answered_ok(third) or again.get("done") is not True or comment_warnings(third):
        failures.append(f"run 3: {printed(third)}, expected exit 0, done, no comment warning")
    changed = [
        name for name in (*ORDER, *STORIES) if comments_of(board_after, cards[name]) != comments_of(observed["after_second"], cards[name])
    ]
    if changed:
        failures.append(f"run 3: comments of {changed} changed, expected nothing posted twice")
    failures += _third_end_failures(value, r3)
    keys = [key_of(comment["body"]) for card in board_after for comment in card["comments"]]
    repeated = sorted({key for key in keys if key is not None and keys.count(key) > 1})
    if repeated:
        failures.append(f"keys: {repeated} on more than one comment, expected every am-key once")
    return failures


def board_down_comments(sandbox: Sandbox, pin: Pin) -> dict:
    """Run `am`'s milestone board with `brd comment` down, read the board, then run the same command twice more,
    reading the board after the second; return the body."""
    cards = build_board(sandbox)
    shim = BrdShim(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    args = milestone_args(sandbox, cards["milestone"])
    shim.down()
    try:
        first = run_am(sandbox, pin, *args)
    finally:
        shim.up()
    between = board_state(sandbox)
    second = run_am(sandbox, pin, *args)
    after_second = board_state(sandbox)
    third = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(entry) for entry in (first, second, third)]
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, second, third],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, run_ids),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)],
            "between": between,
            "after_second": after_second,
        },
    }
    return checked(body, board_down_comments_failures)


CASES = (
    MilestoneCase(
        "board_down_comments",
        runs="am run --milestone with brd comment down; the shim up; the same command twice more",
        leaves="done with one warning per unposted key; the relaunch posts each once; the third posts only its own run-end",
        scenario=board_down_comments,
        check=board_down_comments_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
