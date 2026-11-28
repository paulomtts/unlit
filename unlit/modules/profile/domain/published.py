from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.errors import ProfileInvalid

PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")
PHASE_KEY = "harness.timeouts.<phase>"
_PHASE_PREFIX = "harness.timeouts."
_ISOLATIONS = ("auto", "bwrap", "unshare", "none")
_DEFAULT_SPECS = "docs/superpowers/specs"
_DEFAULT_PLANS = "docs/superpowers/plans"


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


KEYS: tuple[Key, ...] = (
    Key("version", "integer", "1", "exactly 1", "the version of the profile format"),
    Key("run.base_branch", "string", "the repository's default branch", "a non-empty string",
        "the branch stories are based on and merged into"),
    Key("run.max_concurrent", "integer", "4", "1 or more", "how many stories run at once"),
    Key("run.isolation", "string", "auto", "one of auto, bwrap, unshare, none", "how a story's commands are isolated"),
    Key("verify.commands", "list of strings", "[]", "a list of non-empty strings", "the commands that gate a story"),
    Key("harness.timeout", "integer", "the engine's default", "an integer from 60 to 86400",
        "seconds a harness phase may run"),
    Key(PHASE_KEY, "integer per phase name", "unset",
        f"an integer from 60 to 86400, under one of the phases {', '.join(PHASES)}",
        "seconds one named phase may run, overriding harness.timeout"),
    Key("docs.specs", "string", _DEFAULT_SPECS, "a non-empty relative path", "the folder holding specs"),
    Key("docs.plans", "string", _DEFAULT_PLANS, "a non-empty relative path", "the folder holding plans"),
)


@dataclass(frozen=True)
class _Rule:
    kind: str
    low: int = 0
    high: int | None = None

    def holds(self, value: object) -> bool:
        if self.kind == "integer":
            return self._integer(value)
        if self.kind == "isolation":
            return value in _ISOLATIONS
        if self.kind == "commands":
            return isinstance(value, list) and all(self._text(item) for item in value)
        if self.kind == "path":
            return self._text(value) and not str(value).startswith("/")
        return self._text(value)

    def _integer(self, value: object) -> bool:
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and value >= self.low
            and (self.high is None or value <= self.high)
        )

    @staticmethod
    def _text(value: object) -> bool:
        return isinstance(value, str) and value != ""


_VERSION = _Rule("integer", 1, 1)
_TEXT = _Rule("text")
_CONCURRENCY = _Rule("integer", 1)
_ISOLATION = _Rule("isolation")
_COMMANDS = _Rule("commands")
_TIMEOUT = _Rule("integer", 60, 86400)
_PATH = _Rule("path")


class _Reader:
    def __init__(self) -> None:
        self.problems: list[Problem] = []

    def table(self, parent: Mapping[str, object], name: str, prefix: str, known: tuple[str, ...]) -> Mapping[str, object]:
        path = prefix + name
        value = parent.get(name, {})
        if not isinstance(value, Mapping):
            self.problems.append(Problem(path, "must be a table"))
            return {}
        self.unknown(value, known, path + ".")
        return value

    def unknown(self, table: Mapping[str, object], known: tuple[str, ...], prefix: str) -> None:
        for name in table:
            if name not in known:
                self.problems.append(Problem(prefix + name, "is not a key of the profile"))

    def value(
        self,
        table: Mapping[str, object],
        name: str,
        prefix: str,
        rule: _Rule,
        default: object,
        key: str | None = None,
    ) -> object:
        if name not in table:
            return default
        if rule.holds(table[name]):
            return table[name]
        self.problems.append(Problem(prefix + name, "must be " + self.accepts(key or prefix + name)))
        return default

    def phases(self, harness: Mapping[str, object]) -> tuple[tuple[str, int], ...]:
        raw = harness.get("timeouts", {})
        if not isinstance(raw, Mapping):
            self.problems.append(Problem("harness.timeouts", "must be a table of phase name to seconds"))
            return ()
        for name in raw:
            if name not in PHASES:
                self.problems.append(Problem(_PHASE_PREFIX + name, f"is not a phase; the phases are {', '.join(PHASES)}"))
        known = {name: raw[name] for name in raw if name in PHASES}
        timeouts = {name: self.value(known, name, _PHASE_PREFIX, _TIMEOUT, None, PHASE_KEY) for name in known}
        return tuple(sorted((name, seconds) for name, seconds in timeouts.items() if isinstance(seconds, int)))

    @staticmethod
    def accepts(key: str) -> str:
        return next(k.accepts for k in KEYS if k.name == key)


@dataclass(frozen=True)
class Profile:
    version: int = 1
    base_branch: str | None = None
    max_concurrent: int = 4
    isolation: str = "auto"
    verify_commands: tuple[str, ...] = ()
    harness_timeout: int | None = None
    harness_timeouts: tuple[tuple[str, int], ...] = ()
    specs_dir: str = _DEFAULT_SPECS
    plans_dir: str = _DEFAULT_PLANS

    @classmethod
    def from_document(cls, document: Mapping[str, object]) -> "Profile":
        reader = _Reader()
        reader.unknown(document, ("version", "run", "verify", "harness", "docs"), "")
        run = reader.table(document, "run", "", ("base_branch", "max_concurrent", "isolation"))
        verify = reader.table(document, "verify", "", ("commands",))
        harness = reader.table(document, "harness", "", ("timeout", "timeouts"))
        docs = reader.table(document, "docs", "", ("specs", "plans"))
        profile = cls(
            version=reader.value(document, "version", "", _VERSION, 1),
            base_branch=reader.value(run, "base_branch", "run.", _TEXT, None),
            max_concurrent=reader.value(run, "max_concurrent", "run.", _CONCURRENCY, 4),
            isolation=reader.value(run, "isolation", "run.", _ISOLATION, "auto"),
            verify_commands=tuple(reader.value(verify, "commands", "verify.", _COMMANDS, [])),
            harness_timeout=reader.value(harness, "timeout", "harness.", _TIMEOUT, None),
            harness_timeouts=reader.phases(harness),
            specs_dir=reader.value(docs, "specs", "docs.", _PATH, _DEFAULT_SPECS),
            plans_dir=reader.value(docs, "plans", "docs.", _PATH, _DEFAULT_PLANS),
        )
        if reader.problems:
            raise ProfileInvalid(tuple(reader.problems))
        return profile

    def as_document(self) -> dict[str, object]:
        return {
            "version": self.version,
            "run": {"base_branch": self.base_branch, "max_concurrent": self.max_concurrent, "isolation": self.isolation},
            "verify": {"commands": list(self.verify_commands)},
            "harness": {"timeout": self.harness_timeout, "timeouts": dict(self.harness_timeouts)},
            "docs": {"specs": self.specs_dir, "plans": self.plans_dir},
        }
