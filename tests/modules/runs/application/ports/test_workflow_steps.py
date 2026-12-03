from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps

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
