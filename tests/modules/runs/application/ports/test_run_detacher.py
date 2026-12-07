from pathlib import Path

import pytest

from tests.fakes.fake_run_detacher import FakeRunDetacher
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError

RUN_ID = "20260930T080030Z-00000001"
STEM = "20260930T080030Z-abc"
REFUSED = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")


def body() -> None:
    raise AssertionError("no body runs unless a test calls it")


def test_a_run_log_is_named_in_the_runs_folder():
    journal: list[tuple] = [("before",)]
    port: RunDetacher = FakeRunDetacher(journal, folder=Path("/d"))

    files = port.open_run_log(RUN_ID)

    assert (files, journal) == (
        RunFiles(Path(f"/d/runs/{RUN_ID}/run.log"), Path(f"/d/runs/{RUN_ID}/report.json")),
        [("before",), ("open_run_log", RUN_ID)],
    )


def test_a_board_log_is_named_in_the_boards_folder():
    fake = FakeRunDetacher()
    port: RunDetacher = fake

    files = port.open_board_log(STEM)

    assert (files, fake.journal) == (
        RunFiles(Path(f"/data/boards/{STEM}.log"), Path(f"/data/boards/{STEM}.report.json")),
        [("open_board_log", STEM)],
    )


def test_a_taken_stem_raises_board_log_exists_naming_the_existing_log():
    fake = FakeRunDetacher(taken={STEM})
    port: RunDetacher = fake

    with pytest.raises(BoardLogExistsError) as caught:
        port.open_board_log(STEM)

    assert (caught.value.log, fake.journal) == (Path(f"/data/boards/{STEM}.log"), [("open_board_log", STEM)])


def test_a_report_is_kept_by_its_path():
    fake = FakeRunDetacher()
    port: RunDetacher = fake
    report = Path(f"/data/runs/{RUN_ID}/report.json")

    port.write_report(report, '{"ok":true}')

    assert (fake.reports, fake.journal) == ({report: '{"ok":true}'}, [("write_report", report, '{"ok":true}')])


def test_a_detached_child_keeps_its_body_and_journals_go_and_abort_with_its_pid():
    fake = FakeRunDetacher(pid=77)
    port: RunDetacher = fake
    log = Path("/data/runs/r1/run.log")

    child = port.detach(body, log)
    child.go()
    child.abort()

    assert (child.pid, fake.bodies, fake.journal) == (77, [body], [("detach", log), ("go", 77), ("abort", 77)])


@pytest.mark.parametrize("method, call, entry", [
    pytest.param("open_run_log", lambda port: port.open_run_log(RUN_ID), ("open_run_log", RUN_ID), id="open_run_log"),
    pytest.param("open_board_log", lambda port: port.open_board_log(STEM), ("open_board_log", STEM),
                 id="open_board_log"),
    pytest.param("write_report", lambda port: port.write_report(Path("/r.json"), "x"),
                 ("write_report", Path("/r.json"), "x"), id="write_report"),
    pytest.param("detach", lambda port: port.detach(body, Path("/run.log")), ("detach", Path("/run.log")),
                 id="detach"),
])
def test_a_refusal_is_raised_after_its_entry_is_appended(method, call, entry):
    fake = FakeRunDetacher(refusals={method: REFUSED})

    with pytest.raises(DetachRefusedError) as caught:
        call(fake)

    assert (caught.value, fake.journal, fake.reports, fake.bodies) == (REFUSED, [entry], {}, [])
