"""The rollup group of the steps seam: `set_status` against a real `brd` board, and the pure status computation."""

from tests.scenario.steps_builders import (
    CASE,
    board,
    call,
    card,
    case,
    contains,
    equals,
    err,
    holding,
    lacks,
    new_card,
    obs,
    one_shot,
    ret,
    status,
)

B = f"{CASE}/b"
"""The case's board folder."""

BOARD = {"board": True}
"""The observation of every card's status."""

DEPTH = 16
"""The pin's `rollup.MAX_ANCESTRY_DEPTH`."""

STATUSES = ("todo", "blocked", "in_progress", "done", "merged", "canceled", "archived")
"""Every status a `rolled_up` entry could carry."""

TERMINALS = ("merged", "canceled", "archived")
"""The terminal statuses `brd` accepts, the pin's parametrize ids of the terminal-card rows."""


def rollup(name: str, do: list[dict], expect: list[str], checks: list[dict], observe: dict | None = None) -> dict:
    """One rollup case."""
    return case("rollup", name, do, expect, checks, observe)


def put(name: str, value: str) -> dict:
    """`set_status(card=<card:name>, status=value, repo_dir=<case>/b)`."""
    return call("set_status", card=card(name), status=value, repo_dir=B)


def entry(name: str, value: str) -> dict:
    """One `rolled_up` entry: the card named `name` and the status written."""
    return {"card": card(name), "status": value}


def result(name: str, value: str, *rolled: dict) -> dict:
    """What `set_status` returns for the card named `name`."""
    return {"card": card(name), "status": value, "rolled_up": list(rolled)}


def shown(name: str, value: str) -> dict:
    """The board shows the card named `name` with `value`."""
    return equals(obs("board", name), value)


def chain() -> list[dict]:
    """The pin's chain of `DEPTH + 2` cards `L0`..`L17`, titled `Level <n>`, each the parent of the next."""
    return [new_card("L0", "Level 0")] + [new_card(f"L{level}", f"Level {level}", f"L{level - 1}") for level in range(1, DEPTH + 2)]


def pure(name: str, function: str, rows: list[tuple[object, object]], parameter: str = "children_statuses") -> dict:
    """A case of pure calls of `function`, one per `(argument, value it returns)` row."""
    return rollup(name, [call(function, **{parameter: argument}) for argument, _ in rows], ["returned"] * len(rows),
                  [equals(ret(index), value) for index, (_, value) in enumerate(rows)])


def terminal_card(terminal: str) -> dict:
    """The pin's 846 row for `terminal`, on the real board."""
    do = [board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("T", "t", "S"), status("M", "in_progress"),
          status("S", "in_progress"), status("T", terminal), put("T", "done")]
    return rollup(f"set_status_never_overwrites_a_terminal_card_{terminal}", do, ["returned"],
                  [shown("T", terminal), equals(ret(0, "status"), terminal)], BOARD)


def terminal_parent(terminal: str) -> dict:
    """The pin's 855 row for `terminal`, on the real board."""
    do = [board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("T", "t", "S"), status("M", "in_progress"),
          status("S", terminal), put("T", "done")]
    return rollup(f"rollup_never_overwrites_a_terminal_parent_{terminal}", do, ["returned"],
                  [shown("S", terminal), *[lacks(ret(0, "rolled_up"), entry("S", value)) for value in STATUSES]], BOARD)


MILESTONE_3 = [
    board(B), new_card("M", "Milestone 3"), new_card("S", "Run a milestone", "M"), new_card("T", "Extract the shared driver", "S"),
    new_card("U", "Roll status up the ancestors", "S"),
]
"""The pin's Milestone 3 board: M, its story S, and S's subtasks T and U."""

MILESTONE_4 = [
    board(B), new_card("M", "Milestone 4"), new_card("S", "Serialize the shared resources", "M"),
    new_card("T", "Serialize board writes", "S"),
]
"""The pin's Milestone 4 board: M, its story S, and S's subtask T."""

ROLLUP_CASES: list[dict] = [
    rollup("set_status_really_changes_the_card_on_the_board", [
        board(B), new_card("M", "Milestone 2"), new_card("S", "Close the seams the wiring test found", "M"),
        new_card("T", "Implement the rollup.set_status step", "S"), put("T", "in_progress"),
    ], ["returned"], [
        shown("T", "in_progress"),
        equals(ret(0), result("T", "in_progress", entry("S", "in_progress"), entry("M", "in_progress"))),
        shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("a_second_identical_call_is_a_harmless_no_op", [
        board(B), new_card("T", "Implement the rollup.set_status step"), put("T", "done"), put("T", "done"),
    ], ["returned", "returned"], [
        equals(ret(1), result("T", "done")), equals(ret(0), result("T", "done")), shown("T", "done"),
    ], BOARD),
    rollup("a_later_call_with_a_different_status_overwrites", [
        board(B), new_card("T", "Implement the rollup.set_status step"), put("T", "in_progress"), put("T", "done"),
    ], ["returned", "returned"], [equals(ret(1), result("T", "done")), shown("T", "done")], BOARD),
    rollup("a_nonexistent_card_raises_board_error", [
        board(B), call("set_status", card="deadbeef", status="done", repo_dir=B),
    ], ["raised:BoardError"], []),
    rollup("an_empty_card_id_raises_board_error", [
        board(B), call("set_status", card="", status="done", repo_dir=B),
    ], ["raised:BoardError"], []),
    rollup("the_first_subtask_going_in_progress_starts_story_and_milestone", [*MILESTONE_3, put("T", "in_progress")], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("S", "in_progress"), entry("M", "in_progress")]),
        shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("the_last_subtask_going_done_marks_story_and_milestone_done", [
        *MILESTONE_3, status("T", "done"), status("U", "in_progress"), status("S", "in_progress"), status("M", "in_progress"),
        put("U", "done"), put("U", "done"),
    ], ["returned", "returned"], [
        equals(ret(0), result("U", "done", entry("S", "done"), entry("M", "done"))),
        shown("S", "done"), shown("M", "done"),
        equals(ret(1), result("U", "done")),
    ], BOARD),
    rollup("a_stale_grandparent_is_repaired_past_a_correct_parent", [
        *MILESTONE_3, status("T", "in_progress"), status("S", "in_progress"), put("T", "in_progress"),
    ], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("M", "in_progress")]), shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("a_card_with_no_parent_rolls_nothing_up", [
        board(B), new_card("L", "A card with no parent"), put("L", "in_progress"),
    ], ["returned"], [equals(ret(0), result("L", "in_progress"))]),
    rollup("a_blocked_sibling_counts_as_todo_when_rolling_up", [
        board(B), new_card("S", "Run a milestone"), new_card("T", "Extract the shared driver", "S"),
        new_card("U", "Roll status up the ancestors", "S", blocked_by=("T",)), status("S", "in_progress"), put("T", "todo"),
    ], ["returned"], [
        shown("U", "blocked"), equals(ret(0, "rolled_up"), [entry("S", "todo")]), shown("S", "todo"),
    ], BOARD),
    rollup("a_parent_reported_blocked_is_not_rewritten_to_todo", [
        board(B), new_card("M", "Milestone 3"), new_card("E", "An earlier story", "M"),
        new_card("S", "A story waiting on the earlier one", "M", blocked_by=("E",)),
        new_card("T", "A subtask of the waiting story", "S"), put("T", "todo"),
    ], ["returned"], [shown("S", "blocked"), equals(ret(0, "rolled_up"), [])], BOARD),
    rollup("the_walk_is_capped_at_sixteen_ancestors", [board(B), *chain(), put(f"L{DEPTH}", "in_progress"), put(f"L{DEPTH + 1}", "done")],
           ["returned", "raised:BoardError"], [
        equals(ret(0, "rolled_up"), [entry(f"L{level}", "in_progress") for level in reversed(range(DEPTH))]),
        contains(err(1, "message"), "exceeded maximum ancestry depth"),
        shown(f"L{DEPTH + 1}", "done"),
    ], BOARD),
    rollup("the_whole_rollup_walk_runs_under_the_board_lock", [*MILESTONE_4, put("T", "done")], ["returned"], [
        equals(ret(0, "card"), card("T")),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    rollup("the_card_write_and_whole_walk_are_one_critical_section", [*MILESTONE_4, put("T", "done")], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("S", "done"), entry("M", "done")]),
    ]),
    rollup("a_failed_rollup_releases_the_board_lock", [
        board(B), call("set_status", card="deadbeef", status="done", repo_dir=B), *chain(), put(f"L{DEPTH + 1}", "done"),
    ], ["raised:BoardError", "raised:BoardError"], [
        contains(err(1, "message"), "exceeded maximum ancestry depth"),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    rollup("rollup_reenters_a_board_lock_its_own_thread_already_holds", [
        board(B), new_card("S", "Serialize the shared resources"), new_card("T", "Serialize board writes", "S"),
        holding("board", B, [put("T", "done")], same_thread=True),
    ], ["returned"], [equals(obs("finished", 0), True), equals(ret(0), result("T", "done", entry("S", "done")))]),
    rollup("a_nested_rollup_walk_runs_every_brd_call_under_one_flock", [
        board(B), new_card("M", "Milestone 10"), new_card("S", "Process-wide locks", "M"),
        new_card("T", "Put board writes under the lock", "S"), new_card("U", "A sibling subtask", "S"), put("T", "done"),
    ], ["returned"], [
        equals(ret(0), result("T", "done", entry("S", "in_progress"), entry("M", "in_progress"))),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    pure("stored_status_flattens_blocked_to_todo", "stored_status",
         [("blocked", "todo"), ("todo", "todo"), ("in_progress", "in_progress"), ("done", "done")], parameter="status"),
    pure("rollup_status_is_none_without_children", "rollup_status", [([], None)]),
    pure("rollup_status_is_todo_when_every_child_is_todo", "rollup_status", [(["todo", "todo"], "todo")]),
    pure("rollup_status_counts_blocked_children_as_todo", "rollup_status", [(["todo", "blocked"], "todo"), (["blocked"], "todo")]),
    pure("rollup_status_is_done_when_every_child_is_done", "rollup_status", [(["done", "done"], "done")]),
    pure("rollup_status_is_in_progress_by_progress_not_least_advanced", "rollup_status", [
        (["done", "todo"], "in_progress"), (["done", "blocked"], "in_progress"), (["in_progress"], "in_progress"),
        (["todo", "in_progress", "done"], "in_progress"),
    ]),
    pure("rollup_status_accepts_a_generator", "rollup_status", [(one_shot("done", "done"), "done")]),
    pure("rollup_status_counts_merged_children_as_done", "rollup_status", [
        (["merged", "merged"], "done"), (["merged", "done"], "done"), (["MERGED", "Done"], "done"), (["merged", "todo"], "in_progress"),
    ]),
    *[pure(f"rollup_status_ignores_out_of_play_children_{dead}", "rollup_status", [
        ([dead, "done"], "done"), ([dead, "merged"], "done"), ([dead, "todo"], "todo"), ([dead, "done", "todo"], "in_progress"),
        ([dead, "in_progress"], "in_progress"),
    ]) for dead in ("canceled", "archived", "CANCELED")],
    *[pure(f"rollup_status_writes_nothing_when_every_child_is_out_of_play_{dead}", "rollup_status", [([dead, dead], None)])
      for dead in ("canceled", "archived")],
    *[terminal_card(terminal) for terminal in TERMINALS],
    *[terminal_parent(terminal) for terminal in TERMINALS],
    rollup("rollup_skips_canceled_siblings_and_treats_merged_as_done", [
        board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("A", "a", "S"), new_card("B", "b", "S"),
        new_card("C", "c", "S"), new_card("D", "d", "S"), status("S", "in_progress"), status("A", "merged"),
        status("B", "canceled"), status("D", "archived"), put("C", "done"),
    ], ["returned"], [
        shown("S", "done"), shown("M", "done"), equals(ret(0, "rolled_up"), [entry("S", "done"), entry("M", "done")]),
    ], BOARD),
]
"""Every rollup case."""
