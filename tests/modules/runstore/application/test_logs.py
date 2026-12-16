"""Use case: show one attempt's artifacts, or follow its stdout."""
import shutil
import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    Wired,
    controller,
    drop_rows,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.modules.runstore.contract import (
    LogsBroken,
    LogsFollowing,
    LogsRefused,
    LogsResult,
    LogsShown,
    PhaseEntry,
    ShowLogs,
)
from unlit.modules.runstore.domain.run_summary import RunStatus

RUN, STORY, CARD = "run-a", "story-1", "card-1"
RUN_DIR = UNLIT / "runs" / RUN / CARD
EXIT_CODES = {"started": None, "ok": 0}
NAMES = {"prompt": "prompt.txt", "result": "result.json", "stdout": "stdout.log"}
DISPATCH = {
    "harness": "claude", "model": "m", "role": "implement", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
}


def ATT(phase: str, n: int) -> Path:
    """The folder of attempt `n` of `phase` of `card-1` of `run-a`, where the store keeps it."""
    return RUN_DIR / f"{phase}.{n}"


STEP1, STEP2 = ATT("verify", 1), ATT("verify", 2)
OUT1, OUT2 = ATT("implement", 1) / "stdout.log", ATT("implement", 2) / "stdout.log"
STEP_OUT1, STEP_OUT2 = STEP1 / "stdout.log", STEP2 / "stdout.log"
COMPLETE = "first line\nsecond líne\n€uro\n"

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"
UNKNOWN_RUN = f"run 'run-a' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"
UNKNOWN_CARD = "card 'card-9' is not in run 'run-a' (`unlit status run-a` lists the cards that are)"
UNKNOWN_PHASE = "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, verify, review"
UNKNOWN_ATTEMPT = "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
STEP_NONE = "phase 'verify' of card 'card-1' has no recorded attempt yet"
STEP_UNKNOWN = "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
NOWHERE = SANDBOX / "gone"


def _bogus_refusal() -> str:
    """Pydantic's message for a run record, `Run`, whose only bad field is the status `bogus`."""
    try:
        create_model("Run", status=(RunStatus, ...)).model_validate({"status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunStatus accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _attempt(phase: str, n: int, status: str, *, stdout: bool = True) -> dict[str, object]:
    folder = ATT(phase, n)
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "dispatch": DISPATCH,
        "prompt_path": str(folder / "prompt.txt"), "result_path": str(folder / "result.json"),
        "stdout_path": str(folder / "stdout.log") if stdout else None,
    }


def _seed(latest: str = "started", verify: str = "started", *, stdout: bool = True) -> RecordedRunSeed:
    """Run `run-a` in `REPO`: story `story-0` holding `card-0`, then story `story-1` holding `card-1`, whose phases are
    `spec` (done, attempt 1 `ok`), `implement` (attempt 1 `gate_failed`, attempt 2 `latest`, with no stdout path when
    `stdout` is false), `verify` (deterministic, status `verify`, no attempt row) and `review` (pending, no attempt)."""
    return RecordedRunSeed(
        RUN,
        stories=(
            {"card_id": "story-0", "title": "Story zero", "level": 0},
            {"card_id": STORY, "title": "Story one", "level": 0},
        ),
        subtasks=(
            ("story-0", {"card_id": "card-0", "branch": "t/card-0", "base_branch": "main"}),
            (STORY, {"card_id": CARD, "branch": "t/card-1", "base_branch": "main"}),
        ),
        phases=(
            (STORY, CARD, PhaseEntry("spec", "agent", "done", None, None, None)),
            (STORY, CARD, PhaseEntry("implement", "agent", "started", None, None, None)),
            (STORY, CARD, PhaseEntry("verify", "deterministic", verify, None, None, None)),
            (STORY, CARD, PhaseEntry("review", "agent", "pending", None, None, None)),
        ),
        attempts=(
            (STORY, CARD, "spec", _attempt("spec", 1, "ok")),
            (STORY, CARD, "implement", _attempt("implement", 1, "gate_failed")),
            (STORY, CARD, "implement", _attempt("implement", 2, latest, stdout=stdout)),
        ),
    )


TREE = _seed()


def _texts(phase: str, n: int, **texts: str) -> dict[Path, str]:
    return {ATT(phase, n) / NAMES[name]: text for name, text in texts.items()}


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _agent(phase: str, n: int, status: str, **texts: str) -> dict[str, object]:
    folder = ATT(phase, n)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": phase, "attempt": n, "status": status,
        "exit_code": EXIT_CODES.get(status, 1), "artifacts": {
            "prompt": _artifact(folder / "prompt.txt", texts.get("prompt")),
            "result": _artifact(folder / "result.json", texts.get("result")),
            "stdout": _artifact(folder / "stdout.log", texts.get("stdout")),
            "stderr": _artifact(None, None),
        },
    }


def _step(n: int, *, stdout: str | None = None, stderr: str | None = None) -> dict[str, object]:
    folder = ATT("verify", n)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": "verify", "attempt": n, "status": None, "exit_code": None,
        "artifacts": {
            "prompt": _artifact(None, None), "result": _artifact(None, None),
            "stdout": _artifact(folder / "stdout.log", stdout), "stderr": _artifact(folder / "stderr.log", stderr),
        },
    }


def _show(**given: object) -> ShowLogs:
    """`logs run-a card-1 --repo-dir REPO`, with `given` replacing any field."""
    fields = {
        "run_id": RUN, "card": CARD, "phase": None, "attempt": None, "follow": False, "since_offset": None, "repo_dir": REPO,
        **given,
    }
    return ShowLogs(**fields)


def _follow(**given: object) -> ShowLogs:
    """`_show(**given)` with `--follow`."""
    return _show(follow=True, **given)


Step = Callable[[], None]


def _idle() -> None:
    return None


def _bogus() -> None:
    rewrite_run(RUN, status="bogus")


def _wired(given: dict[str, object], polls: FakePolls | None = None) -> Wired:
    """The program of one row: the `verify.N` folders of `given["steps"]` made, its texts and logs written, its seed
    recorded, then its `store` step run."""
    for n in given.get("steps", (1, 2)):
        ATT("verify", n).mkdir(parents=True, exist_ok=True)
    seed = given.get("seed", TREE)
    logs = {path: text.encode() for path, text in given.get("texts", {}).items()} | given.get("logs", {})
    program = wired(runs=() if seed is None else (seed,), logs=logs, logs_polls=polls)
    given.get("store", _idle)()
    return program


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
        {"texts": {STEP_OUT2: "out 2"}}, _show(), LogsShown(_agent("implement", 2, "started")),
        id="no-flags-skips-deterministic",
    ),
    pytest.param(
        {"store": newer_store}, _show(since_offset=0, repo_dir=NOWHERE), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-0",
    ),
    pytest.param(
        {"store": newer_store}, _show(since_offset=-5, repo_dir=NOWHERE), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-negative",
    ),
    pytest.param({"seed": None}, _show(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="unknown-run"),
    pytest.param({}, _show(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="unknown-card"),
    pytest.param({}, _show(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="unknown-phase"),
    pytest.param(
        {}, _show(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="unknown-attempt",
    ),
    pytest.param(
        {"store": newer_store}, _show(repo_dir=Path("gone")),
        LogsRefused("RepoDirError", f"--repo-dir 'gone' is not a directory (resolved to {NOWHERE})"),
        id="repo-dir-not-a-folder",
    ),
    pytest.param(
        {"steps": ()}, _show(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="deterministic-nothing-on-disk",
    ),
    pytest.param(
        {}, _show(phase="verify", attempt=7), LogsRefused("UnknownAttemptError", STEP_UNKNOWN), id="deterministic-unknown-attempt",
    ),
    pytest.param({"store": newer_store}, _show(), LogsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param({"store": _bogus}, _show(), LogsRefused("ValidationError", BOGUS_REFUSAL), id="validation"),
    pytest.param({"seed": None}, _follow(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="follow-unknown-run"),
    pytest.param({}, _follow(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="follow-unknown-card"),
    pytest.param({}, _follow(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="follow-unknown-phase"),
    pytest.param(
        {}, _follow(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="follow-unknown-attempt",
    ),
    pytest.param(
        {"steps": ()}, _follow(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="follow-deterministic-none",
    ),
    pytest.param(
        {"seed": _seed(stdout=False)}, _follow(),
        LogsRefused(
            "CliError",
            "attempt 2 of phase 'implement' of card 'card-1' recorded no stdout path, so there is no file to follow",
        ),
        id="follow-no-stdout-path",
    ),
    pytest.param(
        {"store": newer_store}, _follow(since_offset=-1, repo_dir=NOWHERE),
        LogsRefused("CliError", "--since-offset must be 0 or more, got -1"), id="follow-since-offset-negative",
    ),
])
def test_logs(given, when, then, monkeypatch):
    monkeypatch.chdir(SANDBOX)
    result = _wired(given).runstore.logs(when)
    assert result == then


def _append(path: Path, data: bytes) -> Step:
    def act() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("ab") as handle:
            handle.write(data)
    return act


def _put(path: Path, data: bytes) -> Step:
    def act() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return act


def record(seed: RecordedRunSeed) -> Step:
    """A step in which another program over the same data folder holds the run again and records `seed`."""
    def act() -> None:
        wired(runs=(seed,))
    return act


def _status(latest: str) -> Step:
    return record(_seed(latest))


def _both(*acts: Step) -> Step:
    def act() -> None:
        for each in acts:
            each()
    return act


def _gone_step(n: int) -> Step:
    def act() -> None:
        shutil.rmtree(ATT("verify", n))
    return act


def _no_folder() -> None:
    shutil.rmtree(REPO)


def _raise(error: BaseException) -> Step:
    def act() -> None:
        raise error
    return act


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


def _hello(path: Path, offset: int = 0) -> dict[str, object]:
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def _chunk(offset: int, text: str) -> dict[str, object]:
    return {"offset": offset, "text": text}


def _end(status: str) -> dict[str, object]:
    return {"event": "end", "status": status}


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
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("ok"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("ok")]), 1,
        id="ends-on-ok",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("schema_invalid"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("schema_invalid")]), 1,
        id="ends-on-schema_invalid",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("gate_failed"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("gate_failed")]), 1,
        id="ends-on-gate_failed",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("harness_error"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("harness_error")]), 1,
        id="ends-on-harness_error",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("ok"))]},
        _follow(since_offset=6),
        LogsFollowing(_hello(OUT2, 6), [_chunk(6, "last words\n"), _end("ok")]), 1, id="status-before-read",
    ),
    pytest.param(
        {"seed": _seed("gate_failed"), "logs": {OUT2: COMPLETE.encode()}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, COMPLETE), _end("gate_failed")]), 0, id="complete-file-ends-without-waiting",
    ),
    pytest.param(
        {"logs": {OUT2: b"x\n"}, "actions": [_idle, _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "x\n")]), 3, id="started-never-ends-on-poll-bound",
    ),
    pytest.param(
        {"seed": _seed("ok")}, _follow(), LogsFollowing(_hello(OUT2), [_end("ok")]), 0, id="terminal-missing-file-ends",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"caf\xc3"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "�"), _end("ok")]), 0, id="terminal-flushes-partial-utf8",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"done\n"}}, _follow(since_offset=5),
        LogsFollowing(_hello(OUT2, 5), [_end("ok")]), 0, id="since-offset-at-eof",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"done\n"}}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), [_end("ok")]), 0, id="since-offset-past-eof",
    ),
    pytest.param(
        {"seed": _seed(verify="done"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("ok")]), 0, id="deterministic-latest-done",
    ),
    pytest.param(
        {"seed": _seed(verify="failed"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-latest-failed",
    ),
    pytest.param(
        {"seed": _seed(verify="started"), "logs": {STEP_OUT1: b"v\n"}}, _follow(phase="verify", attempt=1),
        LogsFollowing(_hello(STEP_OUT1), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-superseded",
    ),
    pytest.param(
        {"seed": _seed(verify="pending"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-pending",
    ),
    pytest.param(
        {"seed": _seed(verify="started"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-started",
    ),
    pytest.param(
        {"logs": {OUT1: b"one\n"}}, _follow(phase="implement", attempt=1),
        LogsFollowing(_hello(OUT1), [_chunk(0, "one\n"), _end("gate_failed")]), 0, id="followed-older-attempt",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "two\n"), _end("ok")]), 0, id="followed-latest-attempt",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "runs", id=RUN)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownRunError", f"run 'run-a' is not in the projection for {REPO} any more")],
        ),
        1, id="run-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "subtasks", run_id=RUN, card_id=CARD)]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownCardError", "card 'card-1' is not in run 'run-a' any more")]
        ),
        1, id="card-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "phases", run_id=RUN, card_id=CARD, name="implement")]},
        _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownPhaseError", "card 'card-1' has no phase 'implement' any more")]
        ),
        1, id="phase-gone",
    ),
    pytest.param(
        {
            "logs": {OUT2: b"first\n"},
            "actions": [partial(drop_rows, "attempts", run_id=RUN, card_id=CARD, phase="implement", n=2)],
        },
        _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 2 any more")],
        ),
        1, id="attempt-gone",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"first\n"}, "actions": [_gone_step(2)]}, _follow(phase="verify"),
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
            [_chunk(0, "first\n"), LogsBroken("RepoDirError", f"--repo-dir '{REPO}' is not a directory (resolved to {REPO})")],
        ),
        1, id="repo-dir-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_raise(KeyboardInterrupt())]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
])
def test_logs_follows(given, when, then, waits):
    polls = FakePolls(*given.get("actions", ()))
    result = _wired(given, polls).runstore.logs(when)
    assert (_drained(result), polls.waits) == (then, waits)


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().logs(_show())
