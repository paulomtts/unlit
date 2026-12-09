from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    InvalidWorkflowError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge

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


def test_a_refresh_is_journalled_and_answers_whether_origin_was_fetched():
    fetched, quiet = FakeWorkflowSteps(refreshed=True), FakeWorkflowSteps()
    port: WorkflowSteps = fetched
    other: WorkflowSteps = quiet

    assert (port.refresh_repository(REPO), other.refresh_repository(OTHER), fetched.journal, quiet.journal) == (
        True, False, [("refresh_repository", REPO)], [("refresh_repository", OTHER)],
    )


def test_a_scripted_refresh_failure_is_raised():
    busy = RepositoryBusyError(str(REPO), "the git lock of /w/repo is held by another holder")
    fake = FakeWorkflowSteps(refreshed=busy)
    port: WorkflowSteps = fake

    with pytest.raises(RepositoryBusyError) as raised:
        port.refresh_repository(REPO)

    assert (raised.value is busy, fake.journal) == (True, [("refresh_repository", REPO)])


def test_a_status_write_is_journalled_and_a_scripted_card_failure_is_raised():
    down = CardStatusError("board is down")
    journal: list[tuple] = [("before",)]
    port: WorkflowSteps = FakeWorkflowSteps(journal=journal, status_failures={"c2": down})

    written = port.set_card_status(REPO, "c1", "done")
    with pytest.raises(CardStatusError) as raised:
        port.set_card_status(REPO, "c2", "done")

    assert (written, raised.value is down, journal) == (
        None, True, [("before",), ("set_card_status", REPO, "c1", "done"), ("set_card_status", REPO, "c2", "done")],
    )


def test_a_ref_lookup_is_journalled_and_answers_its_script():
    fake = FakeWorkflowSteps(refs={"refs/heads/m3/a": True, "refs/heads/m3/gone": False})
    port: WorkflowSteps = fake

    assert (port.ref_exists(REPO, "refs/heads/m3/a"), port.ref_exists(REPO, "refs/heads/m3/gone"), fake.journal) == (
        True, False, [("ref_exists", REPO, "refs/heads/m3/a"), ("ref_exists", REPO, "refs/heads/m3/gone")],
    )


def test_a_scripted_ref_failure_is_raised_after_its_lookup_is_journalled():
    broke = WorkflowStepError("fatal: not a git repository")
    fake = FakeWorkflowSteps(refs={"refs/heads/m3/a": broke})
    port: WorkflowSteps = fake

    with pytest.raises(WorkflowStepError) as raised:
        port.ref_exists(REPO, "refs/heads/m3/a")

    assert (raised.value is broke, fake.journal) == (True, [("ref_exists", REPO, "refs/heads/m3/a")])


def test_an_unscripted_ref_lookup_is_a_bug_of_the_test():
    fake = FakeWorkflowSteps()

    with pytest.raises(LookupError) as raised:
        fake.ref_exists(REPO, "refs/heads/m3/x")

    assert (str(raised.value), fake.journal) == (
        "no ref answer scripted for 'refs/heads/m3/x'", [("ref_exists", REPO, "refs/heads/m3/x")],
    )


CHECKS = CheckConfig(commands=["chk --all"], protected=["architecture/"])
FOUND = {
    "clean": False,
    "count": 1,
    "findings": [{"command": "chk --all", "message": "the shim is untested", "file": "shim.py", "line": 3, "rule": None,
                  "fix": None, "hint": None}],
    "detail": "1 finding(s) from the check:\n- shim.py:3: the shim is untested",
    "protected": {},
}


def test_check_answers_its_scripted_verdict_and_journals_its_call():
    verdict = CheckVerdict("findings", FOUND)
    fake = FakeWorkflowSteps(checked=verdict)
    port: WorkflowSteps = fake

    assert (port.check(WT, CHECKS), port.check(OTHER, CHECKS), fake.journal) == (
        verdict, verdict, [("check", WT, CHECKS), ("check", OTHER, CHECKS)],
    )


def test_check_answers_clean_with_an_empty_report_when_nothing_is_scripted():
    port: WorkflowSteps = FakeWorkflowSteps()

    assert port.check(WT, CHECKS) == CheckVerdict(
        "clean", {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {}},
    )


def test_check_raises_a_scripted_refusal_after_journaling_it():
    refused = ValueError("check.run needs an existing absolute worktree directory, got PosixPath('/nowhere')")
    fake = FakeWorkflowSteps(checked=refused)
    port: WorkflowSteps = fake

    with pytest.raises(ValueError, match="check.run needs an existing absolute worktree") as raised:
        port.check(Path("/nowhere"), CHECKS)

    assert (raised.value is refused, fake.journal) == (True, [("check", Path("/nowhere"), CHECKS)])


SCRIPTED_DIGESTS = {"repair": "r", "integrate": "i", "task": "t"}


def test_a_digest_lookup_is_journalled_and_answers_its_script():
    journal: list[tuple] = []
    port: WorkflowSteps = FakeWorkflowSteps(digests=SCRIPTED_DIGESTS, journal=journal)

    assert (port.workflow_digests(3, {"steps": []}), journal) == (
        {"task": "t", "integrate": "i", "repair": "r"}, [("workflow_digests", 3, {"steps": []})],
    )


@pytest.mark.parametrize("max_fixes, task_edits, names", [
    pytest.param(None, None, ["task", "integrate"], id="no cap and no flow: task and integrate"),
    pytest.param(2, None, ["task", "integrate", "repair"], id="a cap adds repair"),
    pytest.param(None, {"remove": ["spec"]}, ["task", "integrate"], id="a flow with no cap: task and integrate"),
    pytest.param(1, {"remove": ["spec"]}, ["task", "integrate", "repair"], id="a flow with a cap adds repair"),
])
def test_the_fake_answers_the_workflows_the_adapter_answers(max_fixes, task_edits, names):
    port: WorkflowSteps = FakeWorkflowSteps(digests=SCRIPTED_DIGESTS)

    assert list(port.workflow_digests(max_fixes, task_edits)) == names


def test_a_digest_the_port_answers_but_the_test_did_not_script_is_a_bug_of_the_test():
    fake = FakeWorkflowSteps(digests={"task": "t", "integrate": "i"})

    with pytest.raises(LookupError) as raised:
        fake.workflow_digests(2, None)

    assert str(raised.value) == "no digest scripted for repair"


def test_a_scripted_digest_refusal_is_raised_after_the_call_is_journalled():
    refused = InvalidWorkflowError([("steps[0]", "names no step"), ("", "phase 'x': bad")])
    fake = FakeWorkflowSteps(digests=refused)
    port: WorkflowSteps = fake

    with pytest.raises(InvalidWorkflowError) as raised:
        port.workflow_digests(None, {"steps": ["nope"]})

    assert (raised.value is refused, fake.journal) == (True, [("workflow_digests", None, {"steps": ["nope"]})])


def test_unscripted_digests_are_a_bug_of_the_test():
    fake = FakeWorkflowSteps()
    port: WorkflowSteps = fake

    with pytest.raises(LookupError) as raised:
        port.workflow_digests(None, None)

    assert (str(raised.value), fake.journal) == ("no digests scripted", [("workflow_digests", None, None)])
