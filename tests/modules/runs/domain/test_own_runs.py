import pytest

from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns


def a_run(id: str, milestone: str = "m1", prefix: str = "p", status: str = "done", live: bool = False) -> OwnRun:
    return OwnRun(id=id, milestone_id=milestone, branch_prefix=prefix, status=status, live=live)


@pytest.mark.parametrize("run, failed", [
    pytest.param(a_run("r", status="done"), False, id="done"),
    pytest.param(a_run("r", status="escalated"), True, id="escalated"),
    pytest.param(a_run("r", status="stopped"), True, id="stopped"),
    pytest.param(a_run("r", status="canceled"), True, id="canceled"),
    pytest.param(a_run("r", status="failed"), True, id="failed"),
    pytest.param(a_run("r", status="escalated", live=True), False, id="escalated and still live"),
    pytest.param(a_run("r", status="started", live=True), False, id="started and live"),
    pytest.param(a_run("r", status="started"), False, id="started with no live lease"),
])
def test_a_run_failed_when_it_recorded_an_end_other_than_done(run, failed):
    assert run.failed is failed


@pytest.mark.parametrize("run, abandoned", [
    pytest.param(a_run("r", status="started"), True, id="started with no live lease"),
    pytest.param(a_run("r", status="pending"), True, id="pending with no live lease"),
    pytest.param(a_run("r", status="started", live=True), False, id="started and live"),
    pytest.param(a_run("r", status="escalated"), False, id="escalated"),
    pytest.param(a_run("r", status="done"), False, id="done"),
])
def test_a_run_is_abandoned_when_it_recorded_no_end_and_has_no_live_lease(run, abandoned):
    assert run.abandoned is abandoned


def test_the_newest_run_and_the_newest_live_run_are_read_per_milestone():
    own = OwnRuns((
        a_run("r4", status="escalated"), a_run("r3", "m2", live=True), a_run("r2", live=True), a_run("r1", live=True),
    ))

    assert (own.newest("m1"), own.newest("m3"), own.live()) == (own.runs[0], None, {"m2": "r3", "m1": "r2"})


def test_a_milestone_ran_under_every_prefix_its_own_runs_recorded():
    own = OwnRuns((a_run("r3", prefix="new"), a_run("r2", "m2", "other"), a_run("r1", prefix="old")))

    assert [own.ran_under("m1", prefix) for prefix in ("new", "old", "other")] == [True, True, False]


def test_a_milestone_is_built_when_its_newest_run_did_not_fail_and_is_not_the_run_waited_for():
    own = OwnRuns((
        a_run("r5"), a_run("r4", "m2"), a_run("r3", "m3", status="escalated"), a_run("r2", "m3"),
        a_run("r1", "m4", status="started"),
    ))

    assert (own.built({}), own.built({"m1": "r5", "m2": "r0"})) == ({"m1", "m2", "m4"}, {"m2", "m4"})
