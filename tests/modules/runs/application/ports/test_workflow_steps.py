from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import CardStatusError, RepositoryBusyError, WorkflowStepError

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
