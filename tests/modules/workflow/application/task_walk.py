"""The `task` walk of one card's subtask on the real workflow controller `wired` builds over the edge fakes, in a held
run: the sandbox values the walk meets, the git answers and the agent plays with which it passes, and the reads of what
it left in the run's records."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tests.fakes.edges import fake_edges, wired_app
from tests.fakes.fake_git import Answer
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.services.integrate_answers import (
    absent,
    add,
    counted,
    finished,
    listing,
    origin_probe,
    refs_argv,
)
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from tests.modules.workflow.application.wired import (
    BASE,
    BRANCH,
    REPO,
    WT,
    Wired,
    declared_workflows,
    running,
    wired,
)
from unlit.bootstrap.ports import Run
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.docs_commit import SUBJECT_TEMPLATE, TRAILER_PREFIX, plan_hash
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.plan_check import card_text_digest, marker_suffix
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    Card,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.context_codec import SUBTASK as SEED_ID
from unlit.modules.workflow.domain.context_codec import ContextCodec

STORY = "b4c2c86a"
"""The story the walked card belongs to."""

CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a", title="The engine's loop", status="in_progress")
"""The walked card; `tasking` puts it on the real board `in_progress`."""

CARD_ID = CARD.id


@dataclass(frozen=True)
class Subtask:
    """The facts of the walked card's subtask: its id, its branch and base, and its worktree in the sandbox."""

    card_id: str = CARD_ID
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = WT


SUBTASK = Subtask()

COMMANDS = ("uv run pytest -q",)
"""The walk's verification commands."""

GREEN = CommandResult(0, "1 passed\n", "")
"""A passing suite."""

GATE_CONTEXT: Mapping[str, object] = {
    "suite_cmds": list(COMMANDS),
    "allow_no_verification": False,
    "caller_provided": False,
    "provided_verification": None,
}
"""The extra context of every walk, unless a test gives another."""

CHECKER = ("chk --format findings",)
"""The checker commands of a checked walk; their argv shares no token with `COMMANDS`."""

TASK_AGENT_ROLES = ("explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder", "reviewer")
"""The roles of the `task` workflow's agent phases, in order."""

TASK_STEPS = ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "verify", "mark_done")
"""The steps of a `task` walk, in order."""


def _documents() -> dict[str, str]:
    fakes = fake_edges()
    app = wired_app(fakes)
    return document_paths(declared_workflows(Wired(app.workflow, app, fakes, ScriptedAgent())).task(), CARD)


_DOCUMENTS = _documents()
SPEC_PATH = _DOCUMENTS["spec_path"]
"""The spec's path relative to `WT`, as the real `task` workflow names it for `CARD`."""

PLAN_PATH = _DOCUMENTS["plan_path"]
"""The plan's path relative to `WT`, as the real `task` workflow names it for `CARD`."""

SCRIPTED_PLAN = f"The scripted plan at {PLAN_PATH}.\n"
PLAN_HASH = plan_hash((SCRIPTED_PLAN + marker_suffix(SCRIPTED_PLAN, card_text_digest(CARD))).encode("utf-8"))
"""The hash of the plan's bytes once the scripted planner wrote it and `mark_validated` signed it off."""

_REPO = str(REPO)
_WT = str(WT)

PROTECTED_LISTED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The listing a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_IGNORED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The untracked, ignored files a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_COMMITTED = (
    "-C", _WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--", "unlit.toml",
    ".gitignore",
)
"""The tree entries a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

HIDDEN_FLAGS = ("-C", _WT, "--no-replace-objects", "ls-files", "-v", "-z")
"""The index listing with its flags that the fixer's commit gate asks git for in `WT`."""

FIX_STATUS = ("-C", _WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
"""The status the fixer's commit gate asks git for in `WT`."""

LOCAL_BASE = ("-C", _REPO, "rev-parse", "--verify", "--quiet", "refs/heads/main")
"""The probe for a local base ref in `REPO`."""


class Crash(BaseException):
    """A process death; nothing may catch it."""


def crash() -> None:
    """Raise `Crash()`: the effect of an `Acts` that kills the walk at a launch."""
    raise Crash()


def task_git() -> dict[tuple[str, ...], Answer | Sequence[Answer]]:
    """What git answers a `task` walk over `REPO`: the branches `BASE` and `BRANCH`, only `REPO` registered, on `BASE`,
    no `origin/main` and no local base ref, `WT` added on `BRANCH` with one commit on it; the spec and the plan neither
    ignored, both tracked, committed on `main` with the trailer `Plan-Hash: PLAN_HASH`; a check's fingerprint finds `unlit.toml` listed
    but not committed, the index hides nothing, the fix status is clean, and a merge in `WT` is finished."""
    return {
        **finished(_WT),
        PROTECTED_LISTED: "unlit.toml\0",
        PROTECTED_IGNORED: "",
        PROTECTED_COMMITTED: "",
        HIDDEN_FLAGS: "",
        FIX_STATUS: "",
        refs_argv(_REPO): refs(BASE, BRANCH),
        listing(_REPO): porcelain((_REPO, BASE)),
        origin_probe(_REPO): absent(origin_probe(_REPO)),
        LOCAL_BASE: absent(LOCAL_BASE),
        add(_REPO, _WT, BRANCH): "",
        counted(_WT): "1\n",
        docs_commit_answers.ignore(SPEC_PATH, _WT): docs_commit_answers.not_ignored(SPEC_PATH, _WT),
        docs_commit_answers.ignore(PLAN_PATH, _WT): docs_commit_answers.not_ignored(PLAN_PATH, _WT),
        docs_commit_answers.listed(_WT): f"{SPEC_PATH}\n{PLAN_PATH}\n",
        **docs_commit_answers.on_main("1" * 40, _WT),
        ("-C", _WT, "add", "--", SPEC_PATH, PLAN_PATH): "",
        ("-C", _WT, "diff", "--cached", "--name-only", "--", SPEC_PATH, PLAN_PATH): f"{SPEC_PATH}\n{PLAN_PATH}\n",
        ("-C", _WT, "commit", "-m", SUBJECT_TEMPLATE.format(title=CARD.title), "-m", f"{TRAILER_PREFIX}{PLAN_HASH}",
         "--", SPEC_PATH, PLAN_PATH): "",
    }


def task_plays() -> dict[str, list[Play]]:
    """The plays with which a `task` walk passes, `WT` being no `git` work tree: `implement` answers `PLAN_HASH`, and
    `review` one commit, tagged, under `PLAN_HASH`; every other phase passes."""
    return {
        "implement": [Answers({"plan_hash": PLAN_HASH})],
        "review": [Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": PLAN_HASH})],
    }


def tasking(**given: Any) -> Wired:
    """`wired(git=task_git(), folders=[WT], commands=[(["uv"], GREEN)], plays=task_plays(), cards=[CARD])`, each keyword
    replaced by `given`'s, but `plays` merged phase by phase over `task_plays()`. The run `run-1` is held and released
    once before it returns, so the run store knows it."""
    plays = {**task_plays(), **given.pop("plays", {})}
    defaults: dict[str, Any] = {"git": task_git(), "folders": [WT], "commands": [(["uv"], GREEN)], "cards": [CARD]}
    w = wired(**(defaults | given | {"plays": plays}))
    with running(w):
        pass
    return w


def walk(w: Wired, *, run_id: str = "run-1", **changes: Any) -> tuple[WalkSubtaskResult, RunPlace]:
    """`SUBTASK` walked once by `w.workflow` in the run `run_id`, held for the walk by `running(w, run_id)`: the walk's
    result and the run's place. The command is a `task` walk of `STORY` in `REPO` with the `direct` launcher,
    `COMMANDS`, `CARD` and `GATE_CONTEXT`, each field of `changes` replacing its own. A `BaseException` from the walk
    propagates once the hold is released."""
    with running(w, run_id) as run:
        fields: dict[str, Any] = {
            "workflow": "task", "story_id": STORY, "subtask": SUBTASK, "repo_dir": REPO, "run": run,
            "agents": AgentSettings("direct"), "commands": COMMANDS, "card": CARD, "extra_context": GATE_CONTEXT,
        }
        result = w.workflow.walk_subtask(WalkSubtask(**(fields | changes)))
    return result, run


def rebuilt(w: Wired) -> Wired:
    """A second program built by `wired_app` over `w`'s edge fakes, sandbox and SQLite, with `w`'s scripted agent: its
    controller is new and walks the runs it holds itself."""
    app = wired_app(w.fakes)
    return Wired(app.workflow, app, w.fakes, w.agent)


def summary(result: WalkSubtaskResult) -> SubtaskSummary:
    """The summary of a `SubtaskWalked`; `AssertionError` naming the result for any other."""
    if not isinstance(result, SubtaskWalked):
        raise AssertionError(f"the walk did not end SubtaskWalked: {result!r}")
    return result.summary


def saved(w: Wired, run_id: str = "run-1") -> SavedCheckpoint:
    """`CARD`'s latest checkpoint in the run `run_id`, read through `w`'s run records, as a walk resumes from it;
    `AssertionError` when the run holds none, or one without a saved time."""
    found = w.app.ports.runs.records.run_checkpoint(run_id, CARD_ID)
    if found is None or found.saved_at is None:
        raise AssertionError(f"the run {run_id} holds no resumable checkpoint of {CARD_ID}: {found!r}")
    floor = found.floor
    return SavedCheckpoint(
        found.run_id,
        found.card_id,
        found.seq,
        CheckpointRecord(
            found.workflow,
            found.digest,
            found.reason,
            dict(found.agent),
            found.saved_at,
            None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )


def turn_phase(checkpoint: SavedCheckpoint) -> str | None:
    """The phase of the turn `checkpoint` runs next; `None` when it names none."""
    turn = NextTurn.of(checkpoint.checkpoint.agent)
    return None if turn is None else turn.phase


def _events(w: Wired, run_id: str) -> list[Any]:
    return list(w.app.ports.runstore.events_reader.read_run(run_id, None, None, None, None).rows)


def head_seq(w: Wired, run_id: str = "run-1") -> int:
    """The highest `seq` of the run's events; 0 when it has none."""
    return max((row.seq for row in _events(w, run_id)), default=0)


def _started(w: Wired, seq: int, kind: str, run_id: str) -> list[str]:
    return [
        row.payload["name"] for row in _events(w, run_id)
        if row.seq > seq and row.kind == "phase_upsert" and row.payload.get("kind") == kind
        and row.payload.get("status") == "started"
    ]


def steps_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]:
    """The name of every step recorded `started` in the run above `seq`, in order."""
    return _started(w, seq, "deterministic", run_id)


def agents_after(w: Wired, seq: int, run_id: str = "run-1") -> list[str]:
    """The name of every agent phase recorded `started` in the run above `seq`, in order."""
    return _started(w, seq, "agent", run_id)


def events_after(w: Wired, seq: int, run_id: str = "run-1") -> list[Any]:
    """Every event of the run above `seq` but the bookkeeping of its holds (kinds starting `lease_` or `claim_`), in
    order."""
    return [row for row in _events(w, run_id) if row.seq > seq and not row.kind.startswith(("lease_", "claim_"))]


def roles(w: Wired) -> list[str]:
    """The role of every launch the agent played, in order."""
    return [launch.role for launch in w.agent.launches]


def briefs(w: Wired, phase: str) -> list[str]:
    """The text of the brief of every launch of `phase`, in order."""
    return [launch.brief.read_text(encoding="utf-8") for launch in w.agent.launches if launch.phase == phase]


def statuses(w: Wired, seq: int = 0, run_id: str = "run-1") -> list[str]:
    """The `status` of every `subtask_upsert` event of the run above `seq`, in order."""
    return [row.payload["status"] for row in _events(w, run_id) if row.seq > seq and row.kind == "subtask_upsert"]


@dataclass
class Kept:
    """A capture of a run's latest checkpoint at a launch: called (as an `Acts` effect), it appends `saved(w, run_id)`
    to `saved`. `w` is set by the test once `tasking` built it. At a launch of an agent phase the latest checkpoint is
    that phase's turn, so `saved[i]` is the turn of the i-th kept launch. Called with no `w`, it raises
    `AssertionError`."""

    w: Wired | None = None
    run_id: str = "run-1"
    saved: list[SavedCheckpoint] = field(default_factory=list)

    def __call__(self) -> None:
        if self.w is None:
            raise AssertionError("Kept was called before the test set its w")
        self.saved.append(saved(self.w, self.run_id))


def headed(w: Wired, run_id: str = "run-1") -> None:
    """Record the head of the run `run_id` as the `runs` module records it before a walk: the run (a `task` run of `REPO`
    on `BASE`), the story `STORY` and `SUBTASK` under it, through `w`'s run records in a hold of the run. A walk adopts
    only from a run whose head is recorded."""
    records = w.app.ports.runs.records
    run = Run.model_validate({
        "id": run_id, "workflow": "task", "repo_dir": REPO, "base_branch": BASE, "branch_prefix": "m1",
        "stories": [{
            "card_id": STORY, "title": CARD.title, "level": 0,
            "subtasks": [{"card_id": CARD_ID, "branch": BRANCH, "base_branch": BASE, "worktree_path": WT}],
        }],
    })
    story = run.stories[0]
    with running(w, run_id):
        records.record_run(run)
        records.record_story(story)
        records.record_subtask(STORY, story.subtasks[0])


def attempt_statuses(w: Wired, phase: str, run_id: str = "run-1") -> list[str]:
    """The `status` of every `attempt_upsert` event of `phase` in the run, in order."""
    return [row.payload["status"] for row in _events(w, run_id) if row.kind == "attempt_upsert" and row.phase == phase]


def agent_rows(w: Wired, phase: str, run_id: str = "run-1") -> list[str]:
    """The `status` of every agent `phase_upsert` event of `phase` in the run, in order."""
    return [
        row.payload["status"] for row in _events(w, run_id)
        if row.kind == "phase_upsert" and row.payload.get("kind") == "agent" and row.payload.get("name") == phase
    ]


def seeded(checkpoint: SavedCheckpoint) -> dict[str, Any]:
    """The binding the walk seeded into the agent `checkpoint` holds: the content of its context pool's item whose id is
    `subtask`, decoded by `ContextCodec.decode`, its keys in the order the run store keeps them (sorted). `AssertionError`
    naming the checkpoint when the pool holds no such item."""
    for item in checkpoint.checkpoint.agent["context_pool"]["items"]:
        if item["id"] == SEED_ID:
            return dict(ContextCodec.decode(item["content"]))
    raise AssertionError(
        f"checkpoint {checkpoint.card_id}#{checkpoint.seq} of run {checkpoint.run_id} holds no {SEED_ID!r} seed"
    )


def parked(w: Wired, **changes: Any) -> SavedCheckpoint:
    """`walk(w, stop=<a new StopSignal already triggered for STORY>, **changes)`, which parks before the workflow's first
    phase: it asks git nothing, launches nothing and runs no phase, yet saves a checkpoint holding the seeded agent, the
    walked workflow's name and its digest. Returns `saved(w)`, that checkpoint; `AssertionError` naming the summary
    when the walk did not end `stopped` with no phase run."""
    stop = StopSignal()
    stop.trigger(STORY)
    result, _ = walk(w, stop=stop, **changes)
    found = summary(result)
    if (found.status, found.results) != ("stopped", {}):
        raise AssertionError(f"the walk did not park before its first phase: {found!r}")
    return saved(w)
