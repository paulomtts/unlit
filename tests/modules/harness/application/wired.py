"""The harness controller as `build_app` wires it over the edge fakes, with its files in the sandbox."""
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tests.fakes.edges import SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from unlit.bootstrap.app import App
from unlit.modules.harness.application.controller import HarnessController

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
"""The time the wired app's clock reads unless a test gives another."""

STEM = "20261004T090000Z-" + "ab" * 32
"""A board run's stem: one path component."""


@dataclass(frozen=True)
class Wired:
    """The wired harness controller, the app it is part of, and the edge fakes under both."""

    harness: HarnessController
    app: App
    fakes: FakeEdges


def wired(
    logs: Mapping[Path, str] | None = None,
    now: datetime = NOON_ISH,
    probes: FakeProbeRunner | None = None,
    launcher: FakeProcessLauncher | None = None,
    detacher: FakeDetacher | None = None,
) -> Wired:
    """The app `build_app` wires over new edge fakes whose clock reads `now`, with `probes`, `launcher` and `detacher`
    in place of the default fakes when given. Each `(path, text)` of `logs` is written first as a whole file, its
    folders made; a path not under `SANDBOX` raises `ValueError` and nothing of it is written."""
    given: dict[str, Any] = {
        name: fake for name, fake in (("probes", probes), ("launcher", launcher), ("detacher", detacher)) if fake is not None
    }
    fakes = fake_edges(now=now, **given)
    for path, text in (logs or {}).items():
        path.relative_to(SANDBOX)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    app = wired_app(fakes)
    return Wired(harness=app.harness, app=app, fakes=fakes)


def controller(**given: Any) -> HarnessController:
    """The harness controller of `wired(**given)`."""
    return wired(**given).harness


def on_disk(path: Path) -> object:
    """What is at `path`: `None` when nothing is; `(text, mode)` for a file, `mode` its permission bits; for a folder,
    each entry's name mapped to what is at that entry."""
    if not path.exists():
        return None
    if path.is_dir():
        return {entry.name: on_disk(entry) for entry in path.iterdir()}
    return path.read_text(), stat.S_IMODE(path.stat().st_mode)
