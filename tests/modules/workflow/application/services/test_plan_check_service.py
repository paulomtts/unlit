"""Integration: `PlanCheckService` over the real files of a wired program, in the sandbox."""
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_text_digest,
    has_validated_plan,
    is_current,
)
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.errors import GitError

ROOT = REPO
PLANS = ROOT / ".claude" / "plans"
PLAN = ROOT / "task-rows-a32af745.md"
CARD_UUID = "a32af745-0322-4a49-9dd9-44630af9632d"
NOT_FOUND = {"found": False, "path": "", "validated": False}


def service(
    files: dict[Path, bytes | str] | None = None, folders: tuple[Path, ...] = (),
    git: dict[tuple[str, ...], str | GitError] | None = None,
) -> PlanCheckService:
    w = wired(files=files, folders=folders, git=git)
    return PlanCheckService(w.app.ports.workflow.files, w.fakes.git)


def plans(held: dict[str, bytes | str] | None = None) -> PlanCheckService:
    return service({PLANS / name: body for name, body in (held or {}).items()}, folders=(PLANS,))


def held(root: Path = ROOT) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


@contextmanager
def unreadable(path: Path) -> Iterator[None]:
    """For the block, `path` has mode 000; its mode is put back when the block ends."""
    kept = path.stat().st_mode
    path.chmod(0o000)
    try:
        yield
    finally:
        path.chmod(kept)


def test_a_missing_plans_directory_is_a_normal_answer_not_a_failure():
    assert service(folders=(ROOT,)).find_validated_plan("a32af745", repo_dir=ROOT) == NOT_FOUND


def test_a_listable_directory_with_no_matching_plan_finds_nothing():
    checks = plans({"task-rows-deadbeef.md": "# plan"})

    assert checks.find_validated_plan("a32af745", PLANS) == NOT_FOUND


def test_validated_only_when_the_marker_is_literally_present():
    checks = plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\nsteps",
        "task-rows-deadbeef.md": "# plan\nno marker",
    })

    assert checks.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": f"{PLANS}/task-rows-a32af745.md", "validated": True,
    }
    assert checks.find_validated_plan("deadbeef", PLANS) == {
        "found": True, "path": f"{PLANS}/task-rows-deadbeef.md", "validated": False,
    }


def test_a_plan_that_merely_discusses_the_marker_still_counts():
    checks = plans({"task-rows-a32af745.md": f"explains that {VALIDATED_MARKER} means signed off"})

    assert checks.find_validated_plan("a32af745", PLANS)["validated"] is True


def test_a_near_miss_marker_is_not_validated():
    checks = plans({"task-rows-a32af745.md": (
        "<!-- task-pipeline: Validated -->\n<!--task-pipeline: validated-->\n<!-- task_pipeline: validated -->\n"
    )})

    assert checks.find_validated_plan("a32af745", PLANS)["validated"] is False


def test_the_newest_plan_on_disk_decides():
    checks = plans({
        "2026-01-task-rows-a32af745.md": f"# old\n{VALIDATED_MARKER}",
        "2026-08-task-rows-a32af745.md": "# re-planned, not yet signed off",
    })

    assert checks.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": f"{PLANS}/2026-08-task-rows-a32af745.md", "validated": False,
    }


def test_the_card_may_arrive_as_a_uuid_or_a_mapping():
    checks = plans({"task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}"})

    assert checks.find_validated_plan(CARD_UUID, PLANS)["validated"] is True
    assert checks.find_validated_plan({"id": CARD_UUID}, PLANS)["validated"] is True


def test_the_repo_dir_default_finds_the_plans_under_dot_claude():
    checks = plans({"task-rows-a32af745.md": f"{VALIDATED_MARKER}\n"})

    assert checks.find_validated_plan("a32af745", repo_dir=ROOT) == {
        "found": True, "path": f"{PLANS}/task-rows-a32af745.md", "validated": True,
    }


def test_an_unreadable_plan_is_found_but_not_validated_and_says_why():
    checks = plans({"task-rows-a32af745.md": "# plan"})

    with unreadable(PLANS / "task-rows-a32af745.md"):
        found = checks.find_validated_plan("a32af745", PLANS)

    assert found == {
        "found": True,
        "path": f"{PLANS}/task-rows-a32af745.md",
        "validated": False,
        "error": f"could not read {PLANS}/task-rows-a32af745.md: "
                 f"[Errno 13] Permission denied: '{PLANS}/task-rows-a32af745.md'",
    }


def test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash():
    checks = plans({"task-rows-a32af745.md": b"\xff\xfe\x00plan"})

    assert checks.find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": f"{PLANS}/task-rows-a32af745.md",
        "validated": False,
        "error": f"could not read {PLANS}/task-rows-a32af745.md: "
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte",
    }


def test_a_directory_named_like_a_plan_is_unreadable_not_a_crash():
    checks = service(folders=(PLANS / "task-rows-a32af745.md",))

    assert checks.find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": f"{PLANS}/task-rows-a32af745.md",
        "validated": False,
        "error": f"could not read {PLANS}/task-rows-a32af745.md: "
                 f"[Errno 21] Is a directory: '{PLANS}/task-rows-a32af745.md'",
    }


def test_a_plans_dir_that_is_a_file_reports_no_plan():
    checks = service({ROOT / "plans": "this is a file"})

    assert checks.find_validated_plan("a32af745", ROOT / "plans") == NOT_FOUND


def test_a_successful_read_carries_no_error_key():
    checks = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert "error" not in checks.find_validated_plan("a32af745", PLANS)


def test_the_gate_wants_both_found_and_validated():
    checks = plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}",
        "task-rows-deadbeef.md": "# plan\nno marker",
    })

    assert has_validated_plan(checks.find_validated_plan("a32af745", PLANS)) is True
    assert has_validated_plan(checks.find_validated_plan("deadbeef", PLANS)) is False
    assert has_validated_plan(checks.find_validated_plan("cafed00d", PLANS)) is False


def test_the_gate_is_closed_for_an_unreadable_plan():
    checks = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    with unreadable(PLANS / "task-rows-a32af745.md"):
        found = checks.find_validated_plan("a32af745", PLANS)

    assert has_validated_plan(found) is False


@pytest.mark.parametrize("card, plans_dir, message", [
    pytest.param("A32AF745", PLANS, "not a card id: 'A32AF745'", id="a bad card id raises before any listing"),
    pytest.param("a32af745", None, "plan_check.find_validated_plan needs plans_dir or repo_dir, got neither",
                 id="no folder raises before any listing"),
])
def test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed(card, plans_dir, message):
    checks = plans({"task-rows-a32af745.md": VALIDATED_MARKER})
    before = held()

    with unreadable(PLANS), pytest.raises(ValueError, match="not a card id|needs plans_dir") as raised:
        checks.find_validated_plan(card, plans_dir)

    assert (str(raised.value), held()) == (message, before)


def test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash():
    plan = PLANS / "task-rows-a32af745.md"
    w = wired(folders=(PLANS,), links={plan: ROOT / "gone.md"})

    assert PlanCheckService(w.app.ports.workflow.files, w.fakes.git).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": f"{plan}",
        "validated": False,
        "error": f"could not read {plan}: [Errno 2] No such file or directory: '{plan}'",
    }


def test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash():
    checks = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert checks.find_validated_plan("a32af745", f"{PLANS}/") == {
        "found": True, "path": f"{PLANS}/task-rows-a32af745.md", "validated": True,
    }


def test_a_plans_folder_that_refuses_listing_reports_no_plan():
    checks = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    with unreadable(PLANS):
        found = checks.find_validated_plan("a32af745", PLANS)

    assert found == NOT_FOUND


def test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line():
    checks = service({PLAN: "# plan\n\nstep one\n"})

    got = checks.mark_validated(PLAN)

    assert got == {"path": f"{PLAN}", "appended": True}
    assert PLAN.read_bytes() == f"# plan\n\nstep one\n{VALIDATED_MARKER}\n".encode()


def test_marking_a_plan_twice_leaves_the_bytes_identical():
    checks = service({PLAN: "# plan\n"})
    checks.mark_validated(PLAN)
    before = PLAN.read_bytes()

    got = checks.mark_validated(PLAN)

    assert got == {"path": f"{PLAN}", "appended": False}
    assert PLAN.read_bytes() == before == f"# plan\n{VALIDATED_MARKER}\n".encode()


def test_a_plan_with_no_trailing_newline_gains_one_before_the_marker():
    checks = service({PLAN: "# plan\nlast line with no newline"})

    checks.mark_validated(PLAN)

    assert PLAN.read_bytes() == f"# plan\nlast line with no newline\n{VALIDATED_MARKER}\n".encode()


def test_a_marked_plan_reads_back_as_validated_through_find_validated_plan():
    checks = plans({"2026-09-task-rows-a32af745.md": "# plan\n"})

    checks.mark_validated(PLANS / "2026-09-task-rows-a32af745.md")

    assert checks.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": f"{PLANS}/2026-09-task-rows-a32af745.md", "validated": True,
    }


def test_a_relative_plan_path_is_rooted_at_the_worktree():
    worktree = ROOT / "worktree"
    plan = worktree / "docs" / "superpowers" / "plans" / "task-rows-a32af745.md"
    checks = service({plan: "# plan\n", PLAN: "# decoy\n"})

    got = checks.mark_validated("docs/superpowers/plans/task-rows-a32af745.md", worktree)

    assert got == {"path": f"{plan}", "appended": True}
    assert held() == {PLAN: b"# decoy\n", plan: f"# plan\n{VALIDATED_MARKER}\n".encode()}


@pytest.mark.parametrize("worktree", [
    pytest.param(None, id="no worktree"),
    pytest.param("", id="an empty worktree"),
    pytest.param("   ", id="a blank worktree"),
])
def test_a_relative_plan_path_without_a_worktree_is_a_caller_bug(worktree):
    checks = service({PLAN: "# plan\n"})

    with pytest.raises(ValueError, match="worktree") as raised:
        checks.mark_validated("docs/superpowers/plans/x.md", worktree)

    assert str(raised.value) == (
        "plan_check.mark_validated got the relative plan_path 'docs/superpowers/plans/x.md' and no worktree to root it "
        f"at (worktree={worktree!r})"
    )
    assert held() == {PLAN: b"# plan\n"}


def test_a_missing_plan_file_is_not_swallowed():
    checks = service(folders=(ROOT,))

    with pytest.raises(FileNotFoundError) as raised:
        checks.mark_validated(ROOT / "nothing-here-a32af745.md")

    assert str(raised.value) == f"[Errno 2] No such file or directory: '{ROOT}/nothing-here-a32af745.md'"
    assert held() == {}


def test_a_plan_whose_prose_mentions_the_marker_is_left_untouched():
    body = f"# plan\n\nValidate appends `{VALIDATED_MARKER}` here.\n\nstep one\n".encode()
    checks = service({PLAN: body})

    got = checks.mark_validated(PLAN)

    assert (got, PLAN.read_bytes()) == ({"path": f"{PLAN}", "appended": False}, body)


def test_an_empty_plan_becomes_exactly_the_marker_line():
    checks = service({PLAN: ""})

    got = checks.mark_validated(PLAN)

    assert (got, PLAN.read_bytes()) == ({"path": f"{PLAN}", "appended": True}, f"{VALIDATED_MARKER}\n".encode())


def test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched():
    checks = service({PLAN: b"# plan\n\xff\xfe not utf-8\n"})

    with pytest.raises(UnicodeDecodeError) as raised:
        checks.mark_validated(PLAN)

    assert str(raised.value) == "'utf-8' codec can't decode byte 0xff in position 7: invalid start byte"
    assert PLAN.read_bytes() == b"# plan\n\xff\xfe not utf-8\n"


def test_an_absolute_plan_path_ignores_the_worktree():
    checks = service({PLAN: "# plan\n"}, folders=(ROOT / "elsewhere",))

    got = checks.mark_validated(PLAN, ROOT / "elsewhere")

    assert (got, PLAN.read_bytes()) == ({"path": f"{PLAN}", "appended": True}, f"# plan\n{VALIDATED_MARKER}\n".encode())


@pytest.mark.parametrize("plan_path", [
    pytest.param(None, id="no plan path"),
    pytest.param("", id="an empty plan path"),
    pytest.param("   ", id="a blank plan path"),
])
def test_an_empty_plan_path_is_a_caller_bug(plan_path):
    checks = service(folders=(ROOT,))

    with pytest.raises(ValueError, match="needs a plan_path") as raised:
        checks.mark_validated(plan_path, ROOT)

    assert str(raised.value) == f"plan_check.mark_validated needs a plan_path, got {plan_path!r}"
    assert sorted(ROOT.rglob("*")) == []


def test_marking_a_folder_raises_and_writes_nothing():
    folder = ROOT / "docs" / "x.md"
    checks = service(folders=(folder,))

    with pytest.raises(IsADirectoryError) as raised:
        checks.mark_validated(folder)

    assert str(raised.value) == f"[Errno 21] Is a directory: '{folder}'"
    assert held() == {}


def test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line():
    checks = service({PLAN: b"# plan\r\nstep one\r\n"})

    got = checks.mark_validated(PLAN)

    assert (got, PLAN.read_bytes()) == (
        {"path": f"{PLAN}", "appended": True}, b"# plan\r\nstep one\r\n" + f"{VALIDATED_MARKER}\n".encode()
    )


WORKTREE = ROOT / ".claude" / "worktrees" / "task-rows-a32af745"
WRITTEN = WORKTREE / "docs" / "superpowers" / "plans"


def test_a_plan_the_plan_phase_wrote_in_the_worktree_is_found():
    checks = service({WRITTEN / "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n"}, folders=(ROOT, WRITTEN))

    found = checks.find_validated_plan("a32af745", repo_dir=ROOT, worktree=WORKTREE)

    assert found == {"found": True, "path": f"{WRITTEN}/task-rows-a32af745.md", "validated": True}


def test_the_step_is_bound_by_name_with_the_worktree_the_walk_holds():
    facts = SimpleNamespace(card_id="a32af745", branch="b", base_branch="main", worktree_path=str(WORKTREE))
    table = subtask_context(facts, ROOT)
    checks = service({WRITTEN / "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n"}, folders=(ROOT, WRITTEN))

    kwargs = bind_arguments(checks.find_validated_plan, table, None, phase="plan_check", function="find_validated_plan")

    assert has_validated_plan(checks.find_validated_plan(**kwargs)) is True


def test_a_plans_dir_wins_over_the_worktree():
    checks = service(
        {PLANS / "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\n", WRITTEN / "task-rows-a32af745.md": "# plan\n"},
        folders=(PLANS, WRITTEN),
    )

    found = checks.find_validated_plan("a32af745", PLANS, repo_dir=ROOT, worktree=WORKTREE)

    assert found["path"] == f"{PLANS}/task-rows-a32af745.md"


OLD = {"title": "Rows", "description": "old text"}
NEW = {"title": "Rows", "description": "new text"}


def card_text_line(details: dict[str, str]) -> str:
    return f"<!-- task-pipeline: card-text {card_text_digest(details)} -->\n"


def test_mark_validated_writes_the_card_text_line_once():
    checks = service({PLAN: "# plan\n"})

    first = checks.mark_validated(PLAN, card_details=NEW)
    second = checks.mark_validated(PLAN, card_details=NEW)

    text = PLAN.read_text(encoding="utf-8")
    assert (first, second) == ({"path": f"{PLAN}", "appended": True}, {"path": f"{PLAN}", "appended": False})
    assert text == f"# plan\n{VALIDATED_MARKER}\n{card_text_line(NEW)}"
    assert text.count("card-text") == 1
    assert is_current(text, card_text_digest(NEW)) is True


SPECS = WORKTREE / "docs" / "superpowers" / "specs"
NAME = "task-rows-a32af745.md"
PLAN_REL = f"docs/superpowers/plans/{NAME}"
SPEC_REL = f"docs/superpowers/specs/{NAME}"


def signed(details: dict[str, str] | None) -> str:
    """A plan signed off for the text of `details`; with `None`, signed before the card-text line existed."""
    return f"# plan\n{VALIDATED_MARKER}\n" + ("" if details is None else card_text_line(details))


def worktree_with(documents: dict[Path, bytes | str], folders: tuple[Path, ...] = ()) -> PlanCheckService:
    return service(documents, folders=(ROOT, *folders))


def fresh_walk(checks: PlanCheckService, card: object = "a32af745") -> dict[str, object]:
    """The plan_check step as a fresh walk in `WORKTREE` calls it, for the card text `NEW`."""
    return checks.find_validated_plan(card, repo_dir=ROOT, worktree=WORKTREE, card_details=NEW)


def test_a_plan_signed_for_another_text_is_discarded_with_its_spec():
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})

    got = fresh_walk(checks)

    assert got == {"found": False, "path": "", "validated": False, "discarded": [PLAN_REL, SPEC_REL]}
    assert held() == {}


NOTE_REL = "notes/rows.md"
NOTED = {"title": "Rows", "description": f"new text\nOutput: note {NOTE_REL}"}
ASKS_TRACKED = ("-C", str(WORKTREE), "ls-files", "--error-unmatch", "--", NOTE_REL)
UNTRACKED = GitError(f"error: pathspec '{NOTE_REL}' did not match", argv=list(ASKS_TRACKED), exit_code=1)


@pytest.mark.parametrize("plan, answer, kept", [
    pytest.param(signed(OLD), UNTRACKED, False, id="a_stale_walk_removes_the_untracked_note"),
    pytest.param(signed(OLD), "", True, id="a_note_git_tracks_is_kept"),
    pytest.param(signed(OLD), GitError("fatal", argv=list(ASKS_TRACKED), exit_code=128), True,
                 id="a_note_git_cannot_tell_about_is_kept"),
    pytest.param(signed(NOTED), UNTRACKED, True, id="a_walk_that_discards_nothing_keeps_the_note"),
])
def test_a_stale_walk_removes_an_earlier_attempts_note(plan, answer, kept):
    note = WORKTREE / NOTE_REL
    checks = service({WRITTEN / NAME: plan, note: "old findings\n"}, folders=(ROOT,), git={ASKS_TRACKED: answer})

    checks.find_validated_plan("a32af745", repo_dir=ROOT, worktree=WORKTREE, card_details=NOTED)

    assert note.is_file() is kept


def test_a_draft_never_validated_is_discarded():
    checks = worktree_with({WRITTEN / NAME: "# plan\ndraft\n", SPECS / NAME: "# spec\n"})

    got = fresh_walk(checks)

    assert got == {"found": False, "path": "", "validated": False, "discarded": [PLAN_REL, SPEC_REL]}
    assert held() == {}


def test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit():
    checks = worktree_with({WRITTEN / NAME: signed(NEW), SPECS / NAME: "# spec\n"})
    before = held()

    got = fresh_walk(checks)

    assert got == {"found": True, "path": f"{WRITTEN}/{NAME}", "validated": True, "discarded": []}
    assert got == {**checks.find_validated_plan("a32af745", repo_dir=ROOT, worktree=WORKTREE), "discarded": []}
    assert has_validated_plan(got) is True
    assert held() == before


def test_a_plan_signed_before_the_digest_is_kept():
    checks = worktree_with({WRITTEN / NAME: signed(None), SPECS / NAME: "# spec\n"})
    before = held()

    got = fresh_walk(checks)

    assert (has_validated_plan(got), got["discarded"], held()) == (True, [], before)


def test_only_this_cards_documents_are_removed():
    others = {
        WRITTEN / "task-rows-deadbeef.md": signed(OLD),
        SPECS / "task-rows-deadbeef.md": "# other spec\n",
        WRITTEN / "notes.md": "# notes\n",
        WORKTREE / "docs" / NAME: "# outside the folders\n",
        PLANS / NAME: signed(OLD),
    }
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n", **others})
    kept = {path: body for path, body in held().items() if path not in (WRITTEN / NAME, SPECS / NAME)}

    got = fresh_walk(checks)

    assert (got["discarded"], held()) == ([PLAN_REL, SPEC_REL], kept)


@pytest.mark.parametrize("given, folder", [
    pytest.param({"worktree": None, "card_details": NEW}, PLANS, id="no_worktree"),
    pytest.param({"worktree": "   ", "card_details": NEW}, PLANS, id="blank_worktree"),
    pytest.param({"worktree": WORKTREE}, WRITTEN, id="no_card_details"),
    pytest.param({"worktree": WORKTREE, "card_details": NEW, "plans_dir": WRITTEN}, WRITTEN, id="plans_dir_given"),
])
def test_without_a_worktree_nothing_is_removed(given, folder):
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n", PLANS / NAME: signed(OLD)})
    before = held()
    plain = {key: value for key, value in given.items() if key != "card_details"}

    got = checks.find_validated_plan("a32af745", repo_dir=ROOT, **given)

    assert got == {"found": True, "path": f"{folder}/{NAME}", "validated": True}
    assert got == checks.find_validated_plan("a32af745", repo_dir=ROOT, **plain)
    assert ("discarded" in got, held()) == (False, before)


def test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found():
    current, stale = "a-rows-a32af745.md", "z-rows-a32af745.md"
    checks = worktree_with({
        WRITTEN / current: signed(NEW), SPECS / current: "# spec a\n",
        WRITTEN / stale: signed(OLD), SPECS / stale: "# spec z\n",
    })

    got = fresh_walk(checks)

    assert got == {
        "found": True, "path": f"{WRITTEN}/{current}", "validated": True,
        "discarded": [f"docs/superpowers/plans/{stale}", f"docs/superpowers/specs/{stale}"],
    }
    assert sorted(held()) == [WRITTEN / current, SPECS / current]


@pytest.mark.parametrize("first, second", [
    pytest.param(NEW, NEW, id="both_signed_for_this_text"),
    pytest.param(None, None, id="both_signed_before_the_digest"),
    pytest.param(NEW, None, id="one_of_each"),
])
def test_two_current_plans_of_one_card_are_both_kept_and_the_later_name_found(first, second):
    earlier, later = "a-rows-a32af745.md", "b-rows-a32af745.md"
    checks = worktree_with({WRITTEN / earlier: signed(first), WRITTEN / later: signed(second)})
    before = held()

    got = fresh_walk(checks)

    assert got == {"found": True, "path": f"{WRITTEN}/{later}", "validated": True, "discarded": []}
    assert held() == before


def test_an_unreadable_plan_is_discarded():
    checks = worktree_with({WRITTEN / NAME: b"\xff\xfe not utf-8\n" + VALIDATED_MARKER.encode()})

    got = fresh_walk(checks)

    assert (got, held()) == ({"found": False, "path": "", "validated": False, "discarded": [PLAN_REL]}, {})


def test_a_worktree_with_no_documents_folders_answers_not_found():
    checks = worktree_with({}, folders=(WORKTREE,))

    assert fresh_walk(checks) == {"found": False, "path": "", "validated": False, "discarded": []}


def test_a_folder_named_like_a_plan_is_left_alone():
    folder = WRITTEN / "x-a32af745.md"
    checks = worktree_with({WRITTEN / NAME: signed(NEW)}, folders=(folder,))

    got = fresh_walk(checks)

    assert got == {"found": True, "path": f"{WRITTEN}/{NAME}", "validated": True, "discarded": []}
    assert (folder.is_dir(), sorted(held())) == (True, [WRITTEN / NAME])


def test_a_bad_card_id_raises_before_anything_is_removed():
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})
    before = held()

    with pytest.raises(ValueError, match="not a card id") as raised:
        fresh_walk(checks, "A32AF745")

    assert (str(raised.value), held()) == ("not a card id: 'A32AF745'", before)


def test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds():
    facts = SimpleNamespace(card_id="a32af745", branch="b", base_branch="main", worktree_path=str(WORKTREE))
    card = Card(id=CARD_UUID, title="Rows", status="todo", description="new text")
    table = subtask_context(facts, ROOT, card=card)
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})

    kwargs = bind_arguments(checks.find_validated_plan, table, None, phase="plan_check", function="find_validated_plan")

    assert (kwargs["card_details"], kwargs["worktree"]) == (card, str(WORKTREE))
    assert checks.find_validated_plan(**kwargs)["discarded"] == [PLAN_REL, SPEC_REL]
    assert held() == {}
