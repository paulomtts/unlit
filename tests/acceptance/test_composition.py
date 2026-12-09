import json
import os
import re
import shlex
import subprocess
import sys
import textwrap
import threading
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.board_module_runs_board import BoardModuleRunsBoard
from unlit.bootstrap.settings import Settings
from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps

HANG_GUARD = 30.0
"""How long a test waits on a thread, a pipe or a child before it calls the test broken; never compared with a
duration."""

_APP = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    """
)

_LOCK_PROBE = _APP + textwrap.dedent(
    """
    from unlit.modules.harness.contract import HoldProjectLock, LockHeld
    result = app.harness.hold_project_lock(HoldProjectLock(Path(sys.argv[2]), "git", 0))
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    print(type(result).__name__, flush=True)
    """
)

_BOARD_LOCK_PROBE = _APP + textwrap.dedent(
    """
    from unlit.modules.harness.contract import HoldProjectLock, LockHeld
    result = app.harness.hold_project_lock(HoldProjectLock(Path(sys.argv[2]), "board", 0))
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    print(type(result).__name__, flush=True)
    """
)

_WORKTREE = _APP + textwrap.dedent(
    """
    from unlit.modules.workflow.contract import EnsureWorktree
    answer = app.workflow.ensure_worktree(EnsureWorktree("m5/c1", "main", Path(sys.argv[3]), Path(sys.argv[2])))
    print(type(answer).__name__, flush=True)
    """
)

_WALK = _APP + textwrap.dedent(
    """
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    from unlit.modules.workflow.contract import AgentSettings, Card, RunPlace, WalkSubtask


    class Subtask:
        def __init__(self, card_id, branch, base_branch, worktree_path):
            self.card_id = card_id
            self.branch = branch
            self.base_branch = base_branch
            self.worktree_path = worktree_path


    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
            "status": "started", "started_at": "2026-12-04T09:00:00Z",
        }))
        app.runstore.record_story(
            RecordStory({"card_id": STORY, "title": "Story", "level": 0, "status": "started"})
        )
        app.runstore.record_subtask_row(RecordSubtaskRow(STORY, {
            "card_id": CARD, "branch": "m5/" + CARD[:8], "base_branch": "main", "status": "started",
        }))
        walked = app.workflow.walk_subtask(WalkSubtask(
            workflow="task", story_id=STORY,
            subtask=Subtask(CARD, "m5/" + CARD[:8], "main", repo.parent / "wt"),
            repo_dir=repo, run=RunPlace(run_id, folder),
            agents=AgentSettings("direct"), commands=("git rev-parse --verify HEAD",),
            card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
            parent_story=Card(id=STORY, title="Story", status="in_progress"),
            extra_context={"suite_cmds": ["git rev-parse --verify HEAD"], "allow_no_verification": False,
                           "caller_provided": True, "provided_verification": None},
        ))
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    prompts = [each.read_text(encoding="utf-8") for each in sorted(folder.rglob("prompt.txt"))]
    print(json.dumps({"walked": type(walked).__name__, "detail": repr(walked), "prompts": prompts}), flush=True)
    """
)

_RUN_LOG = _APP + textwrap.dedent(
    """
    from unlit.modules.harness.contract import LogOpened, OpenRunLog
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    opened = app.harness.open_run_log(OpenRunLog(sys.argv[2]))
    assert isinstance(opened, LogOpened)
    print(json.dumps({"log": str(opened.log), "folder": str(StoreLayout(app.settings.data_dir).run_path(sys.argv[2]))}))
    """
)

_LOST_LEASE = _APP + textwrap.dedent(
    """
    import sqlite3
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = RunstoreRunRecords(app.runstore)
    records.locate(repo)
    raised = []
    try:
        with records.hold(run_id, ()):
            with sqlite3.connect(app.settings.data_dir / "runs.db") as thief:
                thief.execute("DELETE FROM run_leases WHERE run_id = ?", (run_id,))
            try:
                records.record_run(Run(
                    id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
                    status="started", started_at="2026-12-04T09:00:00Z",
                ))
            except BaseException as error:
                raised.append(type(error).__name__)
                raise
    except BaseException as error:
        raised.append(type(error).__name__)
    print(json.dumps(raised), flush=True)
    """
)

_QUEUED = _APP + textwrap.dedent(
    """
    from datetime import UTC, datetime
    from unlit.bootstrap.runstore_outbox_records import RunstoreOutboxRecords
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records, outbox = RunstoreRunRecords(app.runstore), RunstoreOutboxRecords(app.runstore)
    records.locate(repo)
    with records.hold(run_id, ()):
        records.record_run(Run(
            id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
            status="started", started_at="2026-12-04T09:00:00Z",
        ))
        outbox.enqueue_comment(
            run_id=run_id, card_id="card-1", key="key-1", body="the run ended", now=datetime(2026, 12, 4, 9, tzinfo=UTC),
        )
    pending = outbox.pending_comments(run_id, None)
    print(json.dumps([[each.run_id, each.card_id, each.key, each.body] for each in pending]), flush=True)
    """
)

_RUN_CHECKPOINT = _APP + textwrap.dedent(
    """
    from datetime import UTC, datetime
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun
    from unlit.modules.runs.domain.errors import RecordsRefusedError
    from unlit.modules.runstore.contract import CheckpointEntry, Recorded, SaveCheckpoint
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = RunstoreRunRecords(app.runstore)
    records.locate(repo)
    at = datetime(2026, 12, 4, 9, tzinfo=UTC)
    with records.hold(run_id, ()):
        records.record_run(Run(
            id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
            status="started", started_at="2026-12-04T09:00:00Z",
        ))
        records.record_story(StoryRun(card_id="s1", title="Story", level=0))
        records.record_subtask("s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main"))
        for reason, name in (("turn", "first"), ("escalated", "second")):
            saved = app.runstore.save_checkpoint(SaveCheckpoint("c1", CheckpointEntry("task", "d1", reason, {"name": name}, at, None)))
            assert isinstance(saved, Recorded), saved
    newest = records.run_checkpoint(run_id, "c1")
    turn = records.run_checkpoint(run_id, "c1", turn_only=True)
    unknown = records.run_checkpoint("20261204T090000Z-0000aaaa", "c1")
    try:
        records.latest_checkpoint("c1")
        refused = None
    except RecordsRefusedError as error:
        refused = error.kind
    print(json.dumps({
        "newest": [newest.run_id, newest.reason, newest.agent],
        "turn": [turn.run_id, turn.reason, turn.agent],
        "unknown": unknown,
        "held_read_outside_a_hold": refused,
    }), flush=True)
    """
)

_BUSY_WALK = _APP + textwrap.dedent(
    """
    import sqlite3
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, Run, SubtaskRun
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    run = Run(
        id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
        status="started", started_at="2026-12-04T09:00:00Z",
    )
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
            "status": "started", "started_at": "2026-12-04T09:00:00Z",
        }))
        app.runstore.record_story(
            RecordStory({"card_id": STORY, "title": "Story", "level": 0, "status": "started"})
        )
        app.runstore.record_subtask_row(RecordSubtaskRow(STORY, {
            "card_id": CARD, "branch": "m5/" + CARD[:8], "base_branch": "main", "status": "started",
        }))
        foreign = sqlite3.connect(app.settings.data_dir / "runs.db", isolation_level=None)
        foreign.execute("BEGIN IMMEDIATE")
        try:
            WorkflowSubtaskWalker(app.workflow, run, folder).walk_task(
                story_id=STORY,
                subtask=SubtaskRun(card_id=CARD, branch="m5/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt"),
                repo_dir=repo,
                commands=("git rev-parse --verify HEAD",),
                card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
                parent_story=Card(id=STORY, title="Story", status="in_progress"),
                extra_context={"suite_cmds": ["git rev-parse --verify HEAD"], "allow_no_verification": False,
                               "caller_provided": True, "provided_verification": None},
                stop=StopSignal(),
                resume_from=None,
            )
            raised = None
        except Exception as error:
            kind, message = getattr(error, "kind", None), getattr(error, "message", str(error))
            raised = [
                type(error).__name__,
                kind,
                isinstance(kind, str)
                and message.split(":")[0] == "save_checkpoint"
                and "stayed busy or locked" in message,
            ]
        finally:
            foreign.execute("ROLLBACK")
            foreign.close()
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    print(json.dumps(raised), flush=True)
    """
)


_CHECKED_WALKS = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])
    subtask = SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt")


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    def a_walker(check):
        run = Run(
            id="20261208T090000Z-c1c1c1c1", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
            status="started", started_at="2026-12-08T09:00:00Z", config=RunConfig(check=check),
        )
        workflow = Recording()
        return WorkflowSubtaskWalker(workflow, run, repo.parent / "run"), workflow


    def walk_task(walker):
        walker.walk_task(
            story_id=STORY, subtask=subtask, repo_dir=repo, commands=(),
            card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
            parent_story=Card(id=STORY, title="Story", status="in_progress"),
            extra_context={}, stop=StopSignal(), resume_from=None,
        )


    def walk_integrate(walker):
        walker.walk_integrate(
            story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None, resume_from=None,
        )


    def walked(check, walk):
        walker, workflow = a_walker(check)
        refused = None
        try:
            walk(walker)
        except Exception as error:
            refused = type(error).__name__
        cmd = workflow.commands[0]
        return [refused, cmd.workflow, list(cmd.check_commands), cmd.max_fixes, list(cmd.protected)]


    checker = CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])
    print(json.dumps({
        "checked task": walked(checker, walk_task),
        "unchecked task": walked(None, walk_task),
        "checked integrate": walked(checker, walk_integrate),
    }), flush=True)
    """
)


_EDITED_WALKS = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.runs.domain.errors import SubtaskWalkError
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])
    subtask = SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt")


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    def walked(task_edits):
        run = Run(
            id="20261208T090000Z-c3c3c3c3", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
            status="started", started_at="2026-12-08T09:00:00Z",
            config=RunConfig(check=CheckConfig(commands=["chk --all"], max_fixes=3, protected=[]), task_edits=task_edits),
        )
        workflow = Recording()
        walker = WorkflowSubtaskWalker(workflow, run, repo.parent / "run")
        walks = {
            "task": lambda: walker.walk_task(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(),
                card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
                parent_story=Card(id=STORY, title="Story", status="in_progress"),
                extra_context={}, stop=StopSignal(), resume_from=None,
            ),
            "integrate": lambda: walker.walk_integrate(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None,
                resume_from=None,
            ),
            "repair": lambda: walker.walk_repair(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None,
            ),
        }
        sent = {}
        for name, walk in walks.items():
            try:
                walk()
            except SubtaskWalkError:
                pass
            cmd = workflow.commands[-1]
            sent[name] = [cmd.workflow, cmd.task_edits]
        return sent


    print(json.dumps({
        "edited": walked({"name": "task", "remove": ["validate_plan"]}),
        "plain": walked(None),
    }), flush=True)
    """
)


_CHECKER = textwrap.dedent(
    """
    import json
    import sys
    mode = sys.argv[1]
    if mode == "clean":
        print(json.dumps({"findings": []}))
    elif mode == "findings":
        print(json.dumps({"findings": [{"message": "the shim is untested", "file": "shim.py", "line": 3}]}))
        sys.exit(1)
    else:
        print("not json")
    """
)


@dataclass(frozen=True)
class Checker:
    """A run's checker as `CheckConfig` holds it: `commands` and `protected` lists, `max_fixes` an int."""

    commands: list[str]
    max_fixes: int = 2
    protected: list[str] = field(default_factory=list)


_RECORDED_REPAIR = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    run = Run(
        id="20261208T090000Z-c2c2c2c2", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
        status="started", started_at="2026-12-08T09:00:00Z",
        config=RunConfig(check=CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])),
    )
    workflow, stop, seeded = Recording(), StopSignal(), {"clean": False, "count": 1}
    try:
        WorkflowSubtaskWalker(workflow, run, repo.parent / "run").walk_repair(
            story_id=STORY,
            subtask=SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt"),
            repo_dir=repo, commands=("pytest -q",), extra_context={"check": seeded}, stop=stop,
        )
        refused = None
    except Exception as error:
        refused = [type(error).__name__, str(error)]
    cmd = workflow.commands[0]
    print(json.dumps({
        "refused": refused,
        "walks": len(workflow.commands),
        "workflow": cmd.workflow,
        "story_id": cmd.story_id,
        "commands": list(cmd.commands),
        "check_commands": list(cmd.check_commands),
        "max_fixes": cmd.max_fixes,
        "protected": list(cmd.protected),
        "resume_from": cmd.resume_from,
        "card": cmd.card,
        "parent_story": cmd.parent_story,
        "seeded": cmd.extra_context["check"],
        "same_stop": cmd.stop is stop,
    }), flush=True)
    """
)

_REPAIR_WALK = _APP + textwrap.dedent(
    """
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.modules.runs.contract import CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    MARKER = "the shim at shim.py is untested, marker 7f3a"
    repo, run_id, worktree, mode = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5]
    check = None if mode == "unchecked" else CheckConfig(commands=["chk"])
    extra = {"check": {
        "clean": False,
        "count": 1,
        "findings": [{"command": "chk", "message": MARKER, "file": None, "line": None, "rule": None, "fix": None,
                      "hint": None}],
        "detail": "1 finding(s) from the check:\\n- " + MARKER,
        "protected": {},
    }}
    if mode == "reserved":
        extra["branch"] = "m6/elsewhere"
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    run = Run(
        id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
        status="started", started_at="2026-12-08T09:00:00Z", config=RunConfig(check=check),
    )
    ended, raised = None, None
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m6",
            "status": "started", "started_at": "2026-12-08T09:00:00Z",
        }))
        app.runstore.record_story(
            RecordStory({"card_id": STORY, "title": "Story", "level": 0, "status": "started"})
        )
        app.runstore.record_subtask_row(RecordSubtaskRow(STORY, {
            "card_id": CARD, "branch": "m6/" + CARD[:8], "base_branch": "main", "status": "started",
        }))
        try:
            end = WorkflowSubtaskWalker(app.workflow, run, folder).walk_repair(
                story_id=STORY,
                subtask=SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=worktree),
                repo_dir=repo,
                commands=("git rev-parse --verify HEAD",),
                extra_context=extra,
                stop=None,
            )
            ended = [end.status, end.failed_phase]
        except Exception as error:
            raised = [type(error).__name__, str(error)]
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    prompts = [each.read_text(encoding="utf-8") for each in sorted(folder.rglob("prompt.txt"))]
    print(json.dumps({"ended": ended, "raised": raised, "marked": any(MARKER in each for each in prompts)}), flush=True)
    """
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def a_repository(tmp_path: Path, files: dict[str, str] | None = None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    for name, body in {"README.md": "base\n", **(files or {})}.items():
        (repo / name).write_text(body, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    return repo


def an_app(tmp_path: Path) -> tuple[App, Path]:
    data = tmp_path / "data"
    return build_app(Settings.from_env({"XDG_DATA_HOME": str(data)})), data


def a_stand_in_path(tmp_path: Path) -> str:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_in = bin_dir / "claude"
    stand_in.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stand_in.chmod(0o755)
    return f"{bin_dir}{os.pathsep}{os.environ['PATH']}"


def a_checker(tmp_path: Path, mode: str) -> str:
    script = tmp_path / "checker.py"
    script.write_text(_CHECKER, encoding="utf-8")
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {mode}"


def child(script: str, *args: str, env: dict[str, str] | None = None) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [sys.executable, "-c", script, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env={**os.environ, **(env or {})},
    )


def finished(process: subprocess.Popen[str]) -> str:
    out, err = process.communicate(timeout=HANG_GUARD)
    assert process.returncode == 0, err
    return out.strip()


def probe(data: Path, repo: Path) -> str:
    return finished(child(_LOCK_PROBE, str(data), str(repo)))


def test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)
    shown = CliRunner().invoke(app.cli, ["--help"], obj=app)
    listed = {name for name in ("run", "resume", "pause", "cancel", "reset") if f" {name} " in shown.stdout}
    assert (shown.exit_code, listed, app.workflow is not None, app.runs is not None) == (
        0, {"run", "resume", "pause", "cancel", "reset"}, True, True,
    )


def test_building_the_app_creates_no_run_database(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)
    assert not (app.settings.data_dir / "runs.db").exists()


def test_a_worktree_step_holds_the_repositorys_git_lock_across_processes(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    entered, release = tmp_path / "entered", tmp_path / "release"
    os.mkfifo(entered)
    os.mkfifo(release)
    hook = repo / ".git" / "hooks" / "post-checkout"
    hook.write_text(f"#!/bin/sh\necho in > '{entered}'\ncat '{release}' > /dev/null\n", encoding="utf-8")
    hook.chmod(0o755)
    data = tmp_path / "data"
    walking = child(_WORKTREE, str(data), str(repo), str(tmp_path / "wt"))
    reached = threading.Thread(target=lambda: entered.read_text(), daemon=True)
    reached.start()
    reached.join(HANG_GUARD)
    assert not reached.is_alive(), "the worktree step never reached its checkout hook"
    held_elsewhere = probe(data, repo)
    with release.open("w"):
        pass
    assert (held_elsewhere, finished(walking), probe(data, repo)) == ("LockTimedOut", "WorktreeEnsured", "LockHeld")


def test_a_walk_reads_the_repositorys_documents_through_the_reader(tmp_path: Path) -> None:
    repo = a_repository(tmp_path, {"CLAUDE.md": "the repository rule: every card leaves the gates green\n"})
    walked = json.loads(finished(child(
        _WALK, str(tmp_path / "data"), str(repo), "20261204T090000Z-c1c1c1c1", env={"PATH": a_stand_in_path(tmp_path)},
    )))
    assert walked["walked"] == "SubtaskWalked", walked["detail"]
    assert walked["prompts"] and "the repository rule: every card leaves the gates green" in walked["prompts"][0]


def test_a_detached_runs_log_lands_in_runstores_run_folder(tmp_path: Path) -> None:
    opened = json.loads(finished(child(_RUN_LOG, str(tmp_path / "data"), "20261204T090000Z-d1d1d1d1")))
    assert Path(opened["log"]).parent == Path(opened["folder"])


def test_a_lost_lease_crosses_the_records_adapter_untouched(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    raised = json.loads(finished(child(_LOST_LEASE, str(tmp_path / "data"), str(repo), "20261204T090000Z-e1e1e1e1")))
    assert raised == ["LeaseLostError", "LeaseLostError"]


def test_a_queued_comment_is_pending_with_the_fields_it_was_queued_with(tmp_path: Path) -> None:
    repo, run_id = a_repository(tmp_path), "20261204T090000Z-f1f1f1f1"
    pending = json.loads(finished(child(_QUEUED, str(tmp_path / "data"), str(repo), run_id)))
    assert pending == [[run_id, "card-1", "key-1", "the run ended"]]


def test_a_run_checkpoint_saved_under_a_hold_is_read_back_with_nothing_held(tmp_path: Path) -> None:
    repo, run_id = a_repository(tmp_path), "20261204T090000Z-a2a2a2a2"
    read = json.loads(finished(child(_RUN_CHECKPOINT, str(tmp_path / "data"), str(repo), run_id)))
    assert read == {
        "newest": [run_id, "escalated", {"name": "second"}],
        "turn": [run_id, "turn", {"name": "first"}],
        "unknown": None,
        "held_read_outside_a_hold": "NoRunOpenError",
    }


def test_a_busy_journal_crosses_the_walker_as_the_stores_refusal(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    raised = json.loads(finished(child(
        _BUSY_WALK, str(tmp_path / "data"), str(repo), "20261204T090000Z-b1b1b1b1", env={"PATH": a_stand_in_path(tmp_path)},
    )))
    assert raised == ["RecordsRefusedError", "StoreBusyError", True]


def test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none(tmp_path: Path) -> None:
    walks = json.loads(finished(child(_CHECKED_WALKS, str(tmp_path / "repo"))))

    assert walks == {
        "checked task": ["SubtaskWalkError", "task", ["chk --all"], 3, ["architecture/"]],
        "unchecked task": ["SubtaskWalkError", "task", [], 2, []],
        "checked integrate": ["SubtaskWalkError", "integrate", [], 2, []],
    }


def test_the_walker_hands_the_runs_edits_to_the_walk(tmp_path: Path) -> None:
    walks = json.loads(finished(child(_EDITED_WALKS, str(tmp_path / "repo"))))

    flow = {"name": "task", "remove": ["validate_plan"]}
    assert walks == {
        "edited": {"task": ["task", flow], "integrate": ["integrate", None], "repair": ["repair", flow]},
        "plain": {"task": ["task", None], "integrate": ["integrate", None], "repair": ["repair", None]},
    }


def test_the_runs_board_write_lock_is_the_repositorys_board_lock_across_processes(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, data = an_app(tmp_path)

    def elsewhere() -> str:
        return finished(child(_BOARD_LOCK_PROBE, str(data), str(repo)))

    with BoardModuleRunsBoard(app.workflow_board).write_lock(repo):
        held = elsewhere()

    assert (held, elsewhere()) == ("LockTimedOut", "LockHeld")


@pytest.mark.parametrize("argv, answered", [
    pytest.param(("symbolic-ref", "--quiet", "--short", "HEAD"), "main\n", id="git's stdout untouched"),
    pytest.param(("rev-parse", "--verify", "--quiet", "refs/heads/nope"), None, id="a failing git is None"),
])
def test_the_runs_steps_adapter_runs_git_through_workflow(tmp_path: Path, argv: tuple[str, ...], answered: str | None) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)

    assert WorkflowControllerSteps(app.workflow).run_git(repo, argv) == answered


def test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    with pytest.raises(ValueError, match="run_git needs an absolute path for repo"):
        WorkflowControllerSteps(app.workflow).run_git(Path("repo"), ("status",))


def test_the_steps_adapter_answers_the_two_bundled_digests(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    assert WorkflowControllerSteps(app.workflow).workflow_digests(None, None) == {
        "task": "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62",
        "integrate": "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1",
    }


def test_the_steps_adapter_raises_what_workflow_refuses_of_a_declaration(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    with pytest.raises(RuntimeError) as caught:
        WorkflowControllerSteps(app.workflow).workflow_digests(None, {"steps": ["worktree"]})

    assert (type(caught.value).__name__, caught.value.problems) == (
        "InvalidWorkflowError", (("steps[0]", "'worktree' is placed by the engine and is not written"),),
    )


def test_the_runs_steps_adapter_checks_a_clean_worktree(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "clean")]))

    assert verdict.report is not None
    assert (verdict.kind, verdict.detail, verdict.report["clean"], verdict.report["count"], verdict.report["protected"]) == (
        "clean", "", True, 0, {},
    )


def test_the_runs_steps_adapter_answers_findings_with_the_report(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "findings")]))

    assert verdict.report is not None
    findings = verdict.report["findings"]
    assert isinstance(findings, list)
    assert (verdict.kind, verdict.detail, verdict.report["clean"], verdict.report["count"], findings[0]["message"]) == (
        "findings", "", False, 1, "the shim is untested",
    )
    assert list(verdict.report) == ["clean", "count", "findings", "detail", "protected"]


def test_the_runs_steps_adapter_fingerprints_the_run_s_protected_paths(tmp_path: Path) -> None:
    repo = a_repository(tmp_path, {"unlit.toml": "[check]\n", "guard.md": "keep\n", "free.md": "edit\n"})
    app, _ = an_app(tmp_path)

    verdict = WorkflowControllerSteps(app.workflow).check(
        repo, Checker(commands=[a_checker(tmp_path, "clean")], protected=["guard.md"]),
    )

    assert verdict.report is not None
    protected = verdict.report["protected"]
    assert isinstance(protected, dict)
    assert (verdict.kind, sorted(protected)) == ("clean", ["guard.md", "unlit.toml"])


def test_the_runs_steps_adapter_answers_a_broken_checker_with_its_message(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)
    command = a_checker(tmp_path, "broken")

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[command]))

    assert (verdict.kind, verdict.report, verdict.detail.startswith(f"{command} printed no findings document")) == (
        "broken", None, True,
    ), verdict.detail


def test_the_runs_steps_adapter_refuses_a_worktree_that_is_not_there_as_a_value_error(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    with pytest.raises(ValueError, match="check.run needs an existing absolute worktree directory"):
        WorkflowControllerSteps(app.workflow).check(tmp_path / "nowhere", Checker(commands=[a_checker(tmp_path, "clean")]))


REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"


def a_repair_walk(tmp_path: Path, run_id: str, mode: str) -> dict[str, object]:
    repo = a_repository(tmp_path)
    worktree = tmp_path / "wt"
    git(repo, "worktree", "add", "-b", "m6/6215a331", str(worktree), "main")
    return json.loads(finished(child(
        _REPAIR_WALK, str(tmp_path / "data"), str(repo), run_id, str(worktree), mode,
        env={"PATH": a_stand_in_path(tmp_path)},
    )))


def test_a_repair_walk_carries_the_run_s_checker_and_the_seeded_report_and_is_never_resumed(tmp_path: Path) -> None:
    walked = json.loads(finished(child(_RECORDED_REPAIR, str(tmp_path / "repo"))))

    assert walked == {
        "refused": ["SubtaskWalkError", "recorded"],
        "walks": 1,
        "workflow": "repair",
        "story_id": "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30",
        "commands": ["pytest -q"],
        "check_commands": ["chk --all"],
        "max_fixes": 3,
        "protected": ["architecture/"],
        "resume_from": None,
        "card": None,
        "parent_story": None,
        "seeded": {"clean": False, "count": 1},
        "same_stop": True,
    }


def test_a_repair_walk_walks_the_repair_workflow_from_the_seeded_report(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a3a3a3a3", "checked")

    assert walked == {"ended": ["escalated", "fix"], "raised": None, "marked": True}


def test_a_repair_walk_of_a_run_with_no_checker_is_refused_by_the_workflow(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a4a4a4a4", "unchecked")

    assert walked == {"ended": None, "raised": ["SubtaskWalkError", REPAIR_REFUSED], "marked": False}


def test_a_repair_walk_given_a_reserved_key_is_refused_by_the_workflow(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a5a5a5a5", "reserved")
    raised = walked["raised"]

    assert isinstance(raised, list)
    assert (walked["ended"], raised[0], raised[1].startswith("extra_context supplies 'branch', which the engine owns")) == (
        None, "SubtaskWalkError", True,
    ), raised


def test_the_root_help_lists_check(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)
    shown = CliRunner().invoke(app.cli, ["--help"], obj=app)
    rows = [line.strip("│ ") for line in re.sub(r"\x1b\[[0-9;]*m", "", shown.stdout).splitlines()]
    listed = [row for row in rows if row.startswith("check ") and "Check that the board has the shape a run accepts" in row]
    assert (shown.exit_code, len(listed)) == (0, 1)
