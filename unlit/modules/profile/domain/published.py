from collections.abc import Mapping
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
    check_commands: tuple[str, ...] = ()
    check_max_fixes: int = 2
    check_protected: tuple[str, ...] = ()
    task_remove: tuple[str, ...] = ()
    task_add: tuple[Mapping[str, object], ...] = ()

    @property
    def task_edits(self) -> dict[str, object] | None:
        """The edits of the task workflow this profile declares, as `{"remove": [...], "add": [...]}`, both keys always
        present and the `add` entries the very mappings the profile holds; `None` when it declares none."""
        if not self.task_remove and not self.task_add:
            return None
        return {"remove": list(self.task_remove), "add": list(self.task_add)}

    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `workflow` table, `{"task":
        task_edits}`, comes after `check` only when `task_edits` is not `None`."""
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
        edits = self.task_edits
        if edits is not None:
            document["workflow"] = {"task": edits}
        return document
