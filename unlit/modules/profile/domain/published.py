from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)

_COPIED = ("steps", "remove")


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


def _wrote(flow: Mapping[str, object]) -> bool:
    return any(key != "name" for key in flow)


def _fresh(flow: Mapping[str, object]) -> dict[str, object]:
    return {key: list(value) if key in _COPIED and isinstance(value, list) else value for key, value in flow.items()}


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
    check_commands: tuple[str, ...] = ()
    check_max_fixes: int = 2
    check_protected: tuple[str, ...] = ()
    flows: tuple[tuple[str, Mapping[str, object]], ...] = ()

    @property
    def task_edits(self) -> dict[str, object] | None:
        """The document of the flow `task`, `{"name": "task"}` followed by the keys the file wrote, as a new dict whose
        `steps` and `remove` lists are new lists and whose `step` table is the one the profile holds; `None` when the
        profile has no flow `task` or that flow wrote no key."""
        return next((_fresh(flow) for name, flow in self.flows if name == "task" and _wrote(flow)), None)

    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `workflow` table comes after `check`
        only when a flow wrote a key, holding `{<flow>: <the keys it wrote>}` for each such flow in the order of
        `flows`, with new `steps` and `remove` lists and the step tables the profile holds."""
        document: dict[str, object] = {
            "version": self.version,
            "run": {"base_branch": self.base_branch, "max_concurrent": self.max_concurrent, "isolation": self.isolation},
            "verify": {"commands": list(self.verify_commands)},
            "harness": {"timeout": self.harness_timeout, "timeouts": dict(self.harness_timeouts)},
            "docs": {"specs": self.specs_dir, "plans": self.plans_dir},
            "check": {
                "commands": list(self.check_commands),
                "max_fixes": self.check_max_fixes,
                "protected": list(self.check_protected),
            },
        }
        written = {
            name: {key: value for key, value in _fresh(flow).items() if key != "name"}
            for name, flow in self.flows
            if _wrote(flow)
        }
        if written:
            document["workflow"] = written
        return document
