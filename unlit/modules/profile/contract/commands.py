from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckProfile:
    path: Path


@dataclass(frozen=True)
class ExplainProfile:
    key: str | None


@dataclass(frozen=True)
class NewProfile:
    path: Path
