from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckProposal:
    path: Path


@dataclass(frozen=True)
class PreviewApply:
    repo_dir: Path
    path: Path


@dataclass(frozen=True)
class ApplyProposal:
    repo_dir: Path
    path: Path
