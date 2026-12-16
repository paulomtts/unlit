"""The rig: the real app, wired by `bootstrap/`, over the edge fakes, with its files in a sandbox emptied before each test."""
import os
from dataclasses import fields
from datetime import timedelta
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, HERE, NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_processes import FakeProcesses
from unlit.bootstrap.edges import Edges
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, Project, Registered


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


def test_the_edges_are_the_bundles_own_fakes():
    fakes = fake_edges()
    edges = fakes.edges()

    assert isinstance(fakes, FakeEdges)
    assert isinstance(edges, Edges)
    assert [name for name in (field.name for field in fields(Edges)) if getattr(edges, name) is not getattr(fakes, name)] == []


def test_an_unknown_keyword_is_refused():
    with pytest.raises(TypeError):
        fake_edges(gitt=FakeGitPort())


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


