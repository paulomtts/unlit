import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import cast

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)

_CHECK_MAX_FIXES = cast(int, next(setting.default for setting in SETTINGS if setting.name == "check.max_fixes"))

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


def _is_loaded(table: object) -> bool:
    prompt = table.get("prompt") if isinstance(table, Mapping) else None
    return isinstance(prompt, Mapping) and "path" in prompt and "text" in prompt


def _shown_prompt(table: Mapping[str, object]) -> dict[str, object]:
    prompt = table["prompt"]
    data = prompt["text"].encode("utf-8")
    return {**table, "prompt": {"path": prompt["path"], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}}


def _shown_steps(step: object) -> object:
    if not isinstance(step, Mapping) or not any(_is_loaded(table) for table in step.values()):
        return step
    return {name: _shown_prompt(table) if _is_loaded(table) else table for name, table in step.items()}


def _shown_flow(flow: Mapping[str, object]) -> dict[str, object]:
    return {key: _shown_steps(value) if key == "step" else value for key, value in _fresh(flow).items() if key != "name"}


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
    check_max_fixes: int = _CHECK_MAX_FIXES
    check_protected: tuple[str, ...] = ()
    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int | None = None
    flows: tuple[tuple[str, Mapping[str, object]], ...] = ()

    @property
    def fix_cap(self) -> int | None:
        """The fix cap a flow of the profile is judged with: `check_max_fixes` when the profile names a checker
        (`check_commands` is not empty), else `None`."""
        return self.check_max_fixes if self.check_commands else None

    @property
    def task_edits(self) -> dict[str, object] | None:
        """The document of the flow `task`, `{"name": "task"}` followed by the keys the file wrote, as a new dict whose
        `steps` and `remove` lists are new lists and whose `step` table is the one the profile holds, a loaded prompt
        in it being `{"path": <as written>, "text": <the file's text>}`; `None` when the profile has no flow `task` or
        that flow wrote no key."""
        return next((_fresh(flow) for name, flow in self.flows if name == "task" and _wrote(flow)), None)

    @property
    def flow_documents(self) -> dict[str, dict[str, object]]:
        """Every flow that wrote a key, by its name, in the order of `flows`, each the document `task_edits` gives for
        the flow `task`: `{"name": <name>}` followed by the keys the file wrote, with new `steps` and `remove` lists.
        A new dict on every read; empty when no flow wrote a key."""
        return {name: _fresh(flow) for name, flow in self.flows if _wrote(flow)}

    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `resources` table comes after `check`
        only when at least one of `agents_max`, `gates_max`, `gate_nice` is set, holding all three in that order, an
        unset one being `None`; a `workflow` table comes after `check` and `resources` only when a flow wrote a key,
        holding `{<flow>: <the keys it wrote>}` for each such flow in the order of
        `flows`, with new `steps` and `remove` lists. A step table whose prompt is loaded is shown as a new table, same
        keys in the same order, its `prompt` being `{"path", "sha256", "bytes"}` of the text encoded as UTF-8, inside a
        new `step` table; every other step table and `step` table is the one the profile holds. The text of a prompt is
        never shown."""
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
        resources = {"agents_max": self.agents_max, "gates_max": self.gates_max, "gate_nice": self.gate_nice}
        if any(value is not None for value in resources.values()):
            document["resources"] = resources
        written = {name: _shown_flow(flow) for name, flow in self.flows if _wrote(flow)}
        if written:
            document["workflow"] = written
        return document
