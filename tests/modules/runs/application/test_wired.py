"""The runs rig: a sandbox repository from one template, cards on the real board, runs in the real store, the edges
scripted, and the services built as `bootstrap/` builds them."""
import subprocess
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX, fresh_sandbox
from tests.fakes.scripted_agent import Passes
from tests.modules.runs.application.wired import (
    SILENT_PROFILE,
    SPREAD_UUIDS,
    CardSeed,
    RunSeed,
    a_repository,
    git,
    saved,
    under_id,
    wired,
)
from tests.modules.runs.builders import a_checkpoint, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.dry_run_service import DryRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService


def test_a_repository_is_one_commit_on_main_with_the_profile_given():
    root = a_repository()
    made = (
        git(root, "log", "--format=%s", "main").split(),
        (root / "unlit.toml").read_text(encoding="utf-8"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    )
    fresh_sandbox()
    bare = a_repository(profile=None)

    assert (made, git(bare, "log", "--format=%s", "main").split(), (bare / "unlit.toml").exists()) == (
        (["profile", "first"], SILENT_PROFILE, "main", ""), ["first"], False,
    )


def test_git_reads_no_global_or_system_configuration():
    root = a_repository(profile=None)

    assert {line.split("\t")[0] for line in git(root, "config", "--show-origin", "--list").splitlines()} == {
        "file:.git/config",
    }


def test_a_repository_is_copied_from_one_template_per_process(monkeypatch: pytest.MonkeyPatch):
    first = git(a_repository(profile=None), "rev-parse", "main")
    fresh_sandbox()
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2001-01-01T00:00:00Z")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2001-01-01T00:00:00Z")

    assert git(a_repository(profile=None), "rev-parse", "main") == first


def test_a_repository_cuts_each_branch_from_the_ref_it_names():
    root = a_repository(
        {"origin/m9/task-b": ["b1"], "m9/task-a": ["a1", "x=text"], "m9/task-c": ["c1"]},
        cut_from={"m9/task-c": "m9/task-a"},
    )

    assert (
        git(root, "rev-list", "--count", "main..m9/task-a").strip(),
        git(root, "rev-list", "--count", "m9/task-a..m9/task-c").strip(),
        git(root, "rev-list", "--count", "main..m9/task-c").strip(),
        git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/").split(),
        git(root, "branch", "--list", "origin/*").strip(),
        git(root, "show", "m9/task-a:x"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    ) == ("2", "1", "3", ["refs/remotes/origin/m9/task-b"], "", "text", "main", "")


def test_a_cut_from_that_resolves_nowhere_is_a_git_error():
    with pytest.raises(subprocess.CalledProcessError):
        a_repository({"m9/task-c": ["c1"]}, cut_from={"m9/task-c": "gone"})


def test_two_branches_writing_one_path_conflict_when_merged():
    root = a_repository({"l": ["x=left"], "r": ["x=right"]})
    git(root, "checkout", "-q", "l")

    with pytest.raises(subprocess.CalledProcessError):
        git(root, "merge", "--no-edit", "r")


def test_wired_adds_each_card_seed_through_the_real_board():
    w = wired(cards=[
        CardSeed("M"),
        CardSeed("S", parent="M"),
        CardSeed("A", parent="S"),
        CardSeed("B", parent="S", blocked_by=["A"]),
        CardSeed("D", parent="S", status="done"),
    ])
    tree = w.app.ports.runs.board.tree(w.ids["M"], repo_dir=w.repository)

    assert (
        w.statuses(),
        sorted(w.ids),
        [child.title for child in tree.children],
        [child.title for child in tree.children[0].children],
        w.app.ports.runs.board.show(w.ids["B"], repo_dir=w.repository).blocked_by,
    ) == (
        {"M": "todo", "S": "todo", "A": "todo", "B": "blocked", "D": "done"},
        ["A", "B", "D", "M", "S"],
        ["S"],
        ["A", "B", "D"],
        [w.ids["A"]],
    )


@pytest.mark.parametrize("cards, named", [
    pytest.param([CardSeed("C", parent="nope")], "'nope'", id="a parent no earlier seed has"),
    pytest.param([CardSeed("A"), CardSeed("C", blocked_by=["nope"])], "'nope'", id="a blocker no earlier seed has"),
    pytest.param([CardSeed("A"), CardSeed("A")], "'A'", id="a title used twice"),
])
def test_a_card_seed_naming_no_earlier_seed_is_refused(cards, named):
    with pytest.raises(ValueError, match=named):
        wired(cards=cards)


def test_a_run_seed_reads_back_through_the_real_store():
    a_repository()
    run = a_run([a_story_run("s1", [a_subtask_run("t1")])]).model_copy(update={"repo_dir": REPO})

    recorded = wired(recorded=[RunSeed(run)]).run(run.id)

    assert recorded is not None
    assert (
        recorded.id, recorded.status, [story.card_id for story in recorded.stories],
        [subtask.card_id for subtask in recorded.stories[0].subtasks],
    ) == (run.id, "escalated", ["s1"], ["t1"])


def test_a_run_the_store_never_recorded_reads_as_none():
    assert wired().run("20261006T120000Z-eee43099") is None


def test_posts_read_each_cards_comments():
    w = wired(cards=[CardSeed("M"), CardSeed("C", parent="M")])
    w.app.ports.runs.board.comment_add(w.ids["C"], "hello", repo_dir=w.repository)

    assert w.posts() == {"M": [], "C": ["hello"]}


def test_wired_scripts_the_edges_it_is_given():
    later = datetime(2026, 3, 1, tzinfo=UTC)
    plays = {"implement": [Passes()]}

    w = wired(
        plays=plays, commands=[(["probe-me"], RuntimeError("scripted"))], now=later, probes={"bwrap": 0},
        directories=[str(SANDBOX / "wt")],
    )

    with pytest.raises(RuntimeError, match="scripted"):
        w.fakes.commands.run(["probe-me"], str(w.repository), None)
    assert (
        w.fakes.clock.now(),
        w.fakes.probes.run(["bwrap", "--version"]),
        w.fakes.commands.run(["true"], str(w.repository), None).exit_code,
        w.fakes.commands.is_directory(str(SANDBOX / "wt")),
        w.fakes.launcher.agent is w.agent,
        w.agent.plays,
        w.repository,
    ) == (later, 0, 0, True, True, plays, REPO)


def test_every_service_builder_builds_over_the_apps_ports():
    w = wired()
    run = a_run().model_copy(update={"repo_dir": w.repository})
    ports = w.app.ports.runs
    poster = RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, run.id, "token",
    )

    built = {
        "drivers": w.drivers(run),
        "lanes": w.lanes(run, poster),
        "supervisors": w.supervisors(run, poster),
        "integrations": w.integrations(run),
        "preflights": w.preflights(),
        "milestone_preflights": w.milestone_preflights(),
        "board_preflights": w.board_preflights(),
        "card_preflights": w.card_preflights(),
        "dry_runs": w.dry_runs(),
        "engine": w.engine(),
        "milestone_runs": w.milestone_runs(),
        "story_runs": w.story_runs(),
        "board_runs": w.board_runs(),
        "card_runs": w.card_runs(),
        "task_resumes": w.task_resumes(),
        "detach_boards": w.detach_boards(),
        "hand_offs": w.hand_offs(),
        "detach_runs": w.detach_runs(),
    }

    assert {name: type(service) for name, service in built.items()} == {
        "drivers": SubtaskDriveService,
        "lanes": LaneService,
        "supervisors": SuperviseService,
        "integrations": IntegrationService,
        "preflights": StoryPreflightService,
        "milestone_preflights": MilestonePreflightService,
        "board_preflights": BoardPreflightService,
        "card_preflights": CardPreflightService,
        "dry_runs": DryRunService,
        "engine": MilestoneEngineService,
        "milestone_runs": MilestoneRunService,
        "story_runs": StoryRunService,
        "board_runs": BoardRunService,
        "card_runs": CardRunService,
        "task_resumes": TaskResumeService,
        "detach_boards": DetachBoardService,
        "hand_offs": HandOffService,
        "detach_runs": DetachRunService,
    }


def test_given_uuids_every_seeded_card_has_its_own_short_id():
    w = wired(cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")], uuids=SPREAD_UUIDS)

    assert sorted(short_id(card) for card in w.ids.values()) == ["00000002", "00000003", "00000004"]


def test_given_alive_pids_a_lease_held_by_one_is_live():
    w = wired(alive={4242: True})
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold("20260930T080030Z-0000000b", ()) as token:
        records.hand_off(token)
    records.set_holder("20260930T080030Z-0000000b", token, 4242)

    holder = records.live_lease("20260930T080030Z-0000000b")

    assert (holder.pid if holder else None) == 4242


def test_a_checkpoint_seed_reads_back_through_the_records():
    turn = a_checkpoint("card-1", 1, "turn", phase="review")
    escalated = a_checkpoint("card-1", 2, "escalated")
    w = wired(checkpoints=[turn, escalated])
    records = w.app.ports.runs.records
    records.locate(REPO)

    assert (records.run_checkpoint("r1", "card-1"), records.run_checkpoint("r1", "card-1", turn_only=True)) == (
        replace(escalated, saved_at=NOW), replace(turn, saved_at=NOW),
    )


def test_a_checkpoint_saved_later_reads_back_at_the_time_the_clock_reads():
    w = wired()
    turn = a_checkpoint("card-1", 1, "turn", phase="review")
    w.fakes.clock.advance(60)

    saved(w, turn)

    assert w.app.ports.runs.records.run_checkpoint("r1", "card-1") == replace(turn, saved_at=NOW + timedelta(minutes=1))


def test_a_root_card_put_under_an_id_is_read_under_it_with_its_tree():
    w = wired(cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("N")])

    renamed = under_id(w, "M", "not-a-uuid")

    roots = renamed.app.ports.runs.board.roots(repo_dir=REPO)
    assert {root.title: (root.id, [child.id for child in root.children]) for root in roots} == {
        "M": ("not-a-uuid", [w.ids["S"]]), "N": (w.ids["N"], []),
    }
    assert renamed.ids == {**w.ids, "M": "not-a-uuid"}
