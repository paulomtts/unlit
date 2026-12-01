"""What the `contract_*` families share: the boards and the setup runs, a second repository and the other folders a
command names, what a command created under the data folder, a labelled log of the commands a scenario ran, and the
clauses each labelled command is held to.

A usage error is Typer's: exit 2, text on stderr, no envelope. A refusal is an `{"ok": false, "error": {"type",
"message"}}` envelope at exit 3. Help and usage text is read `flatten`ed, since Rich boxes and wraps it. A fragment
may name a card or a run as `{name}`, filled from the body's own `cards` and `observed.names`, so a check reads a raw
and a masked body alike.
"""

import dataclasses
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tests.scenario.detached_run import HELD, clause
from tests.scenario.drive import (
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    control_handled,
    data_of,
    finish_am,
    kill_am,
    milestone_args,
    printed,
    refused_as,
    run_am,
    run_am_with_stdout,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.milestone_run import run_id_of, sides
from tests.scenario.multi_process import card_args, error_message
from tests.scenario.sandbox import Sandbox, add_card, brd, git

CONTRACT_PREFIX = "c1"
"""The branch prefix of every card run the contract families start."""

RESUME_PREFIX = "c2"
"""The branch prefix of the one milestone run `contract_resume` starts."""

DATA_FOLDER = "agent-manager"
"""`am`'s folder in the data home: its store, runs, boards and backups."""

BOX = "│"
"""The vertical line of Rich's panels, read as a space."""

USAGE_HEAD = "Usage: am"
"""What a help text starts with once stripped of Rich's padding."""

HELP = "help"
USAGE = "usage"
REFUSAL = "refusal"
ANSWERED = "answered"

CONTRACT_BOARD = (
    ("M", "Contract milestone", None),
    ("S", "Contract story", "M"),
    ("s1", "First subtask", "S"),
    ("s2", "Second subtask", "S"),
    ("s3", "Third subtask", "S"),
    ("s4", "Fourth subtask", "S"),
    ("loose", "Loose card", None),
)
"""The contract board: a milestone, its story, four independent subtasks, and a top-level card with no parent."""

MILESTONE_BOARD = (("MM", "Resume milestone", None), ("MS", "Resume story", "MM"), ("ms1", "Resume subtask", "MS"))
"""A second milestone tree on the same board, one story of one subtask, for `contract_resume`'s milestone run."""

SECOND_BOARD = (("M2", "Second milestone", None), ("S2", "Second story", "M2"), ("t1", "Second subtask", "S2"))
"""The board of the second repository: one milestone, one story, one subtask."""

TASK_AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The agent phases of a task run, in order (pin `cli.TASK_AGENT_PHASES`)."""

MILESTONE_AGENT_PHASES = (*TASK_AGENT_PHASES, "resolve")
"""The agent phases of a milestone run, in order (pin `cli.MILESTONE_AGENT_PHASES`)."""

SECOND_FOLDER = "second"
PLAIN_FOLDER = "plain"
GIT_ONLY_FOLDER = "git-only"
MISSING_FOLDER = "missing"
REPO_FILE_NAME = "repo-file"

BLANK = {"argv": [], "exit_code": None, "envelope": None, "stdout": None, "stderr": ""}
"""The entry a check reads for a label the body does not hold; its own clause already failed as missing."""

AGE = re.compile(r"\d+(?:\.\d+)?s ago")
"""A heartbeat age in a message, which two refusals a moment apart may differ in."""


def add_cards(sandbox: Sandbox, rows: Sequence[tuple[str, str, str | None]]) -> dict[str, str]:
    """Add each `(name, title, parent name)` row to the sandbox's board in order and return the ids by name."""
    cards: dict[str, str] = {}
    for name, title, parent in rows:
        cards[name] = add_card(sandbox, title, parent=None if parent is None else cards[parent])
    return cards


def second_repo(sandbox: Sandbox, base: Path) -> Sandbox:
    """`sandbox` with its root moved to `base / "second"`, made a git repository on `main` and a `brd` board there with
    the first sandbox's environment, so `am` sees both repositories' runs in one store."""
    root = base / SECOND_FOLDER
    root.mkdir(parents=True, exist_ok=True)
    git(sandbox.env, root, "init", "-b", "main")
    (root / "README.md").write_text("second\n", encoding="utf-8")
    git(sandbox.env, root, "add", "README.md")
    git(sandbox.env, root, "commit", "-m", "base")
    second = dataclasses.replace(sandbox, root=root)
    brd(second, "init", "--name", "second-board")
    git(sandbox.env, root, "add", "-A")
    git(sandbox.env, root, "commit", "--allow-empty", "-m", "brd init")
    return second


def plain_dir(base: Path) -> Path:
    """An existing empty folder under `base`: no git, no board, a repository `am` never ran in."""
    folder = base / PLAIN_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def git_only_dir(sandbox: Sandbox, base: Path) -> Path:
    """A git repository under `base` on `main` with one empty commit, which is not a `brd` board."""
    folder = base / GIT_ONLY_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    git(sandbox.env, folder, "init", "-b", "main")
    git(sandbox.env, folder, "commit", "--allow-empty", "-m", "base")
    return folder


def missing_dir(base: Path) -> Path:
    """A path under `base` that nothing creates."""
    return base / MISSING_FOLDER


def repo_file(base: Path) -> Path:
    """A file under `base`, named as a repository a command is pointed at."""
    path = base / REPO_FILE_NAME
    path.write_text("not a folder\n", encoding="utf-8")
    return path


def data_tree(sandbox: Sandbox) -> list[str]:
    """`am`'s data folder and every path under it, relative to the data home, sorted; `[]` when it does not exist."""
    folder = sandbox.data_home / DATA_FOLDER
    if not folder.exists():
        return []
    return sorted([DATA_FOLDER, *(str(path.relative_to(sandbox.data_home)) for path in folder.rglob("*"))])


def listed_run_ids(sandbox: Sandbox, pin: Pin) -> list[str]:
    """The ids `am runs --repo-dir <root>` lists, in its order. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    return [row["id"] for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)]


def one_new_run(sandbox: Sandbox, pin: Pin, before: Sequence[str]) -> str | None:
    """The one id `am runs` lists that `before` does not hold; None while there is none or more than one."""
    fresh = [run_id for run_id in listed_run_ids(sandbox, pin) if run_id not in before]
    return fresh[0] if len(fresh) == 1 else None


def clear_marks(holds: Holds, card: str, phase: str = HELD) -> None:
    """Delete the `.held` and `.release` markers of `(card, phase)` an earlier hold left, so a new hold waits."""
    for suffix in (HOLD_SUFFIX, RELEASE_SUFFIX):
        (holds.folder / f"{short_id(card)}.{phase}{suffix}").unlink(missing_ok=True)


def stopped(process: subprocess.Popen) -> None:
    """Kill the group of a child the recorder started, if it still runs, and reap it."""
    if process.poll() is None:
        stop_group(process.pid)
        process.communicate()


def contract_card_args(sandbox: Sandbox, card: str) -> tuple[str, ...]:
    """`am run --card` as `multi_process.card_args` builds it under `CONTRACT_PREFIX`, with `--isolation none`."""
    return (*card_args(sandbox, card, CONTRACT_PREFIX), "--isolation", "none")


def resume_argv(sandbox: Sandbox, run_id: str) -> tuple[str, ...]:
    """`am resume <run_id> --repo-dir <root>`, with no `--verify`: the recorded suite is used."""
    return ("resume", run_id, "--repo-dir", str(sandbox.root))


def hold_while(sandbox: Sandbox, pin: Pin, card: str, *args: str) -> tuple[subprocess.Popen, Holds]:
    """Start `am <args>` with `card` held in `implement`, its old markers cleared, and return once it is held.

    On failure the child is stopped and the hold released before the error is raised.
    """
    holds = Holds(sandbox, [(card, HELD)])
    clear_marks(holds, card)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(card, HELD)
    except Exception:
        stopped(process)
        holds.release_all()
        raise
    return process, holds


def done_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[dict, str]:
    """Run `card` to its end with `contract_card_args`; return its entry and run id. A run not done raises."""
    entry = run_am(sandbox, pin, *contract_card_args(sandbox, card))
    if not (answered_ok(entry) and data_of(entry).get("status") == "done"):
        raise RecordingError(f"the setup run of {short_id(card)} did not end done: {printed(entry)}")
    return entry, run_id_of(entry)


def held_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[subprocess.Popen, Holds, str]:
    """Start `card`'s run held in `implement` and return once held and its one new run id is listed."""
    before = listed_run_ids(sandbox, pin)
    process, holds = hold_while(sandbox, pin, card, *contract_card_args(sandbox, card))
    try:
        run_id = wait_until(lambda: one_new_run(sandbox, pin, before), f"the run of {short_id(card)} to be listed")
    except Exception:
        stopped(process)
        holds.release_all()
        raise
    return process, holds, run_id


def killed_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[dict, str]:
    """Hold `card`'s run, `SIGKILL` `am`, kill the held stand-in by the pid it wrote, and release: the run is left
    `started` with a dead lease. Return the killed entry and the run id."""
    process, holds, run_id = held_card_run(sandbox, pin, card)
    try:
        stand_in = holds.wait_held(card, HELD)
        entry = kill_am(process, contract_card_args(sandbox, card))
        stop_group(stand_in)
    finally:
        stopped(process)
        holds.release_all()
    return entry, run_id


def cancel_applied(sandbox: Sandbox, pin: Pin, run_id: str) -> dict:
    """`am cancel` a held run and return its entry once the run has applied the request, so a release afterwards stops
    it at its next phase boundary. A refused cancel, or one never applied, raises `RecordingError`."""
    entry = run_am(sandbox, pin, "cancel", run_id, "--repo-dir", str(sandbox.root))
    if not answered_ok(entry):
        raise RecordingError(f"the cancel of the held run {run_id} was refused: {printed(entry)}")
    wait_until(lambda: control_handled(sandbox, pin, run_id, "cancel"), f"run {run_id} to apply the cancel")
    return entry


def canceled_card_run(sandbox: Sandbox, pin: Pin, card: str) -> tuple[list[dict], str]:
    """Hold `card`'s run, `cancel_applied` it, release and finish it; return `[cancel, finished]` and the run id. A run not
    `canceled` afterwards raises."""
    process, holds, run_id = held_card_run(sandbox, pin, card)
    try:
        cancel = cancel_applied(sandbox, pin, run_id)
        holds.release(card, HELD)
        finished = finish_am(process, contract_card_args(sandbox, card))
    finally:
        stopped(process)
        holds.release_all()
    status = data_of(run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root)))
    if (status.get("run") or {}).get("status") != "canceled":
        raise RecordingError(f"the setup run of {short_id(card)} was not canceled: {printed(cancel)}, then {printed(finished)}")
    return [cancel, finished], run_id


def done_milestone_run(sandbox: Sandbox, pin: Pin, milestone: str) -> tuple[dict, str]:
    """Run `milestone` to its end under `RESUME_PREFIX`, one slot, `--isolation none`; return its entry and run id."""
    entry = run_am(sandbox, pin, *milestone_args(sandbox, milestone, "--max-concurrent", "1", "--isolation", "none", prefix=RESUME_PREFIX))
    if not (answered_ok(entry) and data_of(entry).get("done") is True):
        raise RecordingError(f"the setup milestone run did not end done: {printed(entry)}")
    return entry, run_id_of(entry)


@dataclass(frozen=True)
class Expect:
    """What one labelled command must show.

    `kind` is `HELP` (exit 0, no envelope, stdout starting `USAGE_HEAD`), `USAGE` (exit 2, no envelope, no `"ok"` on
    stdout), `REFUSAL`
    (exit `exit_code`, a failed envelope of `error_type`) or `ANSWERED` (exit `exit_code`, an ok envelope).
    `fragments` must be in the text the kind reads (a help's flattened stdout, a usage error's flattened stderr, a
    refusal's message); `absent` must be in nothing the command printed.
    """

    kind: str
    exit_code: int
    error_type: str | None = None
    fragments: tuple[str, ...] = ()
    absent: tuple[str, ...] = ()


def help_text(*fragments: str, absent: Sequence[str] = ()) -> Expect:
    """A help text holding `fragments` and none of `absent`."""
    return Expect(HELP, 0, None, fragments, tuple(absent))


def usage(*fragments: str, absent: Sequence[str] = ()) -> Expect:
    """A usage error whose stderr holds `fragments`, printing none of `absent`."""
    return Expect(USAGE, 2, None, fragments, tuple(absent))


def refusal(error_type: str, *fragments: str, exit_code: int = 3) -> Expect:
    """A refusal as `error_type` whose message holds `fragments`."""
    return Expect(REFUSAL, exit_code, error_type, fragments)


def answered(exit_code: int = 0) -> Expect:
    """An ok envelope at `exit_code`."""
    return Expect(ANSWERED, exit_code)


@dataclass(frozen=True)
class Row:
    """One labelled command of a contract table: its argv and working folder, each `{name}` filled at run time, what
    it must show, the variables (`AM_VERIFY_JSON`) it runs with, and whether it is probed for what it created or run
    for its raw `--pretty` stdout."""

    label: str
    argv: tuple[str, ...]
    expect: Expect
    switches: tuple[tuple[str, str], ...] = ()
    cwd: str | None = None
    probe: bool = False
    pretty: bool = False


def expects_of(rows: Sequence[Row]) -> dict[str, Expect]:
    """Each row's `Expect`, by label, in the rows' order."""
    return {row.label: row.expect for row in rows}


def probed(rows: Sequence[Row]) -> list[str]:
    """The labels of the rows probed for what they created, in order."""
    return [row.label for row in rows if row.probe]


def prettied(rows: Sequence[Row]) -> list[str]:
    """The labels of the rows run for their raw `--pretty` stdout, in order."""
    return [row.label for row in rows if row.pretty]


def numbered(label: str, items: Sequence) -> list[tuple[str, object]]:
    """`[(label, item)]` for one item, else `[(f"{label}-1", first), (f"{label}-2", second), ...]`."""
    if len(items) == 1:
        return [(label, items[0])]
    return [(f"{label}-{index}", item) for index, item in enumerate(items, start=1)]


def flatten(text: str) -> str:
    """`text` with every `BOX` read as a space and every run of whitespace as one space."""
    return " ".join(text.replace(BOX, " ").split())


def filled(fragment: str, names: Mapping[str, str]) -> str:
    """`fragment` with each `{name}` replaced by `names[name]`; a fragment naming an unknown name stays as written."""
    try:
        return fragment.format_map(names)
    except (KeyError, IndexError, ValueError):
        return fragment


def names_of(value: dict) -> dict[str, str]:
    """The names a fragment may use: the body's cards, then `observed.names`."""
    observed = value.get("observed") or {}
    return {**(value.get("cards") or {}), **(observed.get("names") or {})}


def by_label(value: dict, label: str) -> dict | None:
    """The command `observed.labels` names `label`; None when no label is it."""
    labels = (value.get("observed") or {}).get("labels") or []
    if label not in labels or labels.index(label) >= len(value["commands"]):
        return None
    return value["commands"][labels.index(label)]


def entry_of(value: dict, label: str) -> dict:
    """`by_label`'s command, or `BLANK` when the body holds none."""
    found = by_label(value, label)
    return BLANK if found is None else found


def _read(entry: dict, kind: str) -> str:
    if kind == HELP:
        return flatten(entry["stdout"] or "")
    if kind == USAGE:
        return flatten(entry["stderr"] or "")
    return error_message(entry)


def _everything(entry: dict) -> str:
    shown = "" if entry["envelope"] is None else json.dumps(entry["envelope"])
    return flatten(f"{entry['stdout'] or ''} {entry['stderr'] or ''} {shown}")


def _shaped(entry: dict, expect: Expect) -> bool:
    envelope = entry["envelope"]
    if expect.kind == HELP:
        return entry["exit_code"] == 0 and envelope is None and (entry["stdout"] or "").strip().startswith(USAGE_HEAD)
    if expect.kind == USAGE:
        return entry["exit_code"] == 2 and envelope is None and '"ok"' not in (entry["stdout"] or "")
    if expect.kind == REFUSAL:
        return refused_as(entry, expect.error_type, expect.exit_code)
    return entry["exit_code"] == expect.exit_code and isinstance(envelope, dict) and envelope.get("ok") is True


def meets(entry: dict, expect: Expect, names: Mapping[str, str]) -> bool:
    """Whether `entry` has `expect`'s shape, holds each of its fragments (names filled) and prints none of `absent`."""
    text, printed_text = _read(entry, expect.kind), _everything(entry)
    present = all(flatten(filled(fragment, names)) in text for fragment in expect.fragments)
    return _shaped(entry, expect) and present and not any(word in printed_text for word in expect.absent)


def described(expect: Expect) -> str:
    """`expect` in words, for a failure message."""
    heads = {
        HELP: "exit 0 and a help text",
        USAGE: "exit 2 and a usage error with no envelope",
        REFUSAL: f"exit {expect.exit_code} refused as {expect.error_type}",
        ANSWERED: f"exit {expect.exit_code} with ok true",
    }
    parts = [heads[expect.kind]]
    if expect.fragments:
        parts.append(f"holding {list(expect.fragments)}")
    if expect.absent:
        parts.append(f"printing none of {list(expect.absent)}")
    return ", ".join(parts)


def labels_failures(value: dict) -> list[str]:
    """A `labels:` failure when `observed.labels` is not one label per command, or repeats one."""
    labels = (value.get("observed") or {}).get("labels")
    if not isinstance(labels, list) or len(labels) != len(value["commands"]):
        return [f"labels: {labels!r} for {len(value['commands'])} commands, expected one label per command"]
    repeated = sorted({label for label in labels if labels.count(label) > 1})
    return clause(not repeated, f"labels: {repeated} repeated, expected each label once")


def expect_failures(value: dict, label: str, expect: Expect) -> list[str]:
    """`[]` when the command labelled `label` meets `expect`; else one failure starting `<label>:`, or `label: <label>
    missing` when no command has the label."""
    entry = by_label(value, label)
    if entry is None:
        return [f"label: {label} missing"]
    return clause(meets(entry, expect, names_of(value)), f"{label}: {printed(entry)}, expected {described(expect)}")


def created_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """A `<label>:` failure for each label whose `observed.created` is not `[]`."""
    created = (value.get("observed") or {}).get("created") or {}
    failures: list[str] = []
    for label in labels:
        failures += clause(created.get(label) == [], f"{label}: created {created.get(label)!r}, expected nothing")
    return failures


def pretty_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """A `<label>:` failure for each label whose `observed.pretty` is not true."""
    pretty = (value.get("observed") or {}).get("pretty") or {}
    failures: list[str] = []
    for label in labels:
        failures += clause(
            pretty.get(label) is True, f"{label}: pretty {pretty.get(label)!r}, expected the envelope indented by two with sorted keys"
        )
    return failures


def contract_failures(value: dict, expects: Mapping[str, Expect], created: Sequence[str] = (), pretty: Sequence[str] = ()) -> list[str]:
    """The label check, each label's `Expect`, and the `created` and `pretty` clauses of the labels given."""
    failures = labels_failures(value)
    for label, expect in expects.items():
        failures += expect_failures(value, label, expect)
    return failures + created_failures(value, created) + pretty_failures(value, pretty)


def same_refusal(first: dict, second: dict) -> bool:
    """Whether two refusals have one error type and one message but for a heartbeat age."""
    errors = [(entry["envelope"] or {}).get("error") or {} for entry in (first, second)]
    return (
        refused_as(first, str(errors[0].get("type")))
        and errors[0].get("type") == errors[1].get("type")
        and AGE.sub("Ns ago", error_message(first)) == AGE.sub("Ns ago", error_message(second))
    )


def run_listed(entry: dict) -> list:
    """The ids of `data.runs` in an `am runs` entry, in its order."""
    return [row.get("id") for row in data_of(entry).get("runs") or [] if isinstance(row, dict)]


def run_shown(entry: dict) -> object:
    """`data.run.id` of an `am status` entry; None when it has none."""
    return (data_of(entry).get("run") or {}).get("id")


class Log:
    """The commands one contract scenario ran, in order, each under a label used once, and what was seen of them:
    `created` (what a probed command added to `data_tree`), `pretty` (whether a `--pretty` command's raw stdout was its
    envelope indented by two with sorted keys) and `names` (the run ids fragments may name)."""

    def __init__(self, sandbox: Sandbox, pin: Pin) -> None:
        self.sandbox = sandbox
        self.pin = pin
        self.commands: list[dict] = []
        self.labels: list[str] = []
        self.created: dict[str, list[str]] = {}
        self.pretty: dict[str, bool] = {}
        self.names: dict[str, str] = {}

    def add(self, label: str, entry: dict) -> dict:
        """Keep `entry` under `label` and return it; a label used twice raises `RecordingError`."""
        if label in self.labels:
            raise RecordingError(f"label {label} is used twice")
        self.labels.append(label)
        self.commands.append(entry)
        return entry

    def run(
        self,
        label: str,
        *args: str,
        sandbox: Sandbox | None = None,
        switches: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> dict:
        """`run_am` in `sandbox` (this log's when None), kept under `label`."""
        entry = run_am(sandbox or self.sandbox, self.pin, *args, switches=switches, cwd=cwd)
        return self.add(label, entry)

    def probe(
        self,
        label: str,
        *args: str,
        sandbox: Sandbox | None = None,
        switches: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> dict:
        """`run`, keeping in `created[label]` every path `data_tree` holds after the command and not before."""
        before = data_tree(self.sandbox)
        entry = self.run(label, *args, sandbox=sandbox, switches=switches, cwd=cwd)
        self.created[label] = [path for path in data_tree(self.sandbox) if path not in before]
        return entry

    def pretty_run(self, label: str, *args: str, sandbox: Sandbox | None = None, cwd: Path | None = None) -> dict:
        """`run` through `run_am_with_stdout`, keeping in `pretty[label]` whether the raw stdout was the envelope
        rendered as `json.dumps(envelope, indent=2, sort_keys=True)` and a newline."""
        entry, stdout = run_am_with_stdout(sandbox or self.sandbox, self.pin, *args, cwd=cwd)
        envelope = entry["envelope"]
        self.pretty[label] = envelope is not None and stdout == json.dumps(envelope, indent=2, sort_keys=True) + "\n"
        return self.add(label, entry)

    def name(self, name: str, run_id: str) -> str:
        """Let fragments name `run_id` as `{name}`; return `run_id`."""
        self.names[name] = run_id
        return run_id

    def row(self, row: Row, names: Mapping[str, str], sandbox: Sandbox | None = None) -> dict:
        """Run `row`: its argv and `cwd` with each `{name}` filled from `names`, its switches set, probed or read for
        `--pretty` as it says."""
        argv = [filled(part, names) for part in row.argv]
        cwd = None if row.cwd is None else Path(filled(row.cwd, names))
        if row.pretty:
            return self.pretty_run(row.label, *argv, sandbox=sandbox, cwd=cwd)
        runner = self.probe if row.probe else self.run
        return runner(row.label, *argv, sandbox=sandbox, switches=dict(row.switches) or None, cwd=cwd)

    def observed(self, **facts: object) -> dict:
        """The body's `observed`: `labels`, `created`, `pretty`, `names`, then `facts`."""
        return {"labels": list(self.labels), "created": dict(self.created), "pretty": dict(self.pretty), "names": dict(self.names), **facts}


def contract_body(log: Log, cards: dict, before: tuple, runs: list[dict], **facts: object) -> dict:
    """A format-2 body of `log`'s commands: `runs` as given, the final `am runs --repo-dir <root>`, the board and git
    sides since `before`, and `log.observed(**facts)`."""
    board, git_section = sides(before, log.sandbox)
    return {
        "cards": cards,
        "commands": log.commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(log.sandbox, log.pin, "runs", "--repo-dir", str(log.sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": log.observed(**facts),
    }


def example_entry(argv: Sequence[str], expect: Expect, names: Mapping[str, str] | None = None, data: object = None) -> dict:
    """A command entry that meets `expect`, its fragments filled from `names`; an `ANSWERED` one carries `data`
    (`{}` when None). For hand-building a passing body without `am`."""
    text = [filled(fragment, names or {}) for fragment in expect.fragments]
    entry = {"argv": list(argv), "exit_code": expect.exit_code, "envelope": None, "stdout": None, "stderr": ""}
    if expect.kind == HELP:
        return {**entry, "stdout": f"\n {USAGE_HEAD} {' '.join(argv)} [OPTIONS]\n\n" + "".join(f"{BOX} {part} {BOX}\n" for part in text)}
    if expect.kind == USAGE:
        return {**entry, "stdout": "", "stderr": f"Usage: am {' '.join(argv)}\n" + "".join(f"{BOX} {part} {BOX}\n" for part in text)}
    if expect.kind == REFUSAL:
        message = " ".join(text) or "refused"
        return {**entry, "envelope": {"ok": False, "error": {"type": expect.error_type, "message": message}}}
    return {**entry, "envelope": {"ok": True, "data": {} if data is None else data}}


def example_value(
    cards: dict,
    names: dict,
    expects: Mapping[str, Expect],
    *,
    created: Sequence[str] = (),
    pretty: Sequence[str] = (),
    data: Mapping[str, object] | None = None,
    observed: Mapping[str, object] | None = None,
) -> dict:
    """A hand-built body whose commands meet `expects` in order, each argv its label; `created` labels created
    nothing, `pretty` labels were indented; `data` gives an `ANSWERED` label its data; `observed` adds facts."""
    every = {**cards, **names}
    commands = [example_entry([label], expect, every, (data or {}).get(label)) for label, expect in expects.items()]
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [],
        "listing": example_entry(["runs"], answered(), every, {"runs": []}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {
            "labels": list(expects),
            "created": {label: [] for label in created},
            "pretty": {label: True for label in pretty},
            "names": dict(names),
            **(observed or {}),
        },
    }
