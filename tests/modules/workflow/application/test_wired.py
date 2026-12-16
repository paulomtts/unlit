"""`wired`: the real workflow controller, built by `bootstrap/` over the edge fakes, from a starting state given as
keywords."""
import copy
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, NOW, SANDBOX
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.scripted_agent import Garbles, Passes, ScriptedAgent
from tests.modules.workflow.application.task_walk import CARD as WALKED_CARD
from tests.modules.workflow.application.task_walk import (
    COMMANDS,
    GATE_CONTEXT,
    SUBTASK,
    saved,
    tasking,
)
from tests.modules.workflow.application.task_walk import STORY as WALKED_STORY
from tests.modules.workflow.application.wired import (
    BASE,
    BRANCH,
    REPO,
    WT,
    Wired,
    controller,
    declared_parts,
    declared_workflows,
    held_elsewhere,
    lock_free,
    lock_path,
    no_wait_controller,
    no_wait_lock,
    released,
    relocated,
    running,
    walk_service,
    wired,
)
from unlit.bootstrap.app import App
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.contract import AgentSettings, DescribeWorkflows, RefreshRepository, RepositoryBusy, WalkSubtask
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import BoardError, GitError, RepositoryLockTimeoutError

LATER = datetime(2030, 2, 3, 4, 5, 6, tzinfo=UTC)
MILESTONE = "00000000-0000-0000-0000-00000000a001"
STORY = "00000000-0000-0000-0000-00000000a002"
DONE = "00000000-0000-0000-0000-00000000a003"
WAITING = "00000000-0000-0000-0000-00000000a004"
HELD = "00000000-0000-0000-0000-00000000a005"
CARDS = (
    Card(id=MILESTONE, title="M", status="todo"),
    Card(id=STORY, title="S", status="in_progress", parent_id=MILESTONE, description="The story."),
    Card(id=DONE, title="Finished", status="done", parent_id=STORY),
    Card(id=WAITING, title="-unblocked", status="todo", parent_id=STORY, blocked_by=[DONE]),
    Card(id=HELD, title="Held", status="todo", parent_id=MILESTONE, blocked_by=[STORY]),
)


def test_a_bare_wiring_is_the_real_controller_over_empty_edge_fakes():
    w = wired()

    assert (isinstance(w, Wired), isinstance(w.app, App), isinstance(w.workflow, WorkflowController)) == (True, True, True)
    assert (w.workflow is w.app.workflow, isinstance(controller(), WorkflowController)) == (True, True)
    assert (w.fakes.clock.now(), type(w.fakes.git), w.fakes.launcher.agent is w.agent) == (NOW, FakeGitPort, True)
    assert (REPO.is_dir(), list(REPO.iterdir()), REPO.is_relative_to(SANDBOX)) == (True, [], True)
    assert (w.REPO, w.WT, w.BRANCH, w.BASE) == (REPO, WT, BRANCH, BASE)
    assert (WT, BRANCH, BASE) == (REPO / ".claude/worktrees/m1/task-9", "m1/task-9", "main")
    with pytest.raises(LookupError):
        w.fakes.git.run(["git", "status"])
    with pytest.raises(AssertionError):
        w.fakes.commands.run(["true"], str(REPO), None)
    with pytest.raises(BoardError):
        w.app.workflow_board.roots(repo_dir=REPO)


def test_files_folders_and_links_are_written_under_the_sandbox():
    text, data, folder, link = REPO / "docs/a.md", REPO / "bin/blob", WT / "src", REPO / "latest"

    w = wired(files={text: "héllo\n", data: b"\x00\xff"}, folders=[folder], links={link: WT})

    assert (text.read_text(encoding="utf-8"), data.read_bytes()) == ("héllo\n", b"\x00\xff")
    assert (folder.is_dir(), w.fakes.commands.is_directory(str(folder))) == (True, True)
    assert w.fakes.commands.is_directory(str(REPO)) is False
    assert (link.is_symlink(), link.readlink()) == (True, WT)


@pytest.mark.parametrize("given, bad", [
    pytest.param({"files": {SANDBOX.parent / "outside.txt": "x"}}, SANDBOX.parent / "outside.txt", id="a file outside"),
    pytest.param({"files": {SANDBOX / ".." / "escaped.txt": "x"}}, SANDBOX / ".." / "escaped.txt",
                 id="a file that climbs out"),
    pytest.param({"files": {Path("relative.txt"): "x"}}, Path("relative.txt"), id="a relative file"),
    pytest.param({"folders": [SANDBOX.parent / "elsewhere"]}, SANDBOX.parent / "elsewhere", id="a folder outside"),
    pytest.param({"links": {SANDBOX.parent / "link": WT}}, SANDBOX.parent / "link", id="a link outside"),
])
def test_a_path_outside_the_sandbox_is_refused_and_nothing_is_written(given, bad):
    with pytest.raises(ValueError, match=re.escape(str(bad))):
        wired(files={REPO / "good.txt": "kept?"} | given.get("files", {}),
              **{key: value for key, value in given.items() if key != "files"})

    assert (list(SANDBOX.iterdir()), bad.exists()) == ([], False)


def test_git_and_commands_answer_from_their_scripts():
    failure = GitError("no such ref", argv=["rev-parse", "nope"], exit_code=128)
    refused = OSError("no such program")
    w = wired(
        git={("rev-parse", "HEAD"): "abc123\n", ("rev-parse", "nope"): failure, ("fetch",): ["", "fetched\n"]},
        commands=[(["pytest"], CommandResult(1, "1 failed", "")), (["ruff"], refused)],
    )

    assert (w.fakes.git.run(["rev-parse", "HEAD"]), w.fakes.git.run(["fetch"]), w.fakes.git.run(["fetch"])) == (
        "abc123\n", "", "fetched\n")
    with pytest.raises(GitError, match="no such ref") as raised:
        w.fakes.git.run(["rev-parse", "nope"])
    assert raised.value is failure
    assert w.fakes.commands.run(["uv", "run", "pytest", "-q"], str(REPO), None) == CommandResult(1, "1 failed", "")
    with pytest.raises(OSError, match="no such program") as stopped:
        w.fakes.commands.run(["uv", "run", "ruff", "check"], str(REPO), None)
    assert stopped.value is refused


def test_unresolvable_names_the_programs_the_command_runner_does_not_resolve():
    w = wired(unresolvable=["card-tool"])

    assert (w.fakes.commands.resolves("card-tool", str(REPO)), w.fakes.commands.resolves("ruff", str(REPO))) == (
        False, True)
    assert wired().fakes.commands.resolves("card-tool", str(REPO)) is True


def test_plays_script_the_agent_the_launcher_plays():
    plays = {"plan": [Garbles("not json"), Passes()]}

    w = wired(plays=plays)

    assert (isinstance(w.agent, ScriptedAgent), w.agent.plays, w.fakes.launcher.agent is w.agent) == (True, plays, True)


def test_now_sets_the_clock():
    assert wired(now=LATER).fakes.clock.now() == LATER


def test_cards_are_on_the_real_board_with_their_ids_parents_and_statuses():
    w = wired(cards=CARDS, now=LATER)

    shown = [w.app.workflow_board.show(card.id, repo_dir=REPO) for card in CARDS]
    assert [(card.id, card.title, card.parent_id, card.description, card.blocked_by, card.status) for card in shown] == [
        (MILESTONE, "M", None, None, [], "todo"),
        (STORY, "S", MILESTONE, "The story.", [], "in_progress"),
        (DONE, "Finished", STORY, None, [], "done"),
        (WAITING, "-unblocked", STORY, None, [DONE], "todo"),
        (HELD, "Held", MILESTONE, None, [STORY], "blocked"),
    ]
    assert {card.created_at for card in shown} == {LATER.isoformat()}
    roots = w.app.workflow_board.roots(repo_dir=REPO)
    assert [(root.id, [(child.id, [leaf.id for leaf in child.children]) for child in root.children]) for root in roots] == [
        (MILESTONE, [(STORY, [DONE, WAITING]), (HELD, [])]),
    ]
    assert w.app.workflow_board.tree(STORY, repo_dir=REPO).id == STORY
    assert w.app.workflow_board.comment_add(STORY, "a note", repo_dir=REPO) not in {card.id for card in CARDS}


@pytest.mark.parametrize("cards, named", [
    pytest.param([Card(id="t1", title="T", status="todo")], "t1", id="an id that is no UUID text"),
    pytest.param([Card(id=MILESTONE.upper(), title="M", status="todo")], MILESTONE.upper(),
                 id="an id that is no canonical UUID text"),
    pytest.param([Card(id=STORY, title="S", status="todo", parent_id=MILESTONE),
                  Card(id=MILESTONE, title="M", status="todo")], STORY, id="a parent given later"),
    pytest.param([Card(id=STORY, title="S", status="todo", blocked_by=[DONE]),
                  Card(id=DONE, title="D", status="done")], STORY, id="a blocker given later"),
    pytest.param([Card(id=MILESTONE, title="M", status="blocked")], MILESTONE, id="a blocked status"),
    pytest.param([Card(id=MILESTONE, title="M", status="todo"), Card(id=MILESTONE, title="Again", status="todo")],
                 MILESTONE, id="an id given twice"),
])
def test_a_card_the_board_cannot_hold_is_refused(cards, named):
    with pytest.raises(ValueError, match=re.escape(named)):
        wired(cards=cards, files={REPO / "good.txt": "kept?"})

    assert list(SANDBOX.iterdir()) == []


def test_relocated_replaces_the_prefix_and_leaves_the_recording_as_it_was():
    recording = {"/rec/repo": ["/rec/repo/a", ("x /rec/repo/b", 3)], "none": None, "deep": {"cwd": "/rec/repo"},
                 "ratio": 1.5, "ok": True}
    before = copy.deepcopy(recording)

    answer = relocated(recording, "/rec/repo")

    assert answer == {str(REPO): [f"{REPO}/a", (f"x {REPO}/b", 3)], "none": None, "deep": {"cwd": str(REPO)},
                      "ratio": 1.5, "ok": True}
    assert recording == before
    with pytest.raises(ValueError, match="prefix"):
        relocated(recording, "")


def test_declared_workflows_digests_what_the_controller_describes():
    w = wired()
    service = declared_workflows(w)

    described = w.workflow.describe_workflows(DescribeWorkflows(max_fixes=2))

    assert [(each.name, each.digest) for each in described.workflows] == [
        ("task", service.task(2).digest()),
        ("integrate", service.integrate().digest()),
        ("repair", service.repair(2).digest()),
    ]


def test_declared_parts_are_the_services_its_workflows_bind():
    w = wired()
    parts = declared_parts(w)

    verify = parts.service.task().phase("verify")

    assert (verify.run, parts.service.task(2).phase("check").run) == (parts.verify.run_suite, parts.checks.run)
    assert parts.service.task().digest() == declared_workflows(w).task().digest()


def test_walk_service_walks_in_the_held_run_over_the_wired_ports():
    w = tasking()
    stop = StopSignal()
    stop.trigger(WALKED_STORY)

    with running(w) as run:
        found = walk_service(w).walk(WalkSubtask(
            workflow="task", story_id=WALKED_STORY, subtask=SUBTASK, repo_dir=REPO, run=run,
            agents=AgentSettings("direct"), commands=COMMANDS, card=WALKED_CARD, extra_context=GATE_CONTEXT, stop=stop,
        ))

    assert (found.status, saved(w).checkpoint.digest) == ("stopped", declared_workflows(w).task().digest())


def test_running_holds_the_run_and_releases_it():
    w = wired()

    with running(w) as run:
        assert (run.run_id, run.folder.is_dir(), run.folder.is_relative_to(DATA)) == ("run-1", True, True)
        with pytest.raises(Exception, match="the lease of run run-1 is held by"), running(w):
            pass
    with running(w) as again:
        assert again == run


def test_running_releases_the_run_when_the_block_raises():
    w = wired()

    with pytest.raises(KeyError, match="boom"), running(w):
        raise KeyError("boom")
    with running(w, "run-1") as again:
        assert again.run_id == "run-1"


def test_a_busy_repositorys_real_lock_is_refused_until_released():
    w = wired(busy=[REPO])

    with pytest.raises(RepositoryLockTimeoutError) as refused:
        with no_wait_lock(w).held(str(REPO)):
            pass
    busy_then = lock_free(REPO)
    released()

    assert (refused.value.repo, busy_then, lock_free(REPO)) == (str(REPO), False, True)


def test_a_busy_repository_never_blocks_another():
    w = wired(busy=[SANDBOX / "other-repo"])

    with no_wait_lock(w).held(str(REPO)):
        held_here = lock_free(REPO)

    assert (held_here, lock_free(REPO), lock_free(SANDBOX / "other-repo")) == (False, True, False)


def test_a_lock_held_elsewhere_is_refused_for_the_block_only():
    w = wired()

    with held_elsewhere(REPO):
        with pytest.raises(RepositoryLockTimeoutError):
            with no_wait_lock(w).held(str(REPO)):
                pass
        inside = lock_free(REPO)

    assert (inside, lock_free(REPO)) == (False, True)


def test_the_lock_path_is_the_file_a_busy_lock_names():
    w = wired(busy=[REPO])

    with pytest.raises(RepositoryLockTimeoutError) as refused:
        with no_wait_lock(w).held(str(REPO)):
            pass

    assert str(refused.value) == f"timed out after 0s waiting for the git lock {lock_path(REPO)}"


def test_a_named_lock_is_free_until_the_board_holds_it():
    w = wired()
    REPO.mkdir(parents=True, exist_ok=True)

    with w.app.ports.workflow.board.write_lock(REPO):
        board_then, git_then = lock_free(REPO, "board"), lock_free(REPO)

    assert (board_then, git_then, lock_free(REPO, "board")) == (False, True, True)


def test_a_named_lock_path_is_the_file_of_that_lock():
    assert (lock_path(REPO, "board").name, lock_path(REPO, "board").parent) == (
        lock_path(REPO).name.replace(".git.lock", ".board.lock"), lock_path(REPO).parent)


def test_a_named_lock_held_elsewhere_is_not_free_for_the_block_only():
    with held_elsewhere(REPO, "board"):
        inside = (lock_free(REPO, "board"), lock_free(REPO))

    assert (inside, lock_free(REPO, "board")) == ((False, True), True)


def test_a_named_lock_already_held_is_refused_by_its_name():
    with held_elsewhere(REPO, "board"), pytest.raises(AssertionError) as refused, held_elsewhere(REPO, "board"):
        pass

    assert str(refused.value) == f"the board lock of {REPO} is already held"


def test_no_wait_controller_answers_and_calls_git_as_the_wired_controller():
    remote, prune = ("-C", str(REPO), "remote"), ("-C", str(REPO), "worktree", "prune")
    w = wired(git={remote: "", prune: ""})
    own = FakeGitPort({remote: "", prune: ""})

    wired_answer = w.workflow.refresh_repository(RefreshRepository(REPO))
    answer = no_wait_controller(w, own).refresh_repository(RefreshRepository(REPO))

    assert (answer, own.calls, w.fakes.git.calls) == (wired_answer, [list(remote), list(prune)], [list(remote), list(prune)])
    assert no_wait_controller(w).describe_workflows(DescribeWorkflows(2)) == w.workflow.describe_workflows(DescribeWorkflows(2))


def test_no_wait_controller_reports_a_lock_held_elsewhere_at_once():
    w = wired(busy=[REPO])

    result = no_wait_controller(w).refresh_repository(RefreshRepository(REPO))

    assert (result, w.fakes.git.calls) == (
        RepositoryBusy(str(REPO), f"timed out after 0s waiting for the git lock {lock_path(REPO)}"), [])
