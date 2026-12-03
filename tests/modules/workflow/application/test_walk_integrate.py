"""Use case: walk the integration of a story through the whole `integrate` workflow, on the real engine over a scripted
launcher and the merge gate's git answers."""

import pytest

from tests.modules.workflow.application.services.integrate_answers import MARKED, finished, in_progress
from tests.modules.workflow.application.services.worktree_answers import WT
from tests.modules.workflow.walk_rig import CARD_ID, INTEGRATE_CONTEXT, RUN, Rig
from unlit.modules.workflow.contract import SubtaskWalked, WalkRefused, WalkSubtaskResult
from unlit.modules.workflow.domain.command_result import CommandResult

RED = CommandResult(1, "", "1 failed\n")
NOT_FINISHED = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete: a merge is still "
                "in progress (MERGE_HEAD exists); commit it. Conflict markers remain in: a.js. The working tree is not "
                "clean: UU a.js.")
MARKERS_LEFT = ("phase 'resolve' gate 'merge_completed_gate' failed: detail=The merge is not complete. Conflict markers "
                "remain in: a.js.")
NOT_JSON = (f"{RUN.folder / CARD_ID / 'resolve.2' / 'result.json'} is not valid JSON: Expecting value: line 1 column 1 "
            "(char 0)")
RED_SUITE = ("phase 'verify' gate 'verification_passed_gate' failed: blocked=verification, detail=verification failed: "
             "uv run pytest -q — exit 1 — 1 failed")
NO_MERGE_TIP = ("phase 'resolve', parameter 'merge_tip': is declared as an input, but nothing in the context supplies it "
                "(it reads the context key 'merge_tip'; the context has: base, base_branch, branch, card, card_details, "
                "commands, conflict_files, feedback, parent_story_details, repo_dir, repo_documents, worktree)")


def outcome(result: WalkSubtaskResult | None) -> object:
    """A `SubtaskWalked` as its summary's `(status, failed_phase, detail)`; any other result as it is."""
    if isinstance(result, SubtaskWalked):
        return (result.summary.status, result.summary.failed_phase, result.summary.detail)
    return result


@pytest.mark.parametrize("given, when, then, launches", [
    pytest.param({}, {}, ("done", None, None), 1,
                 id="a resolver that finishes the merge ends done and verify runs in the worktree"),
    pytest.param({"git": finished(), "worktree_files": {"a.js": MARKED}}, {}, ("escalated", "resolve", MARKERS_LEFT), 2,
                 id="leftover markers are retried once with the gate's feedback then escalate"),
    pytest.param({"git": in_progress(), "worktree_files": {"a.js": MARKED}}, {},
                 ("escalated", "resolve", NOT_FINISHED), 2,
                 id="a resolved claim without a finished merge is refused by the gate"),
    pytest.param({"results": {"resolver": ["not json"]}}, {}, ("escalated", "resolve", NOT_JSON), 2,
                 id="a result that fails the schema twice escalates at resolve"),
    pytest.param({"suite": RED}, {}, ("escalated", "verify", RED_SUITE), 1,
                 id="a clean resolve followed by a red suite escalates at verify"),
    pytest.param({}, {"extra_context": {"conflict_files": ["a.js"]}}, WalkRefused("resolve", NO_MERGE_TIP), 0,
                 id="an extra context without merge_tip is refused before any dispatch"),
])
def test_walk_integrate(given, when, then, launches):
    rig = Rig(**given)

    walked = rig.walk(**({"workflow": "integrate", "extra_context": INTEGRATE_CONTEXT} | when))

    assert (outcome(walked.result), rig.launcher.count("resolver")) == (then, launches)


def test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card():
    rig = Rig()

    walked = rig.walk(workflow="integrate", extra_context=INTEGRATE_CONTEXT)

    overlay = {"UNLIT_RUN_ID": RUN.run_id, "UNLIT_CARD_ID": CARD_ID}
    assert (walked.summary.status, rig.runner.calls) == ("done", [(["uv", "run", "pytest", "-q"], WT, overlay)])


def test_a_clean_integration_runs_its_suite_in_the_worktree():
    rig = Rig()

    walked = rig.walk(workflow="integrate", extra_context=INTEGRATE_CONTEXT)

    assert (walked.summary.status, {cwd for _, cwd, _ in rig.runner.calls}) == ("done", {WT})


def test_a_retried_resolve_is_briefed_with_the_gates_feedback():
    rig = Rig(git=finished(), worktree_files={"a.js": MARKED})

    walked = rig.walk(workflow="integrate", extra_context=INTEGRATE_CONTEXT)

    assert walked.summary.status == "escalated"
    assert (MARKERS_LEFT in rig.launcher.prompts[0], MARKERS_LEFT in rig.launcher.prompts[1]) == (False, True)
