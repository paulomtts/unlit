"""The real app over the edge fakes, with its files in one sandbox folder per test process."""
import os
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

SANDBOX: Path = Path(tempfile.mkdtemp(prefix="unlit-sandbox-")) / "now"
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
    used before in this process."""
    if SANDBOX.exists():
        SANDBOX.rename(SANDBOX.with_name(f"{SANDBOX.name}-{next(_MOVED)}"))
    SANDBOX.mkdir()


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


def wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App:
    """The program as `build_app` wires it, over `fakes` (a new `fake_edges()` when none is given), with every file it
    writes, its SQLite included, under `DATA / "unlit"`."""
    return build_app(Settings(data_dir=DATA / "unlit", author=author), (fakes or fake_edges()).edges())
