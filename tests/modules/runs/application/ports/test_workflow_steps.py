from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge

REPO = Path("/w/repo")
OTHER = Path("/w/other")
HEAD = ("symbolic-ref", "--quiet", "--short", "HEAD")
LIST = ("for-each-ref", "--format=%(refname:short)", "refs/heads")


def test_a_scripted_stdout_is_returned_as_it_is():
    port: WorkflowSteps = FakeWorkflowSteps({HEAD: "main\n"})

    assert (port.run_git(REPO, HEAD), port.run_git(REPO, HEAD)) == ("main\n", "main\n")


def test_a_scripted_failure_is_none():
    port: WorkflowSteps = FakeWorkflowSteps({HEAD: None})

    assert port.run_git(REPO, HEAD) is None


def test_every_call_is_recorded_in_order_with_its_repo():
    fake = FakeWorkflowSteps({HEAD: "main\n", LIST: None})

    fake.run_git(REPO, HEAD)
    fake.run_git(OTHER, LIST)
    fake.run_git(REPO, HEAD)

    assert fake.calls == [(REPO, HEAD), (OTHER, LIST), (REPO, HEAD)]


def test_an_unscripted_argv_is_a_bug_of_the_test():
    fake = FakeWorkflowSteps({HEAD: "main\n"})

    with pytest.raises(LookupError) as raised:
        fake.run_git(REPO, ("log",))

    assert (str(raised.value), fake.calls) == ("no git answer scripted for ('log',)", [(REPO, ("log",))])


WT = Path("/w/repo/.claude/worktrees/m7/base")
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("a.py",), already_merged=False)
RED = SuiteVerdict("failed", "verification failed: pytest — exit 1 — 1 failed")
BROKE = WorkflowStepError("fatal: not a git repository")
UNFINISHED = UnfinishedMergeError(str(WT), f"a merge is already in progress in {WT}")
REFUSED = ValueError("verify.run_suite needs an existing absolute worktree directory, got PosixPath('/nowhere')")


def test_each_step_answers_its_script_and_journals_its_call():
    journal: list[tuple] = []
    port: WorkflowSteps = FakeWorkflowSteps(
        refs={"m7/a": True, "m7/gone": False},
        resolved={"MERGE_HEAD": "f" * 40, "ORIG_HEAD": None},
        merges={"m7/b": CLEAN, "m7/c": CONFLICT},
        verdict=RED,
        journal=journal,
    )
    answers = (
        port.ref_exists(REPO, "m7/a"),
        port.ref_exists(REPO, "m7/gone"),
        port.resolve_ref(WT, "MERGE_HEAD"),
        port.resolve_ref(WT, "ORIG_HEAD"),
        port.ensure_worktree("m7/base", "m7/a", WT, REPO),
        port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/b"),
        port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/c"),
        port.verify_suite(WT, ("pytest",), False),
    )
    assert (answers, journal) == (
        (True, False, "f" * 40, None, None, CLEAN, CONFLICT, RED),
        [
            ("ref_exists", REPO, "m7/a"),
            ("ref_exists", REPO, "m7/gone"),
            ("resolve_ref", WT, "MERGE_HEAD"),
            ("resolve_ref", WT, "ORIG_HEAD"),
            ("ensure_worktree", "m7/base", "m7/a", WT, REPO),
            ("merge_tip", REPO, WT, "m7/base", "m7/a", "m7/b"),
            ("merge_tip", REPO, WT, "m7/base", "m7/a", "m7/c"),
            ("verify_suite", WT, ("pytest",), False),
        ],
    )


def test_an_unscripted_verdict_is_verified():
    port: WorkflowSteps = FakeWorkflowSteps()
    assert port.verify_suite(WT, (), True) == SuiteVerdict("verified")


@pytest.mark.parametrize("fake, call, raised", [
    pytest.param(FakeWorkflowSteps(resolved={"MERGE_HEAD": BROKE}), lambda port: port.resolve_ref(WT, "MERGE_HEAD"), BROKE,
                 id="a scripted resolve failure"),
    pytest.param(FakeWorkflowSteps(ensured=BROKE), lambda port: port.ensure_worktree("m7/base", "m7/a", WT, REPO), BROKE,
                 id="a scripted ensure failure"),
    pytest.param(FakeWorkflowSteps(merges={"m7/b": UNFINISHED}),
                 lambda port: port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/b"), UNFINISHED, id="a scripted unfinished merge"),
    pytest.param(FakeWorkflowSteps(verdict=REFUSED), lambda port: port.verify_suite(WT, ("pytest",), False), REFUSED,
                 id="a scripted verify refusal"),
])
def test_a_scripted_exception_is_raised_after_the_call_is_journalled(fake, call, raised):
    with pytest.raises(type(raised)) as caught:
        call(fake)
    assert (caught.value, len(fake.journal)) == (raised, 1)


@pytest.mark.parametrize("call, message", [
    pytest.param(lambda port: port.ref_exists(REPO, "m7/x"), "no ref answer scripted for 'm7/x'", id="an unscripted ref"),
    pytest.param(lambda port: port.resolve_ref(WT, "MERGE_HEAD"), "no resolved ref scripted for 'MERGE_HEAD'",
                 id="an unscripted resolved ref"),
    pytest.param(lambda port: port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/x"), "no merge scripted for 'm7/x'",
                 id="an unscripted tip"),
])
def test_an_unscripted_ref_or_tip_is_a_bug_of_the_test(call, message):
    with pytest.raises(LookupError) as raised:
        call(FakeWorkflowSteps())
    assert str(raised.value) == message
