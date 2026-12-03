from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER, has_validated_plan
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService

ROOT = Path("/repo")
PLANS = ROOT / ".claude" / "plans"
PLAN = ROOT / "task-rows-a32af745.md"
CARD_UUID = "a32af745-0322-4a49-9dd9-44630af9632d"
NOT_FOUND = {"found": False, "path": "", "validated": False}


def plans(held: dict[str, bytes | str] | None = None) -> FakeFiles:
    return FakeFiles({PLANS / name: body for name, body in (held or {}).items()}, folders=[PLANS])


def test_a_missing_plans_directory_is_a_normal_answer_not_a_failure():
    assert PlanCheckService(FakeFiles(folders=[ROOT])).find_validated_plan("a32af745", repo_dir=ROOT) == NOT_FOUND


def test_a_listable_directory_with_no_matching_plan_finds_nothing():
    files = plans({"task-rows-deadbeef.md": "# plan"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == NOT_FOUND


def test_validated_only_when_the_marker_is_literally_present():
    service = PlanCheckService(plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\nsteps",
        "task-rows-deadbeef.md": "# plan\nno marker",
    }))

    assert service.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }
    assert service.find_validated_plan("deadbeef", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-deadbeef.md", "validated": False,
    }


def test_a_plan_that_merely_discusses_the_marker_still_counts():
    files = plans({"task-rows-a32af745.md": f"explains that {VALIDATED_MARKER} means signed off"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS)["validated"] is True


def test_a_near_miss_marker_is_not_validated():
    files = plans({"task-rows-a32af745.md": (
        "<!-- task-pipeline: Validated -->\n<!--task-pipeline: validated-->\n<!-- task_pipeline: validated -->\n"
    )})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS)["validated"] is False


def test_the_newest_plan_on_disk_decides():
    files = plans({
        "2026-01-task-rows-a32af745.md": f"# old\n{VALIDATED_MARKER}",
        "2026-08-task-rows-a32af745.md": "# re-planned, not yet signed off",
    })

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/2026-08-task-rows-a32af745.md", "validated": False,
    }


def test_the_card_may_arrive_as_a_uuid_or_a_mapping():
    service = PlanCheckService(plans({"task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}"}))

    assert service.find_validated_plan(CARD_UUID, PLANS)["validated"] is True
    assert service.find_validated_plan({"id": CARD_UUID}, PLANS)["validated"] is True


def test_the_repo_dir_default_finds_the_plans_under_dot_claude():
    files = plans({"task-rows-a32af745.md": f"{VALIDATED_MARKER}\n"})

    assert PlanCheckService(files).find_validated_plan("a32af745", repo_dir=ROOT) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }


def test_an_unreadable_plan_is_found_but_not_validated_and_says_why():
    files = plans({"task-rows-a32af745.md": "# plan"})
    files.refused[PLANS / "task-rows-a32af745.md"] = PermissionError(13, "EACCES: permission denied")

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: [Errno 13] EACCES: permission denied",
    }


def test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash():
    files = plans({"task-rows-a32af745.md": b"\xff\xfe\x00plan"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte",
    }


def test_a_directory_named_like_a_plan_is_unreadable_not_a_crash():
    files = FakeFiles(folders=[PLANS / "task-rows-a32af745.md"])

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "[Errno 21] Is a directory: '/repo/.claude/plans/task-rows-a32af745.md'",
    }


def test_a_plans_dir_that_is_a_file_reports_no_plan():
    files = FakeFiles({ROOT / "plans": "this is a file"})

    assert PlanCheckService(files).find_validated_plan("a32af745", ROOT / "plans") == NOT_FOUND


def test_a_successful_read_carries_no_error_key():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert "error" not in PlanCheckService(files).find_validated_plan("a32af745", PLANS)


def test_the_gate_wants_both_found_and_validated():
    service = PlanCheckService(plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}",
        "task-rows-deadbeef.md": "# plan\nno marker",
    }))

    assert has_validated_plan(service.find_validated_plan("a32af745", PLANS)) is True
    assert has_validated_plan(service.find_validated_plan("deadbeef", PLANS)) is False
    assert has_validated_plan(service.find_validated_plan("cafed00d", PLANS)) is False


def test_the_gate_is_closed_for_an_unreadable_plan():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})
    files.refused[PLANS / "task-rows-a32af745.md"] = PermissionError(13, "EACCES: permission denied")

    assert has_validated_plan(PlanCheckService(files).find_validated_plan("a32af745", PLANS)) is False


@pytest.mark.parametrize("card, plans_dir, message", [
    pytest.param("A32AF745", PLANS, "not a card id: 'A32AF745'", id="a bad card id raises before any listing"),
    pytest.param("a32af745", None, "plan_check.find_validated_plan needs plans_dir or repo_dir, got neither",
                 id="no folder raises before any listing"),
])
def test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed(card, plans_dir, message):
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    with pytest.raises(ValueError, match="not a card id|needs plans_dir") as raised:
        PlanCheckService(files).find_validated_plan(card, plans_dir)

    assert (str(raised.value), files.listed, files.read) == (message, [], [])


def test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash():
    plan = PLANS / "task-rows-a32af745.md"
    files = plans({"task-rows-a32af745.md": "# plan"})
    files.refused[plan] = FileNotFoundError(2, "No such file or directory", str(plan))

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "[Errno 2] No such file or directory: '/repo/.claude/plans/task-rows-a32af745.md'",
    }


def test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert PlanCheckService(files).find_validated_plan("a32af745", "/repo/.claude/plans/") == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }


def test_a_plans_folder_that_refuses_listing_reports_no_plan():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})
    files.refused[PLANS] = PermissionError(13, "Permission denied", str(PLANS))

    assert (PlanCheckService(files).find_validated_plan("a32af745", PLANS), files.read) == (NOT_FOUND, [])


def test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line():
    files = FakeFiles({PLAN: "# plan\n\nstep one\n"})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert got == {"path": "/repo/task-rows-a32af745.md", "appended": True}
    assert files.files[PLAN] == f"# plan\n\nstep one\n{VALIDATED_MARKER}\n".encode()


def test_marking_a_plan_twice_leaves_the_bytes_identical():
    files = FakeFiles({PLAN: "# plan\n"})
    service = PlanCheckService(files)
    service.mark_validated(PLAN)
    before = files.files[PLAN]

    got = service.mark_validated(PLAN)

    assert got == {"path": "/repo/task-rows-a32af745.md", "appended": False}
    assert files.files[PLAN] == before == f"# plan\n{VALIDATED_MARKER}\n".encode()


def test_a_plan_with_no_trailing_newline_gains_one_before_the_marker():
    files = FakeFiles({PLAN: "# plan\nlast line with no newline"})

    PlanCheckService(files).mark_validated(PLAN)

    assert files.files[PLAN] == f"# plan\nlast line with no newline\n{VALIDATED_MARKER}\n".encode()


def test_a_marked_plan_reads_back_as_validated_through_find_validated_plan():
    files = plans({"2026-09-task-rows-a32af745.md": "# plan\n"})
    service = PlanCheckService(files)

    service.mark_validated(PLANS / "2026-09-task-rows-a32af745.md")

    assert service.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/2026-09-task-rows-a32af745.md", "validated": True,
    }


def test_a_relative_plan_path_is_rooted_at_the_worktree():
    worktree = ROOT / "worktree"
    plan = worktree / "docs" / "superpowers" / "plans" / "task-rows-a32af745.md"
    files = FakeFiles({plan: "# plan\n", PLAN: "# decoy\n"})

    got = PlanCheckService(files).mark_validated("docs/superpowers/plans/task-rows-a32af745.md", worktree)

    assert got == {"path": "/repo/worktree/docs/superpowers/plans/task-rows-a32af745.md", "appended": True}
    assert files.files == {plan: f"# plan\n{VALIDATED_MARKER}\n".encode(), PLAN: b"# decoy\n"}


@pytest.mark.parametrize("worktree", [
    pytest.param(None, id="no worktree"),
    pytest.param("", id="an empty worktree"),
    pytest.param("   ", id="a blank worktree"),
])
def test_a_relative_plan_path_without_a_worktree_is_a_caller_bug(worktree):
    files = FakeFiles({PLAN: "# plan\n"})

    with pytest.raises(ValueError, match="worktree") as raised:
        PlanCheckService(files).mark_validated("docs/superpowers/plans/x.md", worktree)

    assert str(raised.value) == (
        "plan_check.mark_validated got the relative plan_path 'docs/superpowers/plans/x.md' and no worktree to root it "
        f"at (worktree={worktree!r})"
    )
    assert (files.files, files.read) == ({PLAN: b"# plan\n"}, [])


def test_a_missing_plan_file_is_not_swallowed():
    files = FakeFiles(folders=[ROOT])

    with pytest.raises(FileNotFoundError) as raised:
        PlanCheckService(files).mark_validated(ROOT / "nothing-here-a32af745.md")

    assert str(raised.value) == "[Errno 2] No such file or directory: '/repo/nothing-here-a32af745.md'"
    assert files.files == {}


def test_a_plan_whose_prose_mentions_the_marker_is_left_untouched():
    body = f"# plan\n\nValidate appends `{VALIDATED_MARKER}` here.\n\nstep one\n".encode()
    files = FakeFiles({PLAN: body})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": False}, body)


def test_an_empty_plan_becomes_exactly_the_marker_line():
    files = FakeFiles({PLAN: ""})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": True}, f"{VALIDATED_MARKER}\n".encode())


def test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched():
    files = FakeFiles({PLAN: b"# plan\n\xff\xfe not utf-8\n"})

    with pytest.raises(UnicodeDecodeError) as raised:
        PlanCheckService(files).mark_validated(PLAN)

    assert str(raised.value) == "'utf-8' codec can't decode byte 0xff in position 7: invalid start byte"
    assert files.files[PLAN] == b"# plan\n\xff\xfe not utf-8\n"


def test_an_absolute_plan_path_ignores_the_worktree():
    files = FakeFiles({PLAN: "# plan\n"}, folders=[ROOT / "elsewhere"])

    got = PlanCheckService(files).mark_validated(PLAN, ROOT / "elsewhere")

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": True}, f"# plan\n{VALIDATED_MARKER}\n".encode())


@pytest.mark.parametrize("plan_path", [
    pytest.param(None, id="no plan path"),
    pytest.param("", id="an empty plan path"),
    pytest.param("   ", id="a blank plan path"),
])
def test_an_empty_plan_path_is_a_caller_bug(plan_path):
    files = FakeFiles(folders=[ROOT])

    with pytest.raises(ValueError, match="needs a plan_path") as raised:
        PlanCheckService(files).mark_validated(plan_path, ROOT)

    assert str(raised.value) == f"plan_check.mark_validated needs a plan_path, got {plan_path!r}"
    assert (files.files, files.listed, files.read) == ({}, [], [])


def test_marking_a_folder_raises_and_writes_nothing():
    folder = ROOT / "docs" / "x.md"
    files = FakeFiles(folders=[folder])

    with pytest.raises(IsADirectoryError) as raised:
        PlanCheckService(files).mark_validated(folder)

    assert str(raised.value) == "[Errno 21] Is a directory: '/repo/docs/x.md'"
    assert files.files == {}


def test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line():
    files = FakeFiles({PLAN: b"# plan\r\nstep one\r\n"})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == (
        {"path": "/repo/task-rows-a32af745.md", "appended": True}, b"# plan\r\nstep one\r\n" + f"{VALIDATED_MARKER}\n".encode()
    )


WORKTREE = Path("/repo/.claude/worktrees/task-rows-a32af745")
WRITTEN = WORKTREE / "docs" / "superpowers" / "plans"


def test_a_plan_the_plan_phase_wrote_in_the_worktree_is_found():
    files = FakeFiles({WRITTEN / "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n"}, folders=[ROOT, WRITTEN])

    found = PlanCheckService(files).find_validated_plan("a32af745", repo_dir=ROOT, worktree=WORKTREE)

    assert found == {"found": True, "path": f"{WRITTEN}/task-rows-a32af745.md", "validated": True}


def test_the_step_is_bound_by_name_with_the_worktree_the_walk_holds():
    facts = SimpleNamespace(card_id="a32af745", branch="b", base_branch="main", worktree_path=str(WORKTREE))
    table = subtask_context(facts, ROOT)
    files = FakeFiles({WRITTEN / "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n"}, folders=[ROOT, WRITTEN])
    service = PlanCheckService(files)

    kwargs = bind_arguments(service.find_validated_plan, table, None, phase="plan_check", function="find_validated_plan")

    assert has_validated_plan(service.find_validated_plan(**kwargs)) is True


def test_a_plans_dir_wins_over_the_worktree():
    files = plans({"task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n"})

    found = PlanCheckService(files).find_validated_plan("a32af745", PLANS, repo_dir=ROOT, worktree=WORKTREE)

    assert found["path"] == f"{PLANS}/task-rows-a32af745.md"
