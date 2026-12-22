"""The real app over the edge fakes, with its files in one sandbox folder per test process."""
import atexit
import os
import shutil
import tempfile
from dataclasses import dataclass, fields
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from typing import Any
from unittest.mock import Mock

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
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.edges import Edges, real_edges
from unlit.bootstrap.settings import Settings
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.workflow.application.ports.git import GitPort

SANDBOX_ROOT: Path = Path(tempfile.mkdtemp(prefix="unlit-sandbox-"))
"""The folder of this test process under `tempfile.gettempdir()` (the run's `TMPDIR`) that holds `SANDBOX`; it is removed
with all it holds when the process exits or `remove_sandbox()` runs."""

SANDBOX: Path = SANDBOX_ROOT / "now"
"""The one sandbox folder of this test process; `fresh_sandbox()` makes it, empty."""

DATA: Path = SANDBOX / "data"
"""The data folder the wired app's `data_dir` lives under."""

REPO: Path = SANDBOX / "repo"
"""A repository path inside the sandbox; nothing makes it."""

NOW = datetime(2026, 1, 1, tzinfo=UTC)
"""The time the default fake clock reads."""

HERE = "this-host"
"""The host name of the default `FakeProcesses`."""

_MOVED = count(1)


def fresh_sandbox() -> None:
    """Leave `SANDBOX` existing and empty: a `SANDBOX` left by an earlier test is moved aside whole, under a name never
    used before in this process, and every folder moved aside before that one is removed, so at most one earlier
    sandbox is kept, for a process an earlier test left behind."""
    moved = sorted(SANDBOX_ROOT.glob(f"{SANDBOX.name}-*"), key=lambda folder: int(folder.name.rpartition("-")[2]))
    if SANDBOX.exists():
        SANDBOX.rename(SANDBOX.with_name(f"{SANDBOX.name}-{next(_MOVED)}"))
    else:
        moved = moved[:-1]
    for older in moved:
        shutil.rmtree(older, ignore_errors=True)
    SANDBOX.mkdir()


def remove_sandbox() -> None:
    """Remove `SANDBOX_ROOT` with all it holds; a folder already gone, or a file that cannot be removed, is no error."""
    shutil.rmtree(SANDBOX_ROOT, ignore_errors=True)


atexit.register(remove_sandbox)


@dataclass
class FakeEdges:
    """One object per edge of `Edges`, each an edge fake, the `git` port, or `Mock(spec=Reexec)`; a test may read and
    script them."""

    clock: FakeClock
    ids: FakeIdSource
    sleeper: FakeSleeper
    logs_polls: FakePolls
    watch_polls: FakePolls
    git: GitPort
    commands: FakeCommandRunner
    launcher: FakeProcessLauncher
    probes: FakeProbeRunner
    detacher: FakeDetacher
    processes: FakeProcesses
    reexec: Mock

    def edges(self) -> Edges:
        """The `Edges` whose every field is the very object of the same field of this bundle."""
        return Edges(**{field.name: getattr(self, field.name) for field in fields(Edges)})


def fake_edges(*, now: datetime = NOW, real_git: bool = False, **fakes: Any) -> FakeEdges:
    """A bundle of new edge fakes: `FakeClock(now)`, a counting `FakeIdSource()`, a `FakeSleeper` over the bundle's
    clock, two distinct `FakePolls()`, `FakeGitPort()`, `FakeCommandRunner()`, `FakeProcessLauncher()`,
    `FakeProbeRunner()`, `FakeDetacher()`, `FakeProcesses(HERE, {os.getpid(): True})` and `Mock(spec=Reexec)`.

    A keyword named like a field replaces that field's default; a given `clock` without a given `sleeper` gets a sleeper
    over it. `real_git=True` puts the production `git` adapter in `git`. A keyword that names no field, or `real_git=True`
    with `git=`, raises `TypeError`.
    """
    unknown = sorted(set(fakes) - {field.name for field in fields(FakeEdges)})
    if unknown:
        raise TypeError(f"fake_edges() has no field named {', '.join(unknown)}")
    if real_git and "git" in fakes:
        raise TypeError("fake_edges() got both real_git=True and git=")
    clock = fakes["clock"] if "clock" in fakes else FakeClock(now)
    defaults: dict[str, Any] = {
        "clock": clock,
        "ids": FakeIdSource(),
        "sleeper": FakeSleeper(clock),
        "logs_polls": FakePolls(),
        "watch_polls": FakePolls(),
        "git": real_edges(Settings(data_dir=DATA / "unlit", author=None)).git if real_git else FakeGitPort(),
        "commands": FakeCommandRunner(),
        "launcher": FakeProcessLauncher(),
        "probes": FakeProbeRunner(),
        "detacher": FakeDetacher(),
        "processes": FakeProcesses(HERE, {os.getpid(): True}),
        "reexec": Mock(spec=Reexec),
    }
    return FakeEdges(**(defaults | fakes))


def wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice", governed: bool = False) -> App:
    """The program as `build_app` wires it, over `fakes` (a new `fake_edges()` when none is given), with every file it
    writes, its SQLite included, under `DATA / "unlit"`, its config folder `SANDBOX / "config"` and its host root
    `SANDBOX / "host"`, neither made. The resource governor is off unless `governed` is `True`."""
    settings = Settings(
        data_dir=DATA / "unlit",
        author=author,
        resources=governed,
        config_dir=SANDBOX / "config",
        host_root=SANDBOX / "host",
    )
    return build_app(settings, (fakes or fake_edges()).edges())
