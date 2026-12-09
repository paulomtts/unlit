"""Integration: the checked `task` workflow, its `check`, `fix` and `recheck` phases between `review` and `verify`, and the
`repair` workflow of `fix` then `recheck`."""

import pytest

from tests.modules.workflow.application.services.declared_workflows import declared, role_files
from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Retry, Step
from unlit.modules.workflow.domain.results import FixResult

BUILT = declared()
TASK = BUILT.service.task()
CHECKED = BUILT.service.task(2)
CHECKED_NAMES = (
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "check", "fix", "recheck", "verify", "mark_done",
)
FIX_INPUTS = ("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback")


def test_the_checked_task_has_the_three_phases_between_review_and_verify():
    assert CHECKED.name == "task"
    assert CHECKED.phase_names == CHECKED_NAMES
    for phase in CHECKED.phases:
        if phase.name not in ("check", "fix", "recheck"):
            assert phase == TASK.phase(phase.name)


def test_the_check_step_skips_to_verify_when_clean():
    phase = CHECKED.phase("check")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.checks.run
    assert phase.when is check_is_clean
    assert phase.skip_to == "verify"
    assert phase.gates == ()
    assert dict(phase.args) == {}
    assert phase.on_fail is None
    assert phase.best_effort is False
    assert CHECKED.skipped_between("check", "verify") == ("fix", "recheck")


def test_the_fix_phase_is_the_fixer_judged_by_the_two_gates():
    phase = CHECKED.phase("fix")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "fixer"
    assert phase.inputs == FIX_INPUTS
    assert phase.result is FixResult
    assert phase.gates == (BUILT.checks.protected_untouched_gate, BUILT.checks.fix_committed_gate)
    assert phase.retry == Retry(2, ("schema_invalid",))
    assert phase.timeout == agent_timeout(30)
    assert phase.on_fail is None
    assert phase.writes is None


@pytest.mark.parametrize("cap, goto", [
    pytest.param(2, Goto("fix", 1), id="a cap of 2 loops back once"),
    pytest.param(5, Goto("fix", 4), id="a cap of 5 loops back four times"),
])
def test_the_recheck_step_loops_back_to_fix_below_the_cap(cap, goto):
    phase = BUILT.service.task(cap).phase("recheck")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.checks.run
    assert phase.gates == (no_findings_gate, BUILT.checks.fix_committed_gate)
    assert phase.on_fail == goto
    assert phase.when is None
    assert phase.skip_to is None
    assert phase.best_effort is False
    assert dict(phase.args) == {}


def test_a_cap_of_one_gives_recheck_no_loop():
    assert BUILT.service.task(1).phase("recheck").on_fail is None


@pytest.mark.parametrize("cap", [
    pytest.param(1, id="cap 1"),
    pytest.param(2, id="cap 2"),
    pytest.param(5, id="cap 5"),
])
def test_the_checked_workflows_pass_the_check(cap):
    assert BUILT.service.check(BUILT.service.task(cap)) is None


def test_a_missing_fixer_bundle_refuses_the_checked_task_at_fix():
    service = declared(role_files(fixer=None)).service
    assert service.check(service.task()) is None
    with pytest.raises(WorkflowError) as refused:
        service.check(service.task(2))
    assert refused.value.phase == "fix"


def test_each_cap_has_its_own_digest():
    digests = [BUILT.service.task(cap).digest() for cap in (None, 1, 2, 3)]
    assert len(set(digests)) == 4
    assert BUILT.service.task(2) == CHECKED
    assert BUILT.service.task(2).digest() == CHECKED.digest()


def test_repair_is_fix_then_recheck():
    repair = BUILT.service.repair(3)
    task = BUILT.service.task(3)
    assert repair.name == "repair"
    assert repair.phases == (task.phase("fix"), task.phase("recheck"))


def test_a_cap_of_one_gives_repair_s_recheck_no_loop():
    assert BUILT.service.repair(1).phase("recheck").on_fail is None
    assert BUILT.service.repair(2).phase("recheck").on_fail == Goto("fix", 1)


@pytest.mark.parametrize("cap", [
    pytest.param(1, id="repair with cap 1"),
    pytest.param(2, id="repair with cap 2"),
])
def test_the_repair_workflow_passes_the_check(cap):
    assert BUILT.service.check(BUILT.service.repair(cap)) is None


def test_a_missing_fixer_bundle_refuses_repair_at_fix():
    service = declared(role_files(fixer=None)).service
    with pytest.raises(WorkflowError) as refused:
        service.check(service.repair(2))
    assert refused.value.phase == "fix"


def test_each_repair_cap_has_its_own_digest_apart_from_the_task_s():
    task_digests = {BUILT.service.task(cap).digest() for cap in (None, 1, 2, 3)}
    repair_digests = {BUILT.service.repair(cap).digest() for cap in (1, 2)}
    assert len(repair_digests) == 2
    assert repair_digests.isdisjoint(task_digests)
    assert BUILT.service.repair(2) == BUILT.service.repair(2)
    assert BUILT.service.repair(2).digest() == BUILT.service.repair(2).digest()


def test_the_checked_digests_are_pinned():
    service = BUILT.service
    assert service.task(1).digest() == "a44ba900f077e2b2171be5a802fbbf30bec791b3e0e7e0c2af01d21df3a8725b"
    assert service.task(2).digest() == "cb1cd3fdab5f155740e4a183a6fa59c103647f6699e8cfbd418fe613bc40cefc"
    assert service.repair(1).digest() == "1c15a10dd1f45ce8ffcc4cbb45e011f8e3fb148242bb4be0963e5c4c6eac2cbc"
    assert service.repair(2).digest() == "17e83a271bc2d69e3be1dd4fec0df044c32dde92517448fb2742bceabe41c82c"
