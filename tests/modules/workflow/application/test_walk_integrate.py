"""Use case: walk the integration of a story through the whole `integrate` workflow, on the real controller over the
edge fakes: a scripted agent, the merge gate's git answers and the suite's command answers, in a held run."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.fakes.scripted_agent import Garbles
from tests.modules.workflow.application.services.integrate_answers import (
    MARKED,
    absent,
    add,
    counted,
    finished,
    in_progress,
    listing,
    origin_probe,
    refs_argv,
)
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
from unlit.modules.workflow.contract import (
    AgentSettings,
    Card,
    RunPlace,
    SubtaskWalked,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.command_result import CommandResult

STORY = "b4c2c86a"
CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a", title="The engine's loop", status="in_progress")
CARD_ID = CARD.id
INTEGRATE_CONTEXT: Mapping[str, object] = {"merge_tip": "m5/story-a", "conflict_files": ["a.js"]}
COMMANDS = ("uv run pytest -q",)
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
LOCAL_BASE = ("-C", str(REPO), "rev-parse", "--verify", "--quiet", "refs/heads/main")
NOT_FINISHED = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete: a merge is still "
                "in progress (MERGE_HEAD exists); commit it. Conflict markers remain in: a.js. The working tree is not "
                "clean: UU a.js.")
MARKERS_LEFT = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete. Conflict markers "
                "remain in: a.js.")
RED_SUITE = ("phase 'verify' gate 'verification_passed_gate' failed: blocked=verification, detail=verification failed: "
             "uv run pytest -q — exit 1 — 1 failed")
NO_MERGE_TIP = ("phase 'resolve', parameter 'merge_tip': is declared as an input, but nothing in the context supplies it "
                "(it reads the context key 'merge_tip'; the context has: base, base_branch, branch, card, card_details, "
                "commands, conflict_files, feedback, parent_story_details, repo_dir, repo_documents, worktree)")


@dataclass(frozen=True)
class Subtask:
    """The facts of the walked card's subtask: its id, its branch and base, and its worktree in the sandbox."""

    card_id: str = CARD_ID
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = WT


SUBTASK = Subtask()


def integrate_git(merge: Mapping[tuple[str, ...], object] | None = None) -> dict[tuple[str, ...], object]:
    """What git answers an `integrate` walk over `REPO`: the branches `BASE` and `BRANCH`, only `REPO` registered, on
    `BASE`, no `origin/main` and no local base ref, `WT` added on `BRANCH` with one commit on it, then the merge gate's
    answers `merge` (a committed, clean merge when `None`)."""
    repo, worktree = str(REPO), str(WT)
    return {
        refs_argv(repo): refs(BASE, BRANCH),
        listing(repo): porcelain((repo, BASE)),
        origin_probe(repo): absent(origin_probe(repo)),
        LOCAL_BASE: absent(LOCAL_BASE),
        add(repo, worktree, BRANCH): "",
        counted(worktree): "1\n",
        **(finished(worktree) if merge is None else merge),
    }


def integrating(**given: object) -> Wired:
    """`wired` with `WT` made, `integrate_git()` and every `uv` command answering `GREEN`, each replaced by `given`."""
    return wired(**({"git": integrate_git(), "folders": [WT], "commands": [(["uv"], GREEN)]} | given))


def walked(w: Wired, extra_context: Mapping[str, object] = INTEGRATE_CONTEXT) -> tuple[WalkSubtaskResult, RunPlace]:
    """`SUBTASK` of `CARD` walked once through `integrate` by `w`'s controller in the run `run-1`, held for the walk:
    the walk's result and the run's place."""
    with running(w) as run:
        result = w.workflow.walk_subtask(WalkSubtask(
            workflow="integrate", story_id=STORY, subtask=SUBTASK, repo_dir=REPO, run=run,
            agents=AgentSettings("direct"), commands=COMMANDS, card=CARD, extra_context=extra_context,
        ))
    return result, run


def outcome(result: WalkSubtaskResult) -> object:
    """A `SubtaskWalked` as its summary's `(status, failed_phase, detail)`; any other result as it is."""
    if isinstance(result, SubtaskWalked):
        return (result.summary.status, result.summary.failed_phase, result.summary.detail)
    return result


def resolves(w: Wired) -> int:
    """How many times the agent played a `resolve` launch."""
    return sum(launch.phase == "resolve" for launch in w.agent.launches)


def not_json(run: RunPlace) -> tuple[str, str, str]:
    """The escalation of a resolve whose second result is not JSON, naming its result file in `run`."""
    return ("escalated", "resolve",
            f"{run.folder / CARD_ID / 'resolve.2' / 'result.json'} is not valid JSON: Expecting value: line 1 column 1 "
            "(char 0)")


@pytest.mark.parametrize("given, when, then, launches", [
    pytest.param({}, {}, ("done", None, None), 1,
                 id="a resolver that finishes the merge ends done and verify runs in the worktree"),
    pytest.param({"git": integrate_git(finished(str(WT))), "files": {WT / "a.js": MARKED}}, {},
                 ("escalated", "resolve", MARKERS_LEFT), 2,
                 id="leftover markers are retried once with the gate's feedback then escalate"),
    pytest.param({"git": integrate_git(in_progress(str(WT))), "files": {WT / "a.js": MARKED}}, {},
                 ("escalated", "resolve", NOT_FINISHED), 2,
                 id="a resolved claim without a finished merge is refused by the gate"),
    pytest.param({"plays": {"resolve": [Garbles("not json")]}}, {}, not_json, 2,
                 id="a result that fails the schema twice escalates at resolve"),
    pytest.param({"commands": [(["uv"], RED)]}, {}, ("escalated", "verify", RED_SUITE), 1,
                 id="a clean resolve followed by a red suite escalates at verify"),
    pytest.param({}, {"extra_context": {"conflict_files": ["a.js"]}}, WalkRefused("resolve", NO_MERGE_TIP), 0,
                 id="an extra context without merge_tip is refused before any dispatch"),
])
def test_walk_integrate(given, when, then, launches):
    w = integrating(**given)

    result, run = walked(w, **when)

    assert (outcome(result), resolves(w)) == (then(run) if callable(then) else then, launches)


def test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card():
    w = integrating()

    result, _ = walked(w)

    overlay = {"UNLIT_RUN_ID": "run-1", "UNLIT_CARD_ID": CARD_ID}
    assert (outcome(result), w.fakes.commands.calls) == (
        ("done", None, None), [(["uv", "run", "pytest", "-q"], str(WT), overlay)])


def test_a_clean_integration_runs_its_suite_in_the_worktree():
    w = integrating()

    result, _ = walked(w)

    assert (outcome(result), {cwd for _, cwd, _ in w.fakes.commands.calls}) == (("done", None, None), {str(WT)})


def test_a_retried_resolve_is_briefed_with_the_gates_feedback():
    w = integrating(git=integrate_git(finished(str(WT))), files={WT / "a.js": MARKED})

    result, _ = walked(w)

    briefs = [launch.brief for launch in w.agent.launches]
    assert (outcome(result), len(briefs), briefs[0] != briefs[1]) == (("escalated", "resolve", MARKERS_LEFT), 2, True)
    texts = [brief.read_text(encoding="utf-8") for brief in briefs]
    assert (MARKERS_LEFT in texts[0], MARKERS_LEFT in texts[1]) == (False, True)
