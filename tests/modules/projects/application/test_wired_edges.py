"""The rig: the real app, wired by `bootstrap/`, over the edge fakes, with its files in a sandbox emptied before each test."""
import os
from dataclasses import fields
from datetime import timedelta
from unittest.mock import Mock
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, HERE, NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_sleeper import FakeSleeper
from unlit.bootstrap.edges import Edges
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, Project, Registered

FIRST = UUID(int=101)
SECOND = UUID(int=102)


def test_the_wired_app_stamps_with_the_fake_clock():
    result = wired_app(fake_edges(now=NOW)).projects.init(InitProject(REPO, "home"))

    assert result == Registered(Project(id=str(UUID(int=1)), name="home", root_path=str(REPO), created_at=NOW.isoformat()))


def test_the_sandbox_is_empty_before_every_test():
    assert list(SANDBOX.iterdir()) == []


def test_a_file_one_test_leaves_is_gone_in_the_next():
    (SANDBOX / "left-behind").write_text("x", encoding="utf-8")
    (SANDBOX / "nested" / "deeper").mkdir(parents=True)

    assert (SANDBOX / "left-behind").exists()


def test_the_sandbox_is_still_empty_after_a_test_wrote_in_it():
    assert list(SANDBOX.iterdir()) == []


def test_an_id_source_with_no_ids_counts():
    ids = fake_edges().ids

    assert (ids.new(), ids.new(), ids.new()) == (UUID(int=1), UUID(int=2), UUID(int=3))


def test_two_id_sources_count_each_from_one():
    first, second = FakeIdSource(), FakeIdSource()
    first.new()

    assert (first.new(), second.new()) == (UUID(int=2), UUID(int=1))


def test_an_id_source_given_ids_answers_them_then_stops():
    ids = FakeIdSource(FIRST, SECOND)

    assert (ids.new(), ids.new()) == (FIRST, SECOND)
    with pytest.raises(StopIteration):
        ids.new()


def test_an_id_source_that_counts_on_answers_its_ids_then_fresh_ones_without_end():
    ids = FakeIdSource(UUID(int=2), FIRST, then_count=True)

    drawn = [ids.new() for _ in range(200)]

    assert drawn[:5] == [UUID(int=2), FIRST, UUID(int=1), UUID(int=3), UUID(int=4)]
    assert (len(set(drawn)), drawn.count(FIRST), drawn.count(UUID(int=2))) == (200, 1, 1)


def test_this_process_is_alive_by_default():
    processes = fake_edges().processes

    assert (processes.alive(os.getpid()), processes.host()) == (True, HERE)
    assert FakeProcesses(HERE).alive(os.getpid()) is True
    with pytest.raises(KeyError):
        FakeProcesses(HERE).alive(os.getpid() + 1)


def test_given_pids_are_the_only_pids():
    processes = FakeProcesses(HERE, {})

    with pytest.raises(KeyError):
        processes.alive(os.getpid())


def test_the_edges_are_the_bundles_own_fakes():
    fakes = fake_edges()
    edges = fakes.edges()

    assert isinstance(fakes, FakeEdges)
    assert isinstance(edges, Edges)
    assert [name for name in (field.name for field in fields(Edges)) if getattr(edges, name) is not getattr(fakes, name)] == []


def test_the_defaults_are_the_edge_fakes():
    fakes = fake_edges()

    assert [type(fakes.clock), type(fakes.ids), type(fakes.sleeper), type(fakes.logs_polls), type(fakes.watch_polls),
            type(fakes.git), type(fakes.commands), type(fakes.launcher), type(fakes.probes), type(fakes.detacher),
            type(fakes.processes)] == [FakeClock, FakeIdSource, FakeSleeper, FakePolls, FakePolls, FakeGitPort,
                                       FakeCommandRunner, FakeProcessLauncher, FakeProbeRunner, FakeDetacher, FakeProcesses]
    assert isinstance(fakes.reexec, Mock)
    assert fakes.logs_polls is not fakes.watch_polls


def test_two_bundles_share_no_fake():
    first, second = fake_edges(), fake_edges()

    assert [field.name for field in fields(FakeEdges) if getattr(first, field.name) is getattr(second, field.name)] == []


def test_a_keyword_replaces_one_fake():
    git = FakeGitPort()
    fakes = fake_edges(git=git)

    defaults = fake_edges()

    assert fakes.git is git
    assert [field.name for field in fields(FakeEdges)
            if field.name not in ("git", "reexec") and type(getattr(fakes, field.name)) is not type(getattr(defaults, field.name))] == []
    assert isinstance(fakes.reexec, Mock)


def test_an_unknown_keyword_is_refused():
    with pytest.raises(TypeError):
        fake_edges(gitt=FakeGitPort())


def test_a_sleep_moves_the_bundles_clock():
    fakes = fake_edges()
    fakes.sleeper.sleep(5)
    given = FakeClock(NOW)
    over_given = fake_edges(clock=given)
    over_given.sleeper.sleep(7)

    assert fakes.clock.now() == NOW + timedelta(seconds=5)
    assert over_given.clock is given
    assert given.now() == NOW + timedelta(seconds=7)


def test_real_git_is_the_real_adapter():
    git = fake_edges(real_git=True).git
    git.run(["init", "--quiet", str(REPO)])

    assert not isinstance(git, FakeGitPort)
    assert git.run(["-C", str(REPO), "rev-parse", "--is-inside-work-tree"]).strip() == "true"
    with pytest.raises(TypeError):
        fake_edges(real_git=True, git=FakeGitPort())


def test_the_wired_app_runs_on_the_given_fakes():
    fakes = fake_edges()
    fakes.clock.advance(60)

    result = wired_app(fakes).projects.init(InitProject(REPO, None))

    assert result == Registered(Project(id=str(UUID(int=1)), name="repo", root_path=str(REPO),
                                        created_at=(NOW + timedelta(seconds=60)).isoformat()))


def test_two_wired_apps_share_the_sandbox_database():
    registered = wired_app().projects.init(InitProject(REPO, "home"))

    assert wired_app().projects.list_projects(ListProjects()) == Listed((registered.project,))


def test_the_wired_app_writes_its_files_under_the_sandbox_data_folder():
    wired_app().projects.init(InitProject(REPO, "home"))

    assert [path.name for path in SANDBOX.iterdir()] == ["data"]
    assert [path for path in (DATA / "unlit").rglob("*") if path.is_file()] != []


def test_a_process_answers_its_own_pid_or_the_given_one():
    assert (fake_edges().processes.pid(), FakeProcesses(HERE).pid(), FakeProcesses(HERE, pid=4242).pid()) == (
        os.getpid(), os.getpid(), 4242
    )


def test_a_passing_command_exits_zero_after_the_scripted_answers():
    runner = FakeCommandRunner([(["pytest"], RuntimeError("red"))], passing=[["pytest"], ["true"]])

    passed = runner.run(["sh", "-c", "true"], "/w", None)

    assert (passed.exit_code, passed.stdout, passed.stderr) == (0, "", "")
    with pytest.raises(RuntimeError, match="red"):
        runner.run(["pytest", "-q"], "/w", None)
    with pytest.raises(AssertionError, match="ruff"):
        runner.run(["ruff", "check"], "/w", None)
    assert [argv for argv, _, _ in runner.calls] == [["sh", "-c", "true"], ["pytest", "-q"], ["ruff", "check"]]
