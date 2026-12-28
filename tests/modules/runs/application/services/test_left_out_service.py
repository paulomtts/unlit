from typing import Any

from tests.fakes.edges import REPO
from tests.fakes.scripted_agent import Garbles, Passes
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
from unlit.modules.runs.contract import ResumeRun, RunResumed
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


def test_finished_work_the_tip_never_held_is_missing_in_a_run_never_resumed_too():
    w = with_a1_built()
    git(REPO, "branch", INTEGRATED_BRANCH, "main")

    judged = judging(w).judge(REPO, INTEGRATED_BRANCH, {w.ids["A"]: "main"}, resumed=False)

    assert ([branch(w, "a1") in text for text in judged.missing], judged.warnings) == ([True], ())
    assert written(w, "warning") == []


def relaunched_after_the_marks_were_lost(w: Wired) -> dict[str, Any]:
    """The report of the second run of `M`, which builds again every card of a first run whose marks the board refused."""
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    board_lock_refused(w)
    w.milestone_runs().run(w.ids["M"], **given)
    board_lock().rmdir()
    w.fakes.clock.advance(60)
    return w.milestone_runs().run(w.ids["M"], **given)


def test_a_relaunch_that_is_resumed_escalates_for_a_card_built_again_under_its_stack():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w)
    agent = w.fakes.launcher.agent
    reviews = [Passes(), Passes(), Passes(), Passes(), Passes(), Garbles("not json")]
    agent.plays = {"review": reviews}
    stopped = relaunched_after_the_marks_were_lost(w)
    agent.plays = {}

    answer = w.runs.resume(ResumeRun(stopped["run_id"], REPO))

    assert (stopped["failed_phase"], isinstance(answer, RunResumed)) == ("review", True)
    assert (answer.data["escalated"], answer.data["phase"]) == (True, "integrate")
    assert answer.data["detail"].startswith(
        f"card {w.ids['a1']} is finished and {INTEGRATED_BRANCH} does not hold its branch {branch(w, 'a1')}",
    )


def test_a_relaunch_that_builds_a_card_again_under_its_stack_records_a_notice():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w)

    report = relaunched_after_the_marks_were_lost(w)

    notices = [each for each in written(w, "warning") if each["code"] == "rebuilt_under_stack"]
    assert (report["done"], notices) == (True, [{
        "code": "rebuilt_under_stack",
        "text": f"card {w.ids['a1']} was built again on {branch(w, 'a1')}, which {branch(w, 'a2')} already stood on:"
                f" {INTEGRATED_BRANCH} holds its earlier build and not the new commits; merge {branch(w, 'a1')} into"
                f" {INTEGRATED_BRANCH} to take them in",
    }])
