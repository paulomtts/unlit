from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.settings import PHASES, SETTINGS, Setting

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)
_PHASE_PREFIX = PHASE_KEY.removesuffix("<phase>")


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
_BY_NAME = {setting.name: setting for setting in SETTINGS}

_TOP = tuple(dict.fromkeys(name.split(".")[0] for name in _BY_NAME))


def _known(table: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(name.split(".")[1] for name in _BY_NAME if name.split(".")[0] == table))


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

    def value(self, table: Mapping[str, object], key: str) -> object:
        return self.read(table, key.rpartition(".")[2], key, _BY_NAME[key])

    def read(self, table: Mapping[str, object], name: str, path: str, setting: Setting) -> object:
        if name not in table:
            return setting.default
        if setting.rule.holds(table[name]):
            return table[name]
        self.problems.append(Problem(path, "must be " + setting.accepts))
        return setting.default

    def phases(self, harness: Mapping[str, object]) -> tuple[tuple[str, int], ...]:
        raw = harness.get("timeouts", {})
        if not isinstance(raw, Mapping):
            self.problems.append(Problem("harness.timeouts", "must be a table of phase name to seconds"))
            return ()
        for name in raw:
            if name not in PHASES:
                self.problems.append(Problem(_PHASE_PREFIX + name, f"is not a phase; the phases are {', '.join(PHASES)}"))
        known = {name: raw[name] for name in raw if name in PHASES}
        timeouts = {name: self.read(known, name, _PHASE_PREFIX + name, _BY_NAME[PHASE_KEY]) for name in known}
        return tuple(sorted((name, seconds) for name, seconds in timeouts.items() if isinstance(seconds, int)))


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

    @classmethod
    def from_document(cls, document: Mapping[str, object]) -> "Profile":
        reader = _Reader()
        reader.unknown(document, _TOP, "")
        run = reader.table(document, "run", "", _known("run"))
        verify = reader.table(document, "verify", "", _known("verify"))
        harness = reader.table(document, "harness", "", _known("harness"))
        docs = reader.table(document, "docs", "", _known("docs"))
        profile = cls(
            version=reader.value(document, "version"),
            base_branch=reader.value(run, "run.base_branch"),
            max_concurrent=reader.value(run, "run.max_concurrent"),
            isolation=reader.value(run, "run.isolation"),
            verify_commands=tuple(reader.value(verify, "verify.commands")),
            harness_timeout=reader.value(harness, "harness.timeout"),
            harness_timeouts=reader.phases(harness),
            specs_dir=reader.value(docs, "docs.specs"),
            plans_dir=reader.value(docs, "docs.plans"),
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
