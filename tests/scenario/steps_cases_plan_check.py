"""The plan_check group of the steps seam: one case per pin test of `tests/steps/test_plan_check.py`, in pin line order."""

import re

from tests.scenario.steps_builders import (
    CASE,
    call,
    capture,
    case,
    check,
    contains,
    equals,
    err,
    joined,
    lacks,
    mkdir,
    obs,
    path,
    read_runner,
    ret,
    returned_value,
    same_as,
    write,
    write_bytes,
)

G = "plan_check"
"""The group these cases belong to."""

P = f"{CASE}/.claude/plans"
"""The test's plans directory, `<tmp>/.claude/plans`."""

A = "a32af745"
"""The test's card short id."""

MARKER = "<!-- task-pipeline: validated -->"
"""The pin's `VALIDATED_MARKER`."""

UUID = joined(A, "-0322-4a49-9dd9-44630af9632d")
"""The test's `CARD_UUID`, built at call time."""

PLAN = f"{CASE}/task-rows-a32af745.md"
"""The test's `_plan_file` default path."""

NOT_FOUND = {"found": False, "path": "", "validated": False}
"""The answer for no plan."""

PROSE = f"# plan\n\nValidate appends `{MARKER}` here.\n\nstep one\n"
"""The test's plan whose prose quotes the marker."""

REFUSE = read_runner("a32af745.md", 13, "EACCES: permission denied")
"""The test's `refuse` reader for the plan of `A`."""


def F(card: object, plans_dir: object = path(P), read: dict | None = None, **args: object) -> dict:
    """`find_validated_plan(card=card, plans_dir=plans_dir, ...)`; `plans_dir=None` leaves it out."""
    if plans_dir is not None:
        args["plans_dir"] = plans_dir
    return call("find_validated_plan", runner=read, card=card, **args)


def M(plan_path: object, worktree: object = None, with_worktree: bool = False) -> dict:
    """`mark_validated(plan_path=plan_path[, worktree=worktree])`."""
    if with_worktree:
        return call("mark_validated", plan_path=plan_path, worktree=worktree)
    return call("mark_validated", plan_path=plan_path)


def MC(filename: object, expected: bool) -> tuple[dict, bool]:
    """`matches_card(filename, A)` and the boolean the test expects."""
    return call("matches_card", filename=filename, card=A), expected


def plans(files: dict[str, str]) -> list[dict]:
    """The test's `_plans`: each file written under P."""
    return [write(f"{P}/{name}", text) for name, text in files.items()]


def once(text: str) -> str:
    """A regex matching in full any text holding `text` exactly once."""
    quoted = re.escape(text)
    return f"(?s)(?:(?!{quoted}).)*{quoted}(?:(?!{quoted}).)*"


def last_line(text: str) -> str:
    """A regex matching in full any text whose `splitlines()[-1]` is `text`."""
    return f"(?s)(?:.*\\n)?{re.escape(text)}\\n?"


def booleans(name: str, rows: list[tuple[dict, bool]]) -> dict:
    """A case of calls each returning the boolean beside it."""
    return case(G, name, [row[0] for row in rows], ["returned"] * len(rows), [equals(ret(k), row[1]) for k, row in enumerate(rows)])


def found_dict(name: str) -> dict:
    """The answer for a found, validated plan `name` under P."""
    return {"found": True, "path": f"{P}/{name}", "validated": True}


BAD_IDS = ["A32AF745", "42", "zzzzzzzz", "", "not-a-uuid", None, 42, "a32af745\n", {"title": "no id here"}]
"""The test's malformed cards, the mapping with no id last."""

PLAN_CHECK_CASES: list[dict] = [
    booleans("a_plan_matches_when_the_short_id_is_its_final_segment",
             [MC("task-write-rows-a32af745.md", True), MC("task-a32af745.md", True)]),
    booleans("one_cards_plan_never_answers_for_another",
             [MC("task-deadbeefa32af745.md", False), MC("task-rows-a32af746.md", False), MC("task-rows-a32af745-old.md", False)]),
    booleans("only_md_files_match",
             [MC("task-rows-a32af745.txt", False), MC("task-rows-a32af745", False), MC("task-rows-a32af745tmp", False)]),
    booleans("a_missing_or_non_string_filename_matches_nothing", [MC(None, False), MC("", False)]),
    case(G, "the_newest_matching_plan_wins",
         [call("pick_plan", card=A,
               filenames=["2026-01-task-rows-a32af745.md", "2026-08-task-rows-a32af745.md", "task-other-deadbeef.md"])],
         ["returned"], [equals(ret(0), "2026-08-task-rows-a32af745.md")]),
    case(G, "pick_plan_is_none_when_nothing_matches",
         [call("pick_plan", filenames=["task-other-deadbeef.md"], card=A), call("pick_plan", filenames=[], card=A),
          call("pick_plan", filenames=None, card=A)],
         ["returned"] * 3, [equals(ret(0), None), equals(ret(1), None), equals(ret(2), None)]),
    case(G, "a_full_uuid_resolves_through_dag_short_id",
         [*plans({"task-rows-a32af745.md": "# plan\n"}), F(UUID), F(joined(A, "03224a499dd944630af9632d")),
          F(joined(A.upper(), "-0322-4A49-9DD9-44630AF9632D"))],
         ["returned"] * 3,
         [equals(ret(k), {"found": True, "path": f"{P}/task-rows-a32af745.md", "validated": False}) for k in range(3)]),
    case(G, "an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing",
         [F(bad) for bad in BAD_IDS], ["raised:ValueError"] * len(BAD_IDS), []),
    case(G, "neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run", [F(A, plans_dir=None)], ["raised:ValueError"],
         [contains(err(0, "message"), "plans_dir")]),
    case(G, "a_missing_plans_directory_is_a_normal_answer_not_a_failure", [F(A, plans_dir=None, repo_dir=CASE)], ["returned"],
         [equals(ret(0), NOT_FOUND)]),
    case(G, "a_listable_directory_with_no_matching_plan_finds_nothing",
         [*plans({"task-rows-deadbeef.md": "# plan"}), F(A)], ["returned"], [equals(ret(0), NOT_FOUND)]),
    case(G, "validated_only_when_the_marker_is_literally_present",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}\nsteps", "task-rows-deadbeef.md": "# plan\nno marker"}), F(A), F("deadbeef")],
         ["returned"] * 2,
         [equals(ret(0), found_dict("task-rows-a32af745.md")),
          equals(ret(1), {"found": True, "path": f"{P}/task-rows-deadbeef.md", "validated": False})]),
    case(G, "a_plan_that_merely_discusses_the_marker_still_counts",
         [*plans({"task-rows-a32af745.md": f"explains that {MARKER} means signed off"}), F(A)], ["returned"],
         [equals(ret(0, "validated"), True)]),
    case(G, "a_near_miss_marker_is_not_validated",
         [*plans({"task-rows-a32af745.md": (
             "<!-- task-pipeline: Validated -->\n<!--task-pipeline: validated-->\n<!-- task_pipeline: validated -->\n")}),
          F(A)],
         ["returned"], [equals(ret(0, "validated"), False)]),
    case(G, "the_newest_plan_on_disk_decides",
         [*plans({"2026-01-task-rows-a32af745.md": f"# old\n{MARKER}",
                  "2026-08-task-rows-a32af745.md": "# re-planned, not yet signed off"}), F(A)],
         ["returned"], [equals(ret(0, "path"), f"{P}/2026-08-task-rows-a32af745.md"), equals(ret(0, "validated"), False)]),
    case(G, "the_card_may_arrive_as_a_uuid_or_a_mapping",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}"}), F(UUID), F({"id": UUID})], ["returned"] * 2,
         [equals(ret(0, "validated"), True), equals(ret(1, "validated"), True)]),
    case(G, "the_repo_dir_default_finds_the_plans_under_dot_claude",
         [*plans({"task-rows-a32af745.md": f"{MARKER}\n"}), F(A, plans_dir=None, repo_dir=path(CASE))], ["returned"],
         [equals(ret(0, "path"), f"{P}/task-rows-a32af745.md"), equals(ret(0, "validated"), True)]),
    case(G, "an_unreadable_plan_is_found_but_not_validated_and_says_why",
         [*plans({"task-rows-a32af745.md": "# plan"}), F(A, read=REFUSE)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), equals(ret(0, "path"), f"{P}/task-rows-a32af745.md"),
          contains(ret(0, "error"), "EACCES"), contains(ret(0, "error"), f"{P}/task-rows-a32af745.md")]),
    case(G, "a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash",
         [mkdir(P), write_bytes(f"{P}/task-rows-a32af745.md", b"\xff\xfe\x00plan".hex()), F(A)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), contains(ret(0, "error"), "could not read")]),
    case(G, "a_directory_named_like_a_plan_is_unreadable_not_a_crash",
         [mkdir(P), mkdir(f"{P}/task-rows-a32af745.md"), F(A)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), contains(ret(0, "error"), "could not read")]),
    case(G, "a_plans_dir_that_is_a_file_reports_no_plan",
         [write(f"{CASE}/plans", "this is a file"), F(A, plans_dir=path(f"{CASE}/plans"))], ["returned"], [equals(ret(0), NOT_FOUND)]),
    case(G, "a_successful_read_carries_no_error_key",
         [*plans({"task-rows-a32af745.md": MARKER}), F(A)], ["returned"], [check(ret(0, "error"), "absent")]),
    case(G, "the_gate_wants_both_found_and_validated",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}", "task-rows-deadbeef.md": "# plan\nno marker"}),
          F(A), F("deadbeef"), F("cafed00d"), *[call("has_validated_plan", result=returned_value(k)) for k in range(3)]],
         ["returned"] * 6, [equals(ret(3), True), equals(ret(4), False), equals(ret(5), False)]),
    case(G, "the_gate_is_closed_for_an_unreadable_plan",
         [*plans({"task-rows-a32af745.md": MARKER}), F(A, read=REFUSE), call("has_validated_plan", result=returned_value(0))],
         ["returned"] * 2, [equals(ret(1), False)]),
    booleans("the_gate_is_closed_for_anything_that_is_not_a_result_dict",
             [(call("has_validated_plan", result=value), False) for value in (None, {}, "found")]),
    case(G, "marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line",
         [write(PLAN, "# plan\n\nstep one\n"), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), equals(obs("files", PLAN), f"# plan\n\nstep one\n{MARKER}\n"),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "marking_a_plan_twice_leaves_the_bytes_identical",
         [write(PLAN, "# plan\n"), M(path(PLAN)), capture("before", CASE, "hash-object", PLAN), M(path(PLAN)),
          capture("after", CASE, "hash-object", PLAN)],
         ["returned"] * 2,
         [equals(ret(1), {"path": PLAN, "appended": False}), same_as(obs("captured", "after"), obs("captured", "before")),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "a_plan_with_no_trailing_newline_gains_one_before_the_marker",
         [write(PLAN, "# plan\nlast line with no newline"), M(path(PLAN))], ["returned"],
         [equals(obs("files", PLAN), f"# plan\nlast line with no newline\n{MARKER}\n"), lacks(obs("files", PLAN), "newline<!--"),
          check(obs("files", PLAN), "matches", value=last_line(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "a_marked_plan_reads_back_as_validated_through_find_validated_plan",
         [*plans({"2026-09-task-rows-a32af745.md": "# plan\n"}), M(path(f"{P}/2026-09-task-rows-a32af745.md")), F(A)], ["returned"] * 2,
         [equals(ret(1), found_dict("2026-09-task-rows-a32af745.md"))]),
    case(G, "a_relative_plan_path_is_rooted_at_the_worktree",
         [write(f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", "# plan\n"), write(PLAN, "# decoy\n"),
          M("docs/superpowers/plans/task-rows-a32af745.md", path(f"{CASE}/worktree"), with_worktree=True)],
         ["returned"],
         [equals(ret(0), {"path": f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", "appended": True}),
          contains(obs("files", f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md"), MARKER),
          equals(obs("files", PLAN), "# decoy\n")],
         observe={"files": [f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", PLAN]}),
    *[case(G, f"a_relative_plan_path_without_a_worktree_is_a_caller_bug_{row}",
           [write(PLAN, "# plan\n"), M("docs/superpowers/plans/x.md", worktree, with_worktree=True)], ["raised:ValueError"],
           [contains(err(0, "message"), "worktree"), equals(obs("files", PLAN), "# plan\n")],
           observe={"files": [PLAN]})
      for row, worktree in (("none", None), ("empty", ""), ("blank", "   "))],
    case(G, "a_missing_plan_file_is_not_swallowed", [M(path(f"{CASE}/nothing-here-a32af745.md"))], ["raised:FileNotFoundError"], []),
    case(G, "a_plan_whose_prose_mentions_the_marker_is_left_untouched",
         [write(PLAN, PROSE), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": False}), equals(obs("files", PLAN), PROSE),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "an_empty_plan_becomes_exactly_the_marker_line",
         [write(PLAN, ""), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), equals(obs("files", PLAN), f"{MARKER}\n")],
         observe={"files": [PLAN]}),
    case(G, "a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched",
         [write_bytes(PLAN, b"# plan\n\xff\xfe not utf-8\n".hex(" ")), capture("before", CASE, "hash-object", PLAN), M(path(PLAN)),
          capture("after", CASE, "hash-object", PLAN)],
         ["raised:UnicodeDecodeError"], [same_as(obs("captured", "after"), obs("captured", "before"))]),
    case(G, "an_absolute_plan_path_ignores_the_worktree",
         [write(PLAN, "# plan\n"), mkdir(f"{CASE}/elsewhere"), M(path(PLAN), path(f"{CASE}/elsewhere"), with_worktree=True)], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), contains(obs("files", PLAN), MARKER)],
         observe={"files": [PLAN]}),
    *[case(G, f"an_empty_plan_path_is_a_caller_bug_{row}", [M(plan_path, path(CASE), with_worktree=True)], ["raised:ValueError"],
           [contains(err(0, "message"), "needs a plan_path"), equals(obs("dirs", CASE), [])],
           observe={"dirs": [CASE]})
      for row, plan_path in (("none", None), ("empty", ""), ("blank", "   "))],
]
"""Every plan_check case."""
