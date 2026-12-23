from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")
PROMPT_BYTES = 32768


def _is_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


@dataclass(frozen=True)
class Whole:
    low: int
    high: int | None = None
    type = "integer"

    @property
    def accepts(self) -> str:
        if self.low == self.high:
            return f"exactly {self.low}"
        if self.high is None:
            return f"{self.low} or more"
        return f"an integer from {self.low} to {self.high}"

    def holds(self, value: object) -> bool:
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and value >= self.low
            and (self.high is None or value <= self.high)
        )


@dataclass(frozen=True)
class Text:
    type = "string"
    accepts = "a non-empty string"

    def holds(self, value: object) -> bool:
        return _is_text(value)


@dataclass(frozen=True)
class OneOf:
    options: tuple[str, ...]
    type = "string"

    @property
    def accepts(self) -> str:
        return "one of " + ", ".join(self.options)

    def holds(self, value: object) -> bool:
        return value in self.options


@dataclass(frozen=True)
class TextList:
    type = "list of strings"
    accepts = "a list of non-empty strings"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(_is_text(item) for item in value)


@dataclass(frozen=True)
class Flag:
    type = "boolean"
    accepts = "a boolean"

    def holds(self, value: object) -> bool:
        return isinstance(value, bool)


@dataclass(frozen=True)
class TableOfTables:
    type = "table of tables"
    accepts = "a table of tables"

    def holds(self, value: object) -> bool:
        return isinstance(value, Mapping) and all(isinstance(item, Mapping) for item in value.values())


@dataclass(frozen=True)
class RelativePath:
    type = "string"
    accepts = "a non-empty relative path"

    def holds(self, value: object) -> bool:
        return _is_text(value) and not str(value).startswith("/")


def _is_relative_path(value: object) -> bool:
    return _is_text(value) and not str(value).startswith("/") and ".." not in str(value).split("/")


@dataclass(frozen=True)
class RelativePathList:
    type = "list of strings"
    accepts = "a list of non-empty relative paths with no `..` part"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(_is_relative_path(item) for item in value)


Rule = Whole | Text | OneOf | TextList | Flag | TableOfTables | RelativePath | RelativePathList


@dataclass(frozen=True)
class Setting:
    name: str
    rule: Rule
    meaning: str
    default: object = None
    unset: str = "unset"
    per: tuple[str, ...] = ()

    @property
    def type(self) -> str:
        return self.rule.type + (" per phase name" if self.per else "")

    @property
    def accepts(self) -> str:
        return self.rule.accepts + (f", under one of the phases {', '.join(self.per)}" if self.per else "")

    @property
    def shown_default(self) -> str:
        if self.default is None:
            return self.unset
        if isinstance(self.default, bool):
            return "true" if self.default else "false"
        if isinstance(self.default, tuple):
            return "[" + ", ".join(self.default) + "]"
        if isinstance(self.default, Mapping):
            return "{}"
        return str(self.default)


_TIMEOUT = Whole(60, 86400)
_BUILT_IN_STEPS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


SETTINGS: tuple[Setting, ...] = (
    Setting("version", Whole(1, 1), "the version of the profile format", default=1),
    Setting("run.base_branch", Text(), "the branch stories are based on and merged into",
            unset="the repository's default branch"),
    Setting("run.max_concurrent", Whole(1), "how many stories run at once", default=4),
    Setting("run.isolation", OneOf(("auto", "bwrap", "unshare", "none")), "how a story's commands are isolated",
            default="auto"),
    Setting("verify.commands", TextList(), "the commands that gate a story", default=()),
    Setting("harness.timeout", _TIMEOUT, "seconds a harness phase may run", unset="the engine's default"),
    Setting("harness.timeouts.<phase>", _TIMEOUT, "seconds one named phase may run, overriding harness.timeout",
            per=PHASES),
    Setting("docs.specs", RelativePath(), "the folder holding specs", default="docs/superpowers/specs"),
    Setting("docs.plans", RelativePath(), "the folder holding plans", default="docs/superpowers/plans"),
    Setting("check.commands", TextList(), "the checker commands; none means no checker", default=()),
    Setting("check.max_fixes", Whole(1, 5), "how many times the fixer may run for one subtask", default=2),
    Setting("check.protected", RelativePathList(), "what the fixer may not change", default=()),
    Setting("resources.agents_max", Whole(1, 64), "the most agent steps one run of this repository runs at once",
            unset="the machine's limit"),
    Setting("resources.gates_max", Whole(1, 64), "the most verification suites one run of this repository runs at once",
            unset="the machine's limit"),
    Setting("resources.gate_nice", Whole(0, 19), "the niceness the commands of suite steps run at", unset="the machine's value"),
    Setting("workflow.<flow>.steps", TextList(), "the steps that do the work of a flow, in order",
            default=_BUILT_IN_STEPS),
    Setting("workflow.<flow>.remove", TextList(), "the built-in steps a flow does not run", default=()),
    Setting("workflow.<flow>.verify", Flag(), "whether the verification suite runs on a flow's subtasks", default=True),
    Setting("workflow.<flow>.step", TableOfTables(), "what a flow's own steps are, and what changes of its built-in ones",
            default=MappingProxyType({})),
)
