"""Use case: show one attempt's artifacts, or follow its stdout."""
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import LogsRefused, LogsShown, ShowLogs
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError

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
RECORD_ERROR = ValueError("1 validation error for Run")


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
])
def test_logs(given, when, then):
    reader = FakeLogsReader(*given.get("trees", [TREE]), raises=given.get("raises"))
    files = FakeAttemptFiles(given.get("texts"), given.get("logs"), given.get("steps", STEPS))
    folders = given.get("folders") or FakeRepoFolders({}, {REPO})
    result = controller(logs_reader=reader, attempt_files=files, folders=folders).logs(when)
    assert result == then


def test_an_error_the_controller_does_not_handle_propagates():
    reader = FakeLogsReader(raises=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller(logs_reader=reader, folders=FakeRepoFolders({}, {REPO})).logs(_show())
