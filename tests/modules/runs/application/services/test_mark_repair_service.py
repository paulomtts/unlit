import json
from collections.abc import Callable

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import CardSeed, Wired, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.domain.models import Run

GONE = a_card_uuid("ffffffff")
BOARD = [
    CardSeed("1", status="in_progress"),
    CardSeed("11", parent="1", status="done"),
    CardSeed("12", parent="1", status="in_progress"),
]
CHAIN = [
    CardSeed("A0"),
    *[CardSeed(f"A{n}", parent=f"A{n - 1}") for n in range(1, 17)],
    CardSeed("S", parent="A16", status="in_progress"),
]


def a_repair(w: Wired) -> MarkRepairService:
    ports = w.app.ports.runs
    ports.records.locate(w.repository)
    return MarkRepairService(ports.records, ports.board, ports.steps)


def the_run(w: Wired, last: str = "started") -> Run:
    return a_run([a_story_run(w.ids["1"], [a_subtask_run(w.ids["11"], "done"), a_subtask_run(w.ids["12"], last)])])


def warnings_of(w: Wired) -> list[tuple[str, str | None, str | None, str]]:
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT story_id, card_id, payload FROM events WHERE kind = 'warning' ORDER BY seq",
        ).fetchall()
    return [
        (json.loads(row["payload"])["code"], row["story_id"], row["card_id"], json.loads(row["payload"])["text"])
        for row in rows
    ]


def a_board(cards: list[CardSeed], run_of: Callable[[Wired], Run]) -> Wired:
    w = wired(cards=cards)
    run = run_of(w)
    records = w.app.ports.runs.records
    records.locate(w.repository)
    with records.hold(run.id, ()):
        records.record_run(run)
        for story in run.stories:
            records.record_story(story)
            for subtask in story.subtasks:
                records.record_subtask(story.card_id, subtask)
    return w


def test_a_missed_done_mark_is_written_rolled_up_and_recorded():
    w = a_board(BOARD, the_run)
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        w.app.ports.runs.records.record_subtask(w.ids["1"], a_subtask_run(w.ids["12"], "done"))
        answered = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    warning = f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"
    assert (answered, w.statuses(), warnings_of(w)) == (
        [warning], {"1": "done", "11": "done", "12": "done"}, [("mark_repaired", w.ids["1"], w.ids["12"], warning)],
    )


def test_a_second_repair_writes_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        first = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)
        second = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (len(first), second, w.statuses(), [code for code, _, _, _ in warnings_of(w)]) == (
        1, [], {"1": "done", "11": "done", "12": "done"}, ["mark_repaired"],
    )


def test_a_board_that_refuses_again_is_a_warning():
    w = a_board(CHAIN, lambda w: a_run([a_story_run(w.ids["A16"], [a_subtask_run(w.ids["S"], "done")])]))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = repair.repair(w.ids["A16"], [w.ids["S"]], REPO, run_id=run_id)

    warning = f"could not re-apply the mark 'done' on {w.ids['S']}: exceeded maximum ancestry depth"
    assert (answered, warnings_of(w)) == ([warning], [("mark_not_repaired", w.ids["A16"], w.ids["S"], warning)])


def test_a_repair_with_no_run_held_still_writes_and_warns():
    w = a_board(BOARD, lambda w: the_run(w, "done"))

    answered = a_repair(w).repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=a_run().id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == (
        [f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"], "done", [],
    )


def test_a_card_gone_from_the_board_is_left_out():
    w = a_board(BOARD, lambda w: a_run([a_story_run(w.ids["1"], [
        a_subtask_run(GONE, "done"), a_subtask_run(w.ids["12"], "done"),
    ])]))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).repair(w.ids["1"], [GONE, w.ids["12"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"]) == (
        [f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"], "done",
    )


def test_a_story_the_record_lacks_reads_and_writes_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    repair = a_repair(w)

    answered = (
        repair.repair(w.ids["1"], [w.ids["12"]], REPO, run_id="20261006T120000Z-00000000"),
        repair.repair(w.ids["12"], [w.ids["12"]], REPO, run_id=a_run().id),
    )

    assert (answered, w.statuses()["12"], warnings_of(w)) == (([], []), "in_progress", [])


def test_finish_writes_done_over_in_progress_and_records_the_notice():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    warning = f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"
    assert (answered, w.statuses(), warnings_of(w)) == (
        [warning], {"1": "done", "11": "done", "12": "done"}, [("mark_repaired", w.ids["1"], w.ids["12"], warning)],
    )


def test_finish_leaves_a_built_card_a_person_set_to_todo():
    cards = [
        CardSeed("1", status="in_progress"),
        CardSeed("11", parent="1", status="done"),
        CardSeed("12", parent="1", status="todo"),
    ]
    w = a_board(cards, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == ([], "todo", [])


def test_finish_reads_no_card_it_was_not_given():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == ([], "in_progress", [])


def test_finish_a_second_time_writes_and_records_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        first = repair.finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)
        second = repair.finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (len(first), second, w.statuses(), [code for code, _, _, _ in warnings_of(w)]) == (
        1, [], {"1": "done", "11": "done", "12": "done"}, ["mark_repaired"],
    )


def test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked():
    w = a_board([*CHAIN, CardSeed("T", parent="A0", status="in_progress")], lambda w: a_run([a_story_run(
        w.ids["A16"], [a_subtask_run(w.ids["S"], "done"), a_subtask_run(w.ids["T"], "done")],
    )]))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["A16"], [w.ids["S"], w.ids["T"]], REPO, run_id=run_id)

    refused = f"could not re-apply the mark 'done' on {w.ids['S']}: exceeded maximum ancestry depth"
    marked = f"re-applied the mark 'done' on {w.ids['T']}: the board said 'in_progress'"
    assert (answered, w.statuses()["T"], warnings_of(w)) == (
        [refused, marked], "done",
        [
            ("mark_not_repaired", w.ids["A16"], w.ids["S"], refused),
            ("mark_repaired", w.ids["A16"], w.ids["T"], marked),
        ],
    )
