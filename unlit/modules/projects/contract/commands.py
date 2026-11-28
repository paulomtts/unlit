from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InitProject:
    root: Path
    name: str | None


@dataclass(frozen=True)
class ListProjects:
    pass


@dataclass(frozen=True)
class RelinkProject:
    root: Path
    ref: str
    name: str | None


@dataclass(frozen=True)
class ForgetProject:
    cwd: Path
    path: Path | None
    project_id: str | None


@dataclass(frozen=True)
class CountProjects:
    pass


@dataclass(frozen=True)
class PurgeData:
    pass


@dataclass(frozen=True)
class FindCurrentProject:
    cwd: Path
