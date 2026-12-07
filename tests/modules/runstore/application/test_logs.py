"""Use case: show one attempt's artifacts, or follow its stdout."""
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsResult, LogsShown, ShowLogs
from unlit.modules.runstore.domain.errors import CliError, RefusedValueError, StoreBusyError, StoreSchemaError

RUN, STORY, CARD = "run-a", "story-1", "card-1"
REPO = Path("/w/repo")
EXIT_CODES = {"started": None, "ok": 0}
NAMES = {"prompt": "prompt.txt", "result": "result.json", "stdout": "stdout.log"}
STEP1, STEP2 = Path("/d/runs/run-a/card-1/verify.1"), Path("/d/runs/run-a/card-1/verify.2")
STEPS = {(RUN, CARD, "verify"): {1: STEP1, 2: STEP2}}

ASKS_NOTHING = FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))
NOT_A_FOLDER = FakeRepoFolders({Path("gone"): Path("/w/gone")}, set())
NEVER_READ = AssertionError("the run database was read")

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"
UNKNOWN_RUN = "run 'run-a' is not in the projection for /w/repo (`unlit runs` lists the ones that are)"
UNKNOWN_CARD = "card 'card-9' is not in run 'run-a' (`unlit status run-a` lists the cards that are)"
UNKNOWN_PHASE = "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, verify, review"
UNKNOWN_ATTEMPT = "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
STEP_NONE = "phase 'verify' of card 'card-1' has no recorded attempt yet"
STEP_UNKNOWN = "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
RECORD_ERROR = RefusedValueError("ValueError", "1 validation error for Run")


def _attempt(phase: str, n: int, status: str, *, stdout: bool = True) -> dict[str, object]:
    folder = Path(f"/runs/{phase}.{n}")
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "prompt_path": folder / "prompt.txt",
        "result_path": folder / "result.json", "stdout_path": folder / "stdout.log" if stdout else None,
    }


def _phase(name: str, status: str, *attempts: dict[str, object], kind: str = "agent") -> dict[str, object]:
    return {"name": name, "kind": kind, "status": status, "attempts": list(attempts)}


def _tree(*phases: dict[str, object]) -> dict[str, object]:
    """Run `run-a`: story `story-0` holding `card-0`, then story `story-1` holding `card-1` with `phases`."""
    return {"id": RUN, "stories": [
        {"card_id": "story-0", "subtasks": [{"card_id": "card-0", "phases": []}]},
        {"card_id": STORY, "subtasks": [{"card_id": CARD, "phases": list(phases)}]},
    ]}


SPEC = _phase("spec", "done", _attempt("spec", 1, "ok"))
REVIEW = _phase("review", "pending")


def _tree_with(latest: str = "started", verify: str = "started", *, stdout: bool = True) -> dict[str, object]:
    """`spec` (done), `implement` (attempt 1 `gate_failed`, attempt 2 `latest`), `verify` (deterministic, `verify`
    status, no attempt row) and `review` (pending, no attempt)."""
    implement = _phase(
        "implement", "started", _attempt("implement", 1, "gate_failed"), _attempt("implement", 2, latest, stdout=stdout),
    )
    return _tree(SPEC, implement, _phase("verify", verify, kind="deterministic"), REVIEW)


TREE = _tree_with()


def _texts(phase: str, n: int, **texts: str) -> dict[Path, str]:
    return {Path(f"/runs/{phase}.{n}") / NAMES[name]: text for name, text in texts.items()}


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _agent(phase: str, n: int, status: str, *, stdout_path: bool = True, **texts: str) -> dict[str, object]:
    attempt = _attempt(phase, n, status, stdout=stdout_path)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": phase, "attempt": n, "status": status,
        "exit_code": attempt["exit_code"], "artifacts": {
            "prompt": _artifact(attempt["prompt_path"], texts.get("prompt")),
            "result": _artifact(attempt["result_path"], texts.get("result")),
            "stdout": _artifact(attempt["stdout_path"], texts.get("stdout")),
            "stderr": _artifact(None, None),
        },
    }


def _step(n: int, *, stdout: str | None = None, stderr: str | None = None) -> dict[str, object]:
    folder = {1: STEP1, 2: STEP2}[n]
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": "verify", "attempt": n, "status": None, "exit_code": None,
        "artifacts": {
            "prompt": _artifact(None, None), "result": _artifact(None, None),
            "stdout": _artifact(folder / "stdout.log", stdout), "stderr": _artifact(folder / "stderr.log", stderr),
        },
    }


def _show(**given: object) -> ShowLogs:
    """`logs run-a card-1 --repo-dir /w/repo`, with `given` replacing any field."""
    fields = {
        "run_id": RUN, "card": CARD, "phase": None, "attempt": None, "follow": False, "since_offset": None, "repo_dir": REPO,
        **given,
    }
    return ShowLogs(**fields)


def _follow(**given: object) -> ShowLogs:
    """`_show(**given)` with `--follow`."""
    return _show(follow=True, **given)


OUT1, OUT2 = Path("/runs/implement.1/stdout.log"), Path("/runs/implement.2/stdout.log")
STEP_OUT1, STEP_OUT2 = STEP1 / "stdout.log", STEP2 / "stdout.log"
NO_CARD = {"id": RUN, "stories": [{"card_id": "story-0", "subtasks": [{"card_id": "card-0", "phases": []}]}]}
ONLY_ATTEMPT_1 = _tree(SPEC, _phase("implement", "started", _attempt("implement", 1, "gate_failed")))
COMPLETE = "first line\nsecond líne\n€uro\n"


@dataclass
class _World:
    """The fakes one row drives; a poll's action or a read's hook may change them."""

    reader: FakeLogsReader
    files: FakeAttemptFiles
    folders: FakeRepoFolders
    polls: FakePolls


Act = Callable[[_World], None]


def _idle(world: _World) -> None:
    return None


def _append(path: Path, data: bytes) -> Act:
    def act(world: _World) -> None:
        world.files.logs[path] = world.files.logs.get(path, b"") + data
    return act


def _put(path: Path, data: bytes) -> Act:
    def act(world: _World) -> None:
        world.files.logs[path] = data
    return act


def _trees(*trees: dict[str, object] | None) -> Act:
    def act(world: _World) -> None:
        world.reader.trees = list(trees)
    return act


def _steps(found: dict[int, Path]) -> Act:
    def act(world: _World) -> None:
        world.files.steps = {(RUN, CARD, "verify"): found}
    return act


def _no_folder(world: _World) -> None:
    world.folders.real = set()


def _raise(error: BaseException) -> Act:
    def act(world: _World) -> None:
        raise error
    return act


def _both(*acts: Act) -> Act:
    def act(world: _World) -> None:
        for each in acts:
            each(world)
    return act


def _on_read(number: int, act: Act) -> Callable[[_World, int], None]:
    def hook(world: _World, count: int) -> None:
        if count == number:
            act(world)
    return hook


def _hello(path: Path, offset: int = 0) -> dict[str, object]:
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def _chunk(offset: int, text: str) -> dict[str, object]:
    return {"offset": offset, "text": text}


def _end(status: str) -> dict[str, object]:
    return {"event": "end", "status": status}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2", stdout="o2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2", stdout="o2")), id="latest",
    ),
    pytest.param(
        {"texts": _texts("implement", 1, prompt="p1", result="{not json", stdout="o1")}, _show(phase="implement", attempt=1),
        LogsShown(_agent("implement", 1, "gate_failed", prompt="p1", result="{not json", stdout="o1")), id="earlier-attempt",
    ),
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2")), id="stdout-never-written",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2", STEP2 / "stderr.log": "err 2"}}, _show(phase="verify"),
        LogsShown(_step(2, stdout="out 2", stderr="err 2")), id="deterministic-highest",
    ),
    pytest.param(
        {"texts": {STEP1 / "stdout.log": "out 1", STEP1 / "stderr.log": "err 1"}}, _show(phase="verify", attempt=1),
        LogsShown(_step(1, stdout="out 1", stderr="err 1")), id="deterministic-earlier",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2"}}, _show(phase="verify"), LogsShown(_step(2, stdout="out 2")),
        id="deterministic-missing-stderr",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2"}}, _show(), LogsShown(_agent("implement", 2, "started")),
        id="no-flags-skips-deterministic",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _show(since_offset=0), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-0",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _show(since_offset=-5), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-negative",
    ),
    pytest.param({"trees": []}, _show(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="unknown-run"),
    pytest.param({}, _show(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="unknown-card"),
    pytest.param({}, _show(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="unknown-phase"),
    pytest.param(
        {}, _show(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="unknown-attempt",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": NOT_A_FOLDER}, _show(repo_dir=Path("gone")),
        LogsRefused("RepoDirError", "--repo-dir 'gone' is not a directory (resolved to /w/gone)"), id="repo-dir-not-a-folder",
    ),
    pytest.param(
        {"steps": {}}, _show(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="deterministic-nothing-on-disk",
    ),
    pytest.param(
        {}, _show(phase="verify", attempt=7), LogsRefused("UnknownAttemptError", STEP_UNKNOWN), id="deterministic-unknown-attempt",
    ),
    pytest.param({"raises": SCHEMA_ERROR}, _show(), LogsRefused("StoreSchemaError", str(SCHEMA_ERROR)), id="store-schema"),
    pytest.param({"raises": BUSY_ERROR}, _show(), LogsRefused("StoreBusyError", str(BUSY_ERROR)), id="store-busy"),
    pytest.param({"raises": RECORD_ERROR}, _show(), LogsRefused("ValueError", str(RECORD_ERROR)), id="validation"),
    pytest.param({"trees": []}, _follow(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="follow-unknown-run"),
    pytest.param({}, _follow(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="follow-unknown-card"),
    pytest.param({}, _follow(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="follow-unknown-phase"),
    pytest.param(
        {}, _follow(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="follow-unknown-attempt",
    ),
    pytest.param(
        {"steps": {}}, _follow(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="follow-deterministic-none",
    ),
    pytest.param(
        {"trees": [_tree_with(stdout=False)]}, _follow(),
        LogsRefused(
            "CliError",
            "attempt 2 of phase 'implement' of card 'card-1' recorded no stdout path, so there is no file to follow",
        ),
        id="follow-no-stdout-path",
    ),
    pytest.param(
        {"raises": NEVER_READ, "folders": ASKS_NOTHING}, _follow(since_offset=-1),
        LogsRefused("CliError", "--since-offset must be 0 or more, got -1"), id="follow-since-offset-negative",
    ),
])
def test_logs(given, when, then):
    reader = FakeLogsReader(*given.get("trees", [TREE]), raises=given.get("raises"))
    files = FakeAttemptFiles(given.get("texts"), given.get("logs"), given.get("steps", STEPS))
    folders = given.get("folders") or FakeRepoFolders({}, {REPO})
    result = controller(logs_reader=reader, attempt_files=files, folders=folders).logs(when)
    assert result == then


def _drained(result: LogsResult) -> LogsResult:
    """`result` as it is, or for `LogsFollowing` the same with its lines drained into a list; a `KeyboardInterrupt`
    raised while draining ends the list with the text `"KeyboardInterrupt"`."""
    if not isinstance(result, LogsFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    return LogsFollowing(result.hello, lines)


def _unhooked(world: _World, count: int) -> None:
    return None


def _world(given: dict[str, object]) -> _World:
    """The fakes of one `--follow` row: the poll actions and the read hook, if any, run against the world itself."""
    reader = FakeLogsReader(*given.get("trees", [TREE]))
    files = FakeAttemptFiles(given.get("texts"), given.get("logs"), given.get("steps", STEPS))
    world = _World(reader, files, FakeRepoFolders({}, {REPO}), FakePolls())
    files.after_read = partial(given.get("after_read", _unhooked), world)
    world.polls.actions = [partial(action, world) for action in given.get("actions", ())]
    return world


@pytest.mark.parametrize("given, when, then, waits", [
    pytest.param(
        {"logs": {OUT2: b"line one\nline two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "line one\nline two\n")]), 1, id="hello-and-backlog",
    ),
    pytest.param(
        {"logs": {OUT2: b"caf\xc3"}, "actions": [_append(OUT2, b"\xa9 ok\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "é ok\n")]), 3, id="multibyte-not-split",
    ),
    pytest.param(
        {"logs": {OUT2: b"stdout of implement.2\n"}}, _follow(since_offset=10),
        LogsFollowing(_hello(OUT2, 10), [_chunk(10, "implement.2\n")]), 1, id="since-offset-resumes",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_append(OUT2, b"more\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "more\n")]), 3, id="picks-up-appended",
    ),
    pytest.param(
        {"actions": [_put(OUT2, b"late\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "late\n")]), 3, id="waits-for-missing-file",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"verify 2\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "verify 2\n")]), 1, id="deterministic-follows-stdout-log",
    ),
    pytest.param(
        {"logs": {OUT2: b"short\n"}, "actions": [_idle]}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), []), 2, id="since-offset-beyond-end-waits",
    ),
    pytest.param(
        {"logs": {OUT2: b"0123456789"}, "actions": [_put(OUT2, b"012"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "0123456789")]), 3, id="truncated-emits-nothing-new",
    ),
    pytest.param(
        {"logs": {OUT2: b"ok\xff\n"}, "actions": [_append(OUT2, b"next\n")]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "ok�\n"), _chunk(4, "next\n")]), 2, id="invalid-bytes-keep-offsets",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("ok")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("ok")]), 1,
        id="ends-on-ok",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("schema_invalid")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("schema_invalid")]), 1,
        id="ends-on-schema_invalid",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("gate_failed")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("gate_failed")]), 1,
        id="ends-on-gate_failed",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _trees(_tree_with("harness_error")))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("harness_error")]), 1,
        id="ends-on-harness_error",
    ),
    pytest.param(
        {
            "logs": {OUT2: b"first\n"}, "actions": [_idle],
            "after_read": _on_read(1, _both(_append(OUT2, b"last words\n"), _trees(_tree_with("ok")))),
        },
        _follow(since_offset=6),
        LogsFollowing(_hello(OUT2, 6), [_chunk(6, "last words\n"), _end("ok")]), 1, id="status-before-read",
    ),
    pytest.param(
        {"trees": [_tree_with("gate_failed")], "logs": {OUT2: COMPLETE.encode()}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, COMPLETE), _end("gate_failed")]), 0, id="complete-file-ends-without-waiting",
    ),
    pytest.param(
        {"logs": {OUT2: b"x\n"}, "actions": [_idle, _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "x\n")]), 3, id="started-never-ends-on-poll-bound",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")]}, _follow(), LogsFollowing(_hello(OUT2), [_end("ok")]), 0, id="terminal-missing-file-ends",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"caf\xc3"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "�"), _end("ok")]), 0, id="terminal-flushes-partial-utf8",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"done\n"}}, _follow(since_offset=5),
        LogsFollowing(_hello(OUT2, 5), [_end("ok")]), 0, id="since-offset-at-eof",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"done\n"}}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), [_end("ok")]), 0, id="since-offset-past-eof",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="done")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("ok")]), 0, id="deterministic-latest-done",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="failed")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-latest-failed",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="started")], "logs": {STEP_OUT1: b"v\n"}}, _follow(phase="verify", attempt=1),
        LogsFollowing(_hello(STEP_OUT1), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-superseded",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="pending")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-pending",
    ),
    pytest.param(
        {"trees": [_tree_with(verify="started")], "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-started",
    ),
    pytest.param(
        {"logs": {OUT1: b"one\n"}}, _follow(phase="implement", attempt=1),
        LogsFollowing(_hello(OUT1), [_chunk(0, "one\n"), _end("gate_failed")]), 0, id="followed-older-attempt",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "two\n"), _end("ok")]), 0, id="followed-latest-attempt",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(None)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownRunError", "run 'run-a' is not in the projection for /w/repo any more")],
        ),
        1, id="run-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(NO_CARD)]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownCardError", "card 'card-1' is not in run 'run-a' any more")]
        ),
        1, id="card-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(_tree(SPEC))]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownPhaseError", "card 'card-1' has no phase 'implement' any more")]
        ),
        1, id="phase-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_trees(ONLY_ATTEMPT_1)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 2 any more")],
        ),
        1, id="attempt-gone",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"first\n"}, "actions": [_steps({1: STEP1})]}, _follow(phase="verify"),
        LogsFollowing(
            _hello(STEP_OUT2),
            [
                _chunk(0, "first\n"),
                LogsBroken("UnknownAttemptError", "phase 'verify' of card 'card-1' has no attempt 2 any more; recorded attempts: 1"),
            ],
        ),
        1, id="step-folder-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_no_folder]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("RepoDirError", "--repo-dir '/w/repo' is not a directory (resolved to /w/repo)")],
        ),
        1, id="repo-dir-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_idle], "after_read": _on_read(2, _raise(CliError("the log went away")))},
        _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), LogsBroken("CliError", "the log went away")]), 1, id="read-raises",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_raise(KeyboardInterrupt())]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
    pytest.param(
        {"trees": [_tree_with("ok")], "logs": {OUT2: b"first\n"}, "after_read": _on_read(2, _raise(KeyboardInterrupt()))},
        _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 0, id="ctrl-c-during-drain",
    ),
])
def test_logs_follows(given, when, then, waits):
    world = _world(given)
    result = controller(
        logs_reader=world.reader, attempt_files=world.files, folders=world.folders, polls=world.polls
    ).logs(when)
    assert (_drained(result), world.polls.waits) == (then, waits)


def test_an_error_the_controller_does_not_handle_propagates():
    reader = FakeLogsReader(raises=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller(logs_reader=reader, folders=FakeRepoFolders({}, {REPO})).logs(_show())
