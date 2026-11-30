from dataclasses import dataclass

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)


@dataclass(frozen=True)
class Problem:
    key: str
    message: str


@dataclass(frozen=True)
class Key:
    name: str
    type: str
    default: str
    accepts: str
    meaning: str


KEYS: tuple[Key, ...] = tuple(
    Key(setting.name, setting.type, setting.shown_default, setting.accepts, setting.meaning) for setting in SETTINGS
)


@dataclass(frozen=True)
class Profile:
    version: int
    base_branch: str | None
    max_concurrent: int
    isolation: str
    verify_commands: tuple[str, ...]
    harness_timeout: int | None
    harness_timeouts: tuple[tuple[str, int], ...]
    specs_dir: str
    plans_dir: str

    def as_document(self) -> dict[str, object]:
        return {
            "version": self.version,
            "run": {"base_branch": self.base_branch, "max_concurrent": self.max_concurrent, "isolation": self.isolation},
            "verify": {"commands": list(self.verify_commands)},
            "harness": {"timeout": self.harness_timeout, "timeouts": dict(self.harness_timeouts)},
            "docs": {"specs": self.specs_dir, "plans": self.plans_dir},
        }
