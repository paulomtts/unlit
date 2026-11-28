from dataclasses import dataclass
from pathlib import Path

from unlit.modules.profile.domain.published import Key, Problem, Profile


@dataclass(frozen=True)
class Checked:
    profile: Profile
    found: bool


@dataclass(frozen=True)
class Invalid:
    problems: tuple[Problem, ...]


@dataclass(frozen=True)
class Unreadable:
    reason: str


CheckResult = Checked | Invalid | Unreadable


@dataclass(frozen=True)
class Explained:
    keys: tuple[Key, ...]


@dataclass(frozen=True)
class Unknown:
    key: str
    known: tuple[str, ...]


ExplainResult = Explained | Unknown


@dataclass(frozen=True)
class Written:
    path: Path


@dataclass(frozen=True)
class Exists:
    path: Path


@dataclass(frozen=True)
class Refused:
    reason: str


NewResult = Written | Exists | Refused
