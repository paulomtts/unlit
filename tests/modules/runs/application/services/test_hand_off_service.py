from collections.abc import Callable
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.wired import Wired, wired
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    ClaimHeldError,
    DetachRefusedError,
    LeaseHeldError,
    RecordsRefusedError,
)

RUN_ID = "20260930T080030Z-0000000b"
CLAIMS = ("card:c1",)
PAYLOAD = {"run_id": RUN_ID, "status": "done"}
CLAIM = ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW)
CHILD_PID = 4242
LOST = f"this process lost the lease of run '{RUN_ID}': no process holds it now"


def a_handed_off() -> tuple[Wired, str, RunFiles]:
    w = wired(alive={CHILD_PID: True})
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, CLAIMS) as token:
        records.hand_off(token)
    w.fakes.detacher.pid = CHILD_PID
    return w, token, w.app.ports.runs.detacher.open_run_log(RUN_ID)


def an_engine(answer: dict[str, Any] | BaseException = PAYLOAD) -> tuple[Callable[[], dict[str, Any]], list[str]]:
    ran: list[str] = []

    def run() -> dict[str, Any]:
        ran.append("engine")
        if isinstance(answer, BaseException):
            raise answer
        return answer

    return run, ran


def released(w: Wired) -> bool:
    try:
        with w.app.ports.runs.records.hold(RUN_ID, CLAIMS):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go():
    w, token, files = a_handed_off()
    engine, ran = an_engine()

    payload = w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    holder = w.app.ports.runs.records.live_lease(RUN_ID)
    assert (
        list(payload.items()), [log for _, log in w.fakes.detacher.spawns], w.fakes.detacher.signals,
        holder.pid if holder else None, ran, released(w),
    ) == (
        [("run_id", RUN_ID), ("pid", w.fakes.detacher.pid), ("log", str(files.log)), ("detached", True)],
        [files.log], ["go"], w.fakes.detacher.pid, [], False,
    )


def test_a_refused_detach_releases_the_handed_off_lease_and_raises():
    w, token, files = a_handed_off()
    w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")
    engine, ran = an_engine()

    with pytest.raises(DetachRefusedError) as caught:
        w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    assert ((caught.value.kind, caught.value.message), w.fakes.detacher.signals, ran, released(w)) == (
        ("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [], [], True,
    )


def test_the_detached_body_is_the_child_of_this_run():
    w, token, files = a_handed_off()
    engine, ran = an_engine()
    w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    w.fakes.detacher.spawns[0][0]()

    assert (ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        ["engine"], ok_report(PAYLOAD) + "\n", True,
    )


def test_the_child_adopts_runs_the_engine_reports_then_releases():
    w, token, files = a_handed_off()
    engine, ran = an_engine()

    answer = w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (answer, ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        None, ["engine"], ok_report(PAYLOAD) + "\n", True,
    )


@pytest.mark.parametrize("error", [
    pytest.param(ValueError("max_concurrent must be at least 1, got 0"), id="a-value-error"),
    pytest.param(ClaimedError(CLAIM, NOW), id="a-claim"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store is busy"), id="a-refused-store"),
])
def test_the_child_reports_a_reported_error_under_the_lease_and_returns(error):
    w, token, files = a_handed_off()
    engine, ran = an_engine(error)

    answer = w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (answer, ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        None, ["engine"], error_report(error) + "\n", True,
    )


def test_a_crashing_child_writes_no_report_and_still_releases():
    w, token, files = a_handed_off()
    bug = RuntimeError("engine bug")
    engine, ran = an_engine(bug)

    with pytest.raises(RuntimeError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (caught.value, ran, files.report.exists(), released(w)) == (bug, ["engine"], False, True)


def test_a_refused_adopt_runs_no_engine_and_writes_no_report():
    w, token, files = a_handed_off()
    w.app.ports.runs.records.release_handed_off(RUN_ID, token)
    engine, ran = an_engine()

    with pytest.raises(RecordsRefusedError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert ((caught.value.kind, caught.value.message), ran, files.report.exists()) == (
        ("LeaseLostError", LOST), [], False,
    )


def test_a_refused_report_write_propagates_and_still_releases():
    w, token, files = a_handed_off()
    files.report.mkdir(parents=True)
    engine, ran = an_engine()

    with pytest.raises(DetachRefusedError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (
        caught.value.kind, caught.value.message.startswith("[Errno 21] Is a directory: "),
        caught.value.message.endswith(f" -> '{files.report}'"), ran, released(w),
    ) == ("IsADirectoryError", True, True, ["engine"], True)


def test_a_child_that_may_end_with_its_session_is_warned_of_in_the_answer():
    w, token, files = a_handed_off()
    w.fakes.detacher.warning = "it may end"
    engine, _ran = an_engine()

    payload = w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    assert (payload["warnings"], w.fakes.detacher.signals) == (["it may end"], ["go"])
