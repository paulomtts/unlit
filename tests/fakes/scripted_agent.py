"""The agent a launch plays in the test's own process: it reads the brief its `argv` names, does a passing `implement`'s
or `resolve`'s work with real `git` when its `cwd` is a `git` work tree, writes a passing `spec`'s or `plan`'s
document, and writes a result."""
import json
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.modules.harness.application.logic.claude import PROMPT_INSTRUCTION
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.workflow.application.logic.brief import RESULT_HEADING
from unlit.modules.workflow.application.logic.docs_commit import with_trailer

PASSING_TRUE = frozenset({"ok", "self_reviewed", "resolved", "fixed"})
"""The boolean fields whose passing answer is `true`; every other boolean passes at `false`."""

IMPLEMENTATION_FILE = "IMPLEMENTATION.md"
"""The file a passing `implement` writes in its `cwd` before it commits."""

IMPLEMENT_SUBJECT = "feat: implement this card"
"""The subject of the commit a passing `implement` makes."""

EXPLORE_SUMMARY = (
    "The scripted explorer read the card, the repository and its suite, and found nothing that blocks the work."
)
"""The `summary` of a passing `explore`: long enough, and no placeholder, for the exploration gate."""

UNNAMED_CARD = "this card"
"""What `IMPLEMENTATION.md` names when the brief has no `## branch` section."""

PATH_LINE = "When you are done, write your result as valid JSON to exactly this path:"
"""The line of a result contract after which the first non-empty line is the result path."""

_HEAD = re.compile(r"^# phase: (?P<phase>\S+)\n# role: (?P<role>\S+)$", re.MULTILINE)
_BEFORE, _AFTER = PROMPT_INSTRUCTION.split("{path}")


@dataclass(frozen=True)
class AgentLaunch:
    """One launch the agent played: the brief's `phase` and `role`, the folder it ran in, and the brief's path."""

    phase: str
    role: str
    cwd: Path
    brief: Path


@dataclass(frozen=True)
class Passes:
    """Write the passing payload of the brief's schema, with the phase's own values (see `ScriptedAgent.play`), and exit
    0; in a `cwd` that is a `git` work tree an `implement` first commits its work and a `resolve` first finishes the
    merge."""


@dataclass(frozen=True)
class Answers:
    """Write the passing payload with each key of `fields` set to its value, and exit 0; a key the schema lacks raises
    `KeyError` before any work. An `implement` or a `resolve` does the same work as with `Passes`."""

    fields: Mapping[str, Any]


@dataclass(frozen=True)
class Garbles:
    """Write `text` as the result file, as it is, and exit 0."""

    text: str


@dataclass(frozen=True)
class Ends:
    """Write nothing and answer `outcome` itself."""

    outcome: Outcome


@dataclass(frozen=True)
class Exits:
    """Write no result file, append `output` to `stdout_path` (its folders made), and exit `code` after `duration`
    seconds."""

    code: int
    output: str
    duration: float = 0.0


@dataclass(frozen=True)
class TimesOut:
    """Write no result file, append `output` to `stdout_path` (its folders made), and answer a timed-out outcome: no
    exit code, `timed_out` true, `duration` seconds."""

    duration: float = 0.0
    output: str = ""


@dataclass(frozen=True)
class Acts:
    """Call `effect`, then play `then` as if it were the launch's play. The launch is recorded before `effect` is
    called; whatever `effect` raises, any `BaseException`, propagates out of `ScriptedAgent.play`, and then no result
    file and no `stdout_path` line are written."""

    effect: Callable[[], None]
    then: Passes | Answers | Garbles | Ends | Exits | TimesOut = Passes()


@dataclass(frozen=True)
class Stops:
    """Trigger `stop` for `story`, as a sibling lane does while this agent runs, then act as `Passes`."""

    stop: StopSignal
    story: str


Play = Passes | Answers | Garbles | Ends | Acts | Exits | TimesOut | Stops
"""What the agent does on one launch."""


class ScriptedAgent:
    """The `claude` process, played in the test's own process.

    `plays` maps a phase to one play per launch of that phase, counted per phase from the first; the last play repeats
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order. A passing
    `implement` or `resolve` (`Passes` or `Answers`) whose `cwd` is a `git` work tree does its work there with the real
    `git`, under the process environment as it is. A passing `explore`, `spec`, `plan` or `review` answers that
    phase's own values (see `play`). An `Acts` launch calls its effect, then plays its `then` (see `Acts`); an `Exits`
    launch prints its output and exits its code (see `Exits`); a `TimesOut` launch prints its output and times out (see
    `TimesOut`).
    """

    def __init__(self, plays: Mapping[str, Sequence[Play]] | None = None) -> None:
        self.plays = dict(plays or {})
        self.launches: list[AgentLaunch] = []

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Outcome:
        """Read the brief the `-p` sentence of `argv` names, record the launch, and act out its play.

        `Passes`, `Answers`, `Garbles` and `Stops` write the result file (its folders made, an old file replaced),
        append one line naming the phase and the play to `stdout_path`, and answer `Outcome(argv, 0, False, 0.0,
        stdout_path)`. `Ends` writes nothing and answers its outcome. `Exits` writes no result file, appends its
        `output` to `stdout_path` (its folders made) and answers `Outcome(argv, code, False, duration, stdout_path)`.
        `TimesOut` writes no result file, appends its `output` to `stdout_path` (its folders made) and answers
        `Outcome(argv, None, True, duration, stdout_path)`. `Acts` calls its `effect` once the launch is recorded, then
        acts out its `then` as this launch's play; what `effect` raises propagates, and nothing is written. A `Stops`
        launch triggers its stop for its story once the launch is recorded, then plays as `Passes`. A brief with no
        `-p` sentence in `argv` or no `# phase:`/`# role:` head raises `LookupError` before anything is recorded; so
        does a brief with no result contract with a path and a `json` fence when the play (or an `Acts`'s `then`) is
        `Passes`, `Answers`, `Garbles` or `Stops`. `Ends`, `Exits` and `TimesOut` never read the result contract. A
        missing brief file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.

        Before its result is written, a `Passes`, `Answers` or `Stops` launch whose phase is `implement` or `resolve`
        and whose `cwd` is inside a `git` work tree does that phase's work there. An `implement` writes
        `IMPLEMENTATION.md` naming the brief's `## branch` (`this card` without one) and the number of this `implement`
        launch, counted from 1, stages everything and commits `feat: implement this card`, with the trailer `Plan-Hash:
        <## plan_hash>` when the brief has a non-empty `## plan_hash`. A `resolve` rewrites each file of the JSON list
        in `## conflict_files` keeping both sides of every conflict block (ours, then theirs; marker lines and a diff3
        base dropped), stages it, and commits with `--no-edit` when a merge is in progress; a listed file that does not
        exist raises `FileNotFoundError`. A `git` command that fails raises `subprocess.CalledProcessError`, and then no
        result file and no `stdout_path` line are written. A `cwd` outside a work tree, or missing, gets no work.

        A `Passes` or `Answers` result is the passing payload with these phase values, each only when the schema has
        its top-level key, and each replaced by an `Answers` field of the same key: an `explore`'s `summary` is
        `EXPLORE_SUMMARY` and its `verification.full_suite` the JSON list of the brief's `## verification` (`[]` when
        the section is missing or empty). A `spec` or a `plan` writes one line naming the phase and the path at
        `cwd / <## spec_path>` or `cwd / <## plan_path>` (its folders made, an old file replaced, nothing committed) and
        answers that relative path as `path`; with the section missing or empty it writes nothing. A `review` whose
        `cwd` is inside a `git` work tree answers `commit_count`, the commits of `git rev-list <## base_branch>..HEAD`,
        `tagged_count`, those of them whose message has the line `Plan-Hash: <## plan_hash>`, `porcelain`, the stripped
        `git status --porcelain`, and `plan_hash`, the brief's `## plan_hash`; outside a work tree it keeps the generic
        payload. A review's `git` command that fails raises `subprocess.CalledProcessError`, and then no result file and
        no `stdout_path` line are written.
        """
        brief = _brief_path(argv)
        text = brief.read_text(encoding="utf-8")
        phase, role = _head(text, brief)
        launch = len([earlier for earlier in self.launches if earlier.phase == phase])
        chosen = _chosen(self.plays.get(phase, ()), launch)
        if isinstance(chosen, Stops):
            chosen = Acts(lambda stop=chosen.stop, story=chosen.story: stop.trigger(story))
        played = chosen.then if isinstance(chosen, Acts) else chosen
        if isinstance(played, Ends | Exits | TimesOut):
            self.launches.append(AgentLaunch(phase, role, cwd, brief))
            if isinstance(chosen, Acts):
                chosen.effect()
            return _ended(played, argv, stdout_path)
        result_path, schema = _contract(text, brief)
        self.launches.append(AgentLaunch(phase, role, cwd, brief))
        if isinstance(chosen, Acts):
            chosen.effect()
        if isinstance(played, Garbles):
            content, verb = played.text, "garbles"
        else:
            fields = played.fields if isinstance(played, Answers) else {}
            payload = _answered(passing_payload(schema), fields, phase)
            _work(phase, text, cwd, launch + 1)
            computed = _computed(phase, text, cwd, payload)
            content = json.dumps({**payload, **{key: value for key, value in computed.items() if key not in fields}})
            verb = "answers" if isinstance(played, Answers) else "passes"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(content, encoding="utf-8")
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("a", encoding="utf-8") as log:
            log.write(f"scripted agent: {phase} {verb}\n")
        return Outcome(argv, 0, False, 0.0, stdout_path)


def passing_payload(schema: Mapping[str, Any]) -> dict[str, Any]:
    """Every top-level property of `schema`, each filled with its passing value.

    A boolean is `true` when its name is in `PASSING_TRUE`, else `false`; a string is `""`, a number `0`, an array `[]`;
    an `anyOf` holding `{"type": "null"}` is `None`; a `$ref` to `#/$defs/<Name>` and an object with `properties` are
    filled by the same rules. Any other shape raises `ValueError` naming the property. These are the generic values;
    `ScriptedAgent.play` sets the phase values of a passing `explore`, `spec`, `plan` and `review` over them.
    """
    return _filled(schema, schema)


def _ended(played: Ends | Exits | TimesOut, argv: list[str], stdout_path: Path) -> Outcome:
    """The outcome of a play that writes no result: an `Ends`'s own; an `Exits` or a `TimesOut` first appends its
    `output` to `stdout_path`, its folders made."""
    if isinstance(played, Ends):
        return played.outcome
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    with stdout_path.open("a", encoding="utf-8") as log:
        log.write(played.output)
    if isinstance(played, TimesOut):
        return Outcome(argv, None, True, played.duration, stdout_path)
    return Outcome(argv, played.code, False, played.duration, stdout_path)


def _work(phase: str, text: str, cwd: Path, number: int) -> None:
    """Do the work of the `number`-th launch of `phase` in `cwd` when `phase` is `implement` or `resolve` and `cwd` is a
    `git` work tree; nothing otherwise."""
    if phase not in ("implement", "resolve") or not _in_work_tree(cwd):
        return
    if phase == "implement":
        _implement(text, cwd, number)
    else:
        _resolve(text, cwd)


def _computed(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The phase-specific fields of a passing result; only keys `payload` already has."""
    if phase == "explore":
        return _explored(text, payload)
    if phase in ("spec", "plan"):
        return _documented(phase, text, cwd, payload)
    if phase == "review" and _in_work_tree(cwd):
        return _reviewed(text, cwd, payload)
    return {}


def _explored(text: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """`summary` as `EXPLORE_SUMMARY` and `verification.full_suite` as the brief's `## verification` list, `[]` without
    one."""
    computed: dict[str, Any] = {}
    if "summary" in payload:
        computed["summary"] = EXPLORE_SUMMARY
    verification = payload.get("verification")
    if isinstance(verification, Mapping) and "full_suite" in verification:
        listed = _section(text, "verification")
        computed["verification"] = {**verification, "full_suite": json.loads(listed) if listed else []}
    return computed


def _documented(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Write the document the brief's `## <phase>_path` names under `cwd`, and answer it as `path`; nothing without
    one."""
    relative = _section(text, f"{phase}_path")
    if not relative:
        return {}
    document = cwd / relative
    document.parent.mkdir(parents=True, exist_ok=True)
    document.write_text(f"The scripted {phase} at {relative}.\n", encoding="utf-8")
    return {"path": relative} if "path" in payload else {}


def _reviewed(text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The branch's commits over `## base_branch`, those carrying `Plan-Hash: <## plan_hash>`, the stripped porcelain,
    and `plan_hash`, each only when `payload` has its key."""
    base = _section(text, "base_branch") or ""
    digest = _section(text, "plan_hash") or ""
    shas = _output(cwd, "rev-list", f"{base}..HEAD").split()
    trailer = f"Plan-Hash: {digest}"
    tagged = [sha for sha in shas if trailer in _output(cwd, "log", "-1", "--format=%B", sha).splitlines()]
    found = {"commit_count": len(shas), "tagged_count": len(tagged),
             "porcelain": _output(cwd, "status", "--porcelain").strip(), "plan_hash": digest}
    return {key: value for key, value in found.items() if key in payload}


def _output(cwd: Path, *args: str) -> str:
    """The stdout of `git -C <cwd> <args>`; a non-zero exit raises `subprocess.CalledProcessError`."""
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout


def _implement(text: str, cwd: Path, number: int) -> None:
    """Write `IMPLEMENTATION.md`, stage everything and commit, with the brief's `Plan-Hash` trailer when it has one."""
    card = _section(text, "branch") or UNNAMED_CARD
    (cwd / IMPLEMENTATION_FILE).write_text(f"Implementation of {card}, launch {number}.\n", encoding="utf-8")
    _git(cwd, "add", "--all")
    digest = _section(text, "plan_hash")
    _git(cwd, "commit", "-q", "-m", with_trailer(IMPLEMENT_SUBJECT, digest) if digest else IMPLEMENT_SUBJECT)


def _resolve(text: str, cwd: Path) -> None:
    """Keep both sides of each file of `## conflict_files`, stage it, and conclude a merge in progress."""
    listed = _section(text, "conflict_files")
    for path in json.loads(listed) if listed else []:
        target = cwd / path
        target.write_text(both_sides(target.read_text(encoding="utf-8")), encoding="utf-8")
        _git(cwd, "add", "--", path)
    if _probe(cwd, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").returncode == 0:
        _git(cwd, "commit", "-q", "--no-edit")


def both_sides(content: str) -> str:
    """`content` with every conflict block replaced by its ours lines followed by its theirs lines.

    A block runs from a line starting `<<<<<<< ` to a line starting `>>>>>>> `; its `=======` line splits ours from
    theirs, and a diff3 base (from a line starting `||||||| ` to the `=======` line) is dropped with the marker lines.
    Every other line, its line ending included, is kept in place; text with no block comes back as it is."""
    kept: list[str] = []
    part = "outside"
    for line in content.splitlines(keepends=True):
        if line.startswith("<<<<<<< "):
            part = "ours"
        elif part != "outside" and line.startswith("||||||| "):
            part = "base"
        elif part != "outside" and line.rstrip("\r\n") == "=======":
            part = "theirs"
        elif part == "theirs" and line.startswith(">>>>>>> "):
            part = "outside"
        elif part != "base":
            kept.append(line)
    return "".join(kept)


def _section(text: str, name: str) -> str | None:
    """The stripped body of the brief's first `## <name>` section, up to the next line starting `## `; `None` when the
    brief has no such section."""
    lines = text.splitlines()
    heading = _index(lines, f"## {name}")
    if heading is None:
        return None
    end = next((i for i in range(heading + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[heading + 1:end]).strip()


def _in_work_tree(cwd: Path) -> bool:
    """Whether `cwd` is inside a `git` work tree; a missing `cwd` is not."""
    probe = _probe(cwd, "rev-parse", "--is-inside-work-tree")
    return probe.returncode == 0 and probe.stdout.strip() == "true"


def _probe(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """`git -C <cwd> <args>`, answered by its exit code; it never raises on a non-zero exit."""
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False)


def _git(cwd: Path, *args: str) -> None:
    """`git -C <cwd> <args>`; a non-zero exit raises `subprocess.CalledProcessError` with its output captured."""
    subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)


def _brief_path(argv: Sequence[str]) -> Path:
    """The path the `-p` sentence of `argv` names."""
    for element in argv:
        if element.startswith(_BEFORE) and element.endswith(_AFTER) and len(element) > len(_BEFORE) + len(_AFTER):
            return Path(element[len(_BEFORE):len(element) - len(_AFTER)])
    raise LookupError(f"no element of argv is the -p sentence {PROMPT_INSTRUCTION!r}: {list(argv)!r}")


def _head(text: str, brief: Path) -> tuple[str, str]:
    """The phase and role of the brief's `# phase:`/`# role:` head, found anywhere in `text`."""
    match = _HEAD.search(text)
    if match is None:
        raise LookupError(f"the brief {brief} has no '# phase:' / '# role:' head")
    return match["phase"], match["role"]


def _index(lines: Sequence[str], wanted: str, start: int = 0) -> int | None:
    """The index of the first line from `start` that is `wanted` once stripped, or `None`."""
    return next((i for i in range(start, len(lines)) if lines[i].strip() == wanted), None)


def _contract(text: str, brief: Path) -> tuple[Path, dict[str, Any]]:
    """The result path and the JSON schema of the brief's result contract."""
    lines = text.splitlines()
    heading = _index(lines, RESULT_HEADING)
    if heading is None:
        raise LookupError(f"the brief {brief} has no {RESULT_HEADING!r}")
    path_line = _index(lines, PATH_LINE, heading)
    after = [] if path_line is None else [line.strip() for line in lines[path_line + 1:] if line.strip()]
    if not after:
        raise LookupError(f"the result contract of {brief} names no result path")
    fence = _index(lines, "```json", heading)
    end = None if fence is None else _index(lines, "```", fence + 1)
    if fence is None or end is None:
        raise LookupError(f"the result contract of {brief} has no closed json fence")
    return Path(after[0]), json.loads("\n".join(lines[fence + 1:end]))


def _chosen(plays: Sequence[Play], launch: int) -> Play:
    """The play of the `launch`-th launch of a phase: its own, the last once they run out, `Passes()` when none."""
    if not plays:
        return Passes()
    return plays[min(launch, len(plays) - 1)]


def _answered(payload: dict[str, Any], fields: Mapping[str, Any], phase: str) -> dict[str, Any]:
    """`payload` with each key of `fields` set to its value; a key the payload lacks raises `KeyError`."""
    for key in fields:
        if key not in payload:
            raise KeyError(f"{key!r} is not a property of the {phase} result schema")
    return {**payload, **fields}


def _filled(node: Mapping[str, Any], root: Mapping[str, Any]) -> dict[str, Any]:
    """Every property of the object schema `node`, filled; `$ref`s resolve against `root`."""
    return {name: _value(name, prop, root) for name, prop in node.get("properties", {}).items()}


def _value(name: str, prop: Mapping[str, Any], root: Mapping[str, Any]) -> Any:
    """The passing value of the property `name` whose schema is `prop`."""
    if "$ref" in prop:
        return _value(name, _resolved(name, prop["$ref"], root), root)
    if "anyOf" in prop and {"type": "null"} in prop["anyOf"]:
        return None
    kind = prop.get("type")
    if kind == "boolean":
        return name in PASSING_TRUE
    if kind == "string":
        return ""
    if kind in ("integer", "number"):
        return 0
    if kind == "array":
        return []
    if kind == "object" and "properties" in prop:
        return _filled(prop, root)
    raise ValueError(f"property {name!r} has a schema the scripted agent does not fill: {dict(prop)!r}")


def _resolved(name: str, ref: str, root: Mapping[str, Any]) -> Mapping[str, Any]:
    """The definition `ref` points to under `root["$defs"]`."""
    prefix = "#/$defs/"
    definitions = root.get("$defs", {})
    if not ref.startswith(prefix) or ref[len(prefix):] not in definitions:
        raise ValueError(f"property {name!r} refers to {ref!r}, which is not a definition of the schema")
    return definitions[ref[len(prefix):]]
