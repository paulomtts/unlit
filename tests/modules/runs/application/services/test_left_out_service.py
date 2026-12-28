from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import (
    INTEGRATED_BRANCH,
    PREFIX,
    a_board,
    a_story,
    board_lock,
    board_lock_refused,
    branch,
    finished,
    playing,
    written,
)
from tests.modules.runs.application.wired import Wired, git
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.domain.integration import LeftOut
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun

RUN = "r1"


def judging(w: Wired) -> LeftOutService:
    ports = w.app.ports.runs
    return LeftOutService(ports.steps, ports.records, ports.board, RUN, w.ids["M"])


def with_a1_built() -> Wired:
    """The board of `A` (`a1`), whose run `RUN` records `a1` `done` on its branch, one commit ahead of `main`."""
    w = a_board(a_story("A", "a1"))
    finished(w, "a1")
    records = w.app.ports.runs.records
    with records.hold(RUN, ()):
        records.record_run(Run(
            id=RUN, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, milestone_id=w.ids["M"],
        ))
        records.record_story(StoryRun(card_id=w.ids["A"], title="A", level=0))
        records.record_subtask(
            w.ids["A"], SubtaskRun(card_id=w.ids["a1"], branch=branch(w, "a1"), base_branch="main", status="done"),
        )
    return w


def test_a_branch_that_holds_the_finished_card_leaves_nothing_out():
    w = with_a1_built()
    git(REPO, "branch", INTEGRATED_BRANCH, branch(w, "a1"))

    assert judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: branch(w, "a1")}, resumed=True) == LeftOut()


def test_with_no_story_integrated_and_no_integration_branch_every_finished_card_is_left_out():
    w = with_a1_built()

    judged = judging(w).judge(REPO, INTEGRATED_BRANCH, {}, resumed=True)

    assert ([branch(w, "a1") in text for text in judged.missing], judged.warnings) == ([True], ())


def test_a_deleted_branch_is_not_judged():
    w = with_a1_built()
    git(REPO, "branch", INTEGRATED_BRANCH, "main")
    git(REPO, "branch", "-D", branch(w, "a1"))

    assert judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: "main"}, resumed=True) == LeftOut()


def test_a_git_that_cannot_answer_is_missing_work():
    w = with_a1_built()

    judged = judging(w).judge(REPO, "no-such-branch", {w.ids["A"]: branch(w, "a1")}, resumed=True)

    assert judged == LeftOut(("git could not list the branches no-such-branch does not hold; resume the run to ask again",))


def test_a_relaunch_that_builds_a_card_again_under_its_stack_records_a_notice():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w)
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    board_lock_refused(w)
    w.milestone_runs().run(w.ids["M"], **given)
    board_lock().rmdir()
    w.fakes.clock.advance(60)

    report = w.milestone_runs().run(w.ids["M"], **given)

    notices = [each for each in written(w, "warning") if each["code"] == "rebuilt_under_stack"]
    assert (report["done"], notices) == (True, [{
        "code": "rebuilt_under_stack",
        "text": f"card {w.ids['a1']} was built again on {branch(w, 'a1')}, which {branch(w, 'a2')} already stood on:"
                f" {INTEGRATED_BRANCH} holds its earlier build and not the new commits; merge {branch(w, 'a1')} into"
                f" {INTEGRATED_BRANCH} to take them in",
    }])
