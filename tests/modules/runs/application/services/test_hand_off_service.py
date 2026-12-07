from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_run_detacher import FakeRunDetacher
from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import ClaimedError, DetachRefusedError, RecordsRefusedError

RUN_ID = "20260930T080030Z-0000000b"
TOKEN = "lease-token"
PID = 4242
FILES = RunFiles(Path(f"/data/runs/{RUN_ID}/run.log"), Path(f"/data/runs/{RUN_ID}/report.json"))
PAYLOAD = {"run_id": RUN_ID, "status": "done"}
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
CLAIM = ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW)


class Rig:
    def __init__(self, **records: Any) -> None:
        self.journal: list[tuple] = []
        self.records = FakeRunRecords(self.journal, settled=True, **records)
        self.detacher = FakeRunDetacher(self.journal, pid=PID)
        self.service = HandOffService(self.records, self.detacher)

    def engine(self, answer: dict[str, Any] | BaseException = PAYLOAD):
        def run() -> dict[str, Any]:
            self.journal.append(("engine",))
            if isinstance(answer, BaseException):
                raise answer
            return answer

        return run

    def handed_off(self) -> None:
        with self.records.hold(RUN_ID, ["card:c1"]) as token:
            self.records.hand_off(token)

    def hand_off(self, engine: Any = None) -> dict[str, Any]:
        return self.service.hand_off(
            run_id=RUN_ID, token=TOKEN, files=FILES, engine=self.engine() if engine is None else engine,
        )

    def child(self, answer: dict[str, Any] | BaseException = PAYLOAD) -> None:
        self.service.child(run_id=RUN_ID, token=TOKEN, report=FILES.report, engine=self.engine(answer))


def test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go():
    rig = Rig()
    rig.handed_off()

    payload = rig.hand_off()

    assert (list(payload.items()), rig.journal) == (
        [("run_id", RUN_ID), ("pid", PID), ("log", str(FILES.log)), ("detached", True)],
        [
            ("hold", RUN_ID, ("card:c1",)),
            ("hand_off", TOKEN),
            ("close", TOKEN),
            ("detach", FILES.log),
            ("set_holder", RUN_ID, TOKEN, PID),
            ("go", PID),
        ],
    )


def test_a_refused_detach_releases_the_handed_off_lease_and_raises():
    rig = Rig()
    refused = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
    rig.detacher.refusals["detach"] = refused

    with pytest.raises(DetachRefusedError) as caught:
        rig.hand_off()

    assert (caught.value, rig.journal) == (refused, [("detach", FILES.log), ("release_handed_off", RUN_ID, TOKEN)])


def test_a_failed_holder_update_aborts_the_child_and_releases():
    locked = RuntimeError("database is locked")
    rig = Rig(holder_refusal=locked)

    with pytest.raises(RuntimeError) as caught:
        rig.hand_off()

    assert (caught.value, rig.journal) == (
        locked,
        [
            ("detach", FILES.log),
            ("set_holder", RUN_ID, TOKEN, PID),
            ("abort", PID),
            ("release_handed_off", RUN_ID, TOKEN),
        ],
    )


def test_the_detached_body_is_the_child_of_this_run():
    rig = Rig()
    rig.hand_off()

    rig.detacher.bodies[0]()

    assert rig.journal[3:] == [
        ("adopt", RUN_ID, TOKEN),
        ("engine",),
        ("write_report", FILES.report, ok_report(PAYLOAD)),
        ("release", TOKEN),
    ]


def test_the_child_adopts_runs_the_engine_reports_then_releases():
    rig = Rig()

    rig.child()

    assert (rig.journal, rig.detacher.reports) == (
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, ok_report(PAYLOAD)), ("release", TOKEN)],
        {FILES.report: ok_report(PAYLOAD)},
    )


@pytest.mark.parametrize("error", [
    pytest.param(ValueError("max_concurrent must be at least 1, got 0"), id="a-value-error"),
    pytest.param(ClaimedError(CLAIM, NOW), id="a-claim"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store is busy"), id="a-refused-store"),
])
def test_the_child_reports_a_reported_error_under_the_lease_and_returns(error):
    rig = Rig()

    answer = rig.child(error)

    assert (answer, rig.journal) == (
        None,
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, error_report(error)), ("release", TOKEN)],
    )


def test_a_crashing_child_writes_no_report_and_still_releases():
    rig = Rig()
    bug = RuntimeError("engine bug")

    with pytest.raises(RuntimeError) as caught:
        rig.child(bug)

    assert (caught.value, rig.journal, rig.detacher.reports) == (
        bug, [("adopt", RUN_ID, TOKEN), ("engine",), ("release", TOKEN)], {},
    )


def test_a_refused_adopt_runs_no_engine_and_writes_no_report():
    lost = RuntimeError("the lease is no longer under lease-token")
    rig = Rig(adopt_refusal=lost)

    with pytest.raises(RuntimeError) as caught:
        rig.child()

    assert (caught.value, rig.journal, rig.detacher.reports) == (lost, [("adopt", RUN_ID, TOKEN)], {})


def test_a_refused_report_write_propagates_and_still_releases():
    rig = Rig()
    full = DetachRefusedError("OSError", "[Errno 28] No space left on device")
    rig.detacher.refusals["write_report"] = full

    with pytest.raises(DetachRefusedError) as caught:
        rig.child()

    assert (caught.value, rig.journal) == (
        full,
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, ok_report(PAYLOAD)), ("release", TOKEN)],
    )
