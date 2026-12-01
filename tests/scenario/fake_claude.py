"""A scripted stand-in for the `claude` executable, driven by the brief on disk alone.

Copied to a folder as an executable named `claude` and put first on `PATH`, it reads the brief's path out of the
`-p` sentence, and the absolute result path and the JSON Schema out of the brief's `## Result contract` section. A
brief without that section makes it fail: it has no other way to learn either. It writes a schema-shaped result,
does each phase's git work, and appends one line per launch to `LOG_NAME` beside the run directory.

Switches that are never in the brief change what it does: the marker files `REVIEW_FAIL_MARKER`,
`IMPLEMENT_EDITS_MARKER` and `PKILL_MARKER` in the repository's git common dir, and the environment variables
`RESOLVER_ENV`, `RENDEZVOUS_DIR_ENV` with `RENDEZVOUS_COUNT_ENV`, `HOLD_DIR_ENV` with `HOLD_PHASE_ENV` or with
`HOLD_AT_ENV` (a targeted hold), `USAGE_LIMIT_ENV` and `CRITIC_BLOCKS_ENV`. The resolve phase learns the tip and the
conflicting files from the brief's `## merge_tip` and `## conflict_files` and nowhere else.

Standard library only: it runs under a bare `#!<python>` line.
"""

import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path


class FakeClaudeError(RuntimeError):
    """The fake cannot do its job from the brief it was given."""


PROMPT_SENTENCE = re.compile(
    r"^Read (?P<path>.+?) and follow the instructions in it exactly\."
)
"""The sentence the `-p` argument carries; its `path` group is the brief's path."""

PHASE_HEADER = re.compile(r"^# phase: (?P<phase>\S+)\n# role: (?P<role>\S+)$", re.M)
"""The brief's two-line head, naming the phase and the role."""


def prompt_path_from_argv(argv):
    """The brief's path, out of the adapter's `-p` sentence."""
    if "-p" not in argv:
        raise FakeClaudeError(f"no -p argument in argv: {argv!r}")
    sentence = argv[argv.index("-p") + 1]
    found = PROMPT_SENTENCE.match(sentence)
    if found is None:
        raise FakeClaudeError(
            f"the -p text is not the adapter's instruction sentence: {sentence!r}"
        )
    return Path(found.group("path"))


def phase_of(text):
    """The phase name the rendered prompt's header states."""
    found = PHASE_HEADER.search(text)
    if found is None:
        raise FakeClaudeError("the brief carries no `# phase:`/`# role:` header")
    return found.group("phase")


RESULT_HEADING = "## Result contract"
"""The heading of the brief's result contract, matched as a literal."""

RESULT_PATH_LEAD = "write your result as valid JSON to exactly this path:"
"""The sentence that comes immediately before the result path in the contract."""

SCHEMA_FENCE = re.compile(r"```json\n(?P<schema>.*?)\n```", re.S)

SECTION = re.compile(r"^## (?P<name>.+)$", re.M)
"""Any `## ` heading. Names are taken verbatim and matched case-sensitively, so an
inlined document's own `## Verification` heading is never read as the
`verification` input."""


def _contract(text):
    start = text.find(RESULT_HEADING)
    if start < 0:
        raise FakeClaudeError(
            f"the brief has no {RESULT_HEADING!r} section, so it names no result "
            "path and no schema; this fake has no other way to learn either "
            "(addendum R2)"
        )
    return text[start:]


def result_path_of(text):
    """The absolute result path the contract names."""
    contract = _contract(text)
    lead = contract.find(RESULT_PATH_LEAD)
    if lead < 0:
        raise FakeClaudeError(
            f"the {RESULT_HEADING!r} section does not say {RESULT_PATH_LEAD!r}"
        )
    for line in contract[lead + len(RESULT_PATH_LEAD) :].splitlines():
        if line.strip():
            return Path(line.strip())
    raise FakeClaudeError("the result contract names no path after its lead line")


def schema_of(text):
    """The JSON Schema embedded in the contract, as a dict."""
    found = SCHEMA_FENCE.search(_contract(text))
    if found is None:
        raise FakeClaudeError("the result contract embeds no ```json schema fence")
    return json.loads(found.group("schema"))


def sections(text):
    """Every `## <name>` section below the `# phase:` header, first wins."""
    head = PHASE_HEADER.search(text)
    body = text[head.end() :] if head is not None else text
    marks = list(SECTION.finditer(body))
    found = {}
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(body)
        found.setdefault(mark.group("name"), body[mark.end() : end].strip("\n"))
    return found


def payload_from_schema(schema, defs=None):
    """A schema-shaped payload: every declared property at its type's zero value.

    Generated rather than hardcoded, so this fake cannot drift away from the
    models the run validates against. Values that a *gate* needs (a real
    summary, a real commit count) are set afterwards by `override`.
    """
    table = schema.get("$defs", {}) if defs is None else defs
    return {
        name: _value_for(node, table)
        for name, node in schema.get("properties", {}).items()
    }


def _value_for(node, defs):
    if "$ref" in node:
        name = node["$ref"].rsplit("/", 1)[-1]
        if name not in defs:
            raise FakeClaudeError(f"the schema references unknown $def {name!r}")
        return payload_from_schema(defs[name], defs)
    if "anyOf" in node:
        options = node["anyOf"]
        if any(option.get("type") == "null" for option in options):
            return None
        return _value_for(options[0], defs)
    kind = node.get("type")
    if kind == "object":
        return payload_from_schema(node, defs)
    if kind == "array":
        return []
    if kind == "string":
        return ""
    if kind in ("integer", "number"):
        return 0
    if kind == "boolean":
        return False
    raise FakeClaudeError(f"no default value for schema node {node!r}")


def override(payload, **fields):
    """Set each named field, refusing a name the schema did not produce.

    The refusal is the drift detector: if a result model renames a field, this
    fake stops instead of writing a well-typed payload that every gate then
    reads as `None`.
    """
    for name, value in fields.items():
        if name not in payload:
            raise FakeClaudeError(
                f"the embedded schema has no field {name!r} "
                f"(it has: {sorted(payload)})"
            )
        payload[name] = value
    return payload


SUMMARY = (
    "the fake claude executable drove this phase from the brief on disk alone: "
    "it parsed the result contract, generated a payload from the embedded JSON "
    "Schema, and wrote it to exactly the path the contract named."
)
"""A real summary: longer than 60 characters, and no placeholder."""

IMPLEMENTATION_NAME = "IMPLEMENTATION.md"
"""The one file the fake coder writes, so its commit is not empty.

The spec and the plan are committed before `implement` runs, and the fake does
no work the engine owes, so it writes the one file a real coder would have
written.
"""

LOG_NAME = "fake-claude.log"
"""The cwd log, written beside the run directory and never inside the
worktree, so a clean-worktree assertion stays meaningful."""

REVIEW_FAIL_MARKER = "fake-claude-review-fail"
"""A file, in the repo's git common dir, naming branches whose review must fail.

One branch per line. It is test-controlled and found from this process's own
cwd through `git rev-parse --git-common-dir`, so it sits inside `.git`: it is
in no worktree's tree and never shows in `git status`. It is compared with
the review brief's `## branch` section, so the brief is still what picks the
subtask. This is not an env var or an argv flag, and the fake computes nothing
it could not read.
"""

REVIEW_FAIL_PORCELAIN = "?? fake-claude: the review-fail marker names this branch"
"""What a failing review reports as `porcelain`. Non-empty, so a gate that
asks for a clean tree blocks on it, and worded so the escalation detail says why."""

IMPLEMENT_EDITS_MARKER = "fake-claude-implement-edits"
"""A JSON file, in the repo's git common dir, of files a subtask's implement writes.

It maps a branch to `{repo-relative path: full file content}`. It is found from
this process's own cwd through `git rev-parse --git-common-dir`, like
`REVIEW_FAIL_MARKER`, so it is in no worktree's tree. It is keyed by the
implement brief's `## branch` section, so the brief still picks the subtask.
The marker only says what that subtask's files contain, so two stories can be
made to edit the same line. No marker, or no entry for the branch, changes
nothing.
"""

RESOLVER_ENV = "FAKE_CLAUDE_RESOLVER"
"""Test scaffolding, never in a brief: how the resolve phase behaves.

Unset or empty resolves the merge. `refuse` claims `resolved: true` and leaves
the merge exactly as it found it (no edit, no add, no commit), so only git,
never the flag, can show the merge is unfinished. Any other value is a typo
and fails the fake."""

RESOLVER_REFUSE = "refuse"

REFUSE_SUMMARY = (
    "the fake claude executable was told to refuse: it claims the merge is "
    "resolved but left MERGE_HEAD, the conflict markers and the index exactly "
    "as it found them."
)

RENDEZVOUS_DIR_ENV = "FAKE_CLAUDE_RENDEZVOUS_DIR"
"""Test scaffolding, never in a brief: a directory where each implement leaves a
marker named for its cwd and then waits for other lanes' markers. Unset or
empty means no rendezvous at all. Set, a run can only finish if enough lanes
were inside implement at the same time."""

RENDEZVOUS_COUNT_ENV = "FAKE_CLAUDE_RENDEZVOUS_COUNT"
"""How many markers implement waits for; a whole number of at least 1."""

RENDEZVOUS_TIMEOUT = 20.0
"""Seconds to wait before failing. Read at call time, so a test can patch it."""

RENDEZVOUS_POLL = 0.05
"""Seconds between marker counts."""

RENDEZVOUS_SUFFIX = ".arrived"
"""Only files with this suffix count, so nothing else in the dir can release a wait."""


def rendezvous_marker_name(cwd):
    """A filesystem-safe marker name that is the same on every run for one cwd.

    Hashed rather than escaped, so a path of any shape or length is safe. One
    name per cwd means a retried implement in the same worktree counts once.
    """
    digest = hashlib.sha256(str(Path(cwd).resolve()).encode("utf-8")).hexdigest()
    return digest[:16] + RENDEZVOUS_SUFFIX


def _rendezvous_count(raw):
    try:
        needed = int(raw)
    except (TypeError, ValueError):
        raise FakeClaudeError(
            f"{RENDEZVOUS_DIR_ENV} is set but {RENDEZVOUS_COUNT_ENV} is {raw!r}, "
            "not a whole number"
        ) from None
    if needed < 1:
        raise FakeClaudeError(
            f"{RENDEZVOUS_COUNT_ENV} must be at least 1, got {needed}"
        )
    return needed


def rendezvous(cwd):
    """Leave this cwd's marker and wait until enough lanes have left theirs.

    A no-op unless `RENDEZVOUS_DIR_ENV` is set. Markers are never removed, so
    once a run reaches the count every later implement passes straight through.
    """
    directory = os.environ.get(RENDEZVOUS_DIR_ENV)
    if not directory:
        return
    needed = _rendezvous_count(os.environ.get(RENDEZVOUS_COUNT_ENV))
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / rendezvous_marker_name(cwd)).write_text(f"{cwd}\n", encoding="utf-8")
    deadline = time.monotonic() + RENDEZVOUS_TIMEOUT
    while True:
        seen = len(list(folder.glob(f"*{RENDEZVOUS_SUFFIX}")))
        if seen >= needed:
            return
        if time.monotonic() >= deadline:
            raise FakeClaudeError(
                f"rendezvous in {folder} timed out after {RENDEZVOUS_TIMEOUT}s: "
                f"saw {seen} of {needed} marker(s)"
            )
        time.sleep(RENDEZVOUS_POLL)


HOLD_DIR_ENV = "FAKE_CLAUDE_HOLD_DIR"
"""Test scaffolding, never in a brief: where a held phase announces itself and waits.

Unset or empty means no hold at all. Set, the hold phase writes
`<dir>/<short id><HOLD_SUFFIX>` holding this process's pid, then waits for
`<dir>/<short id><RELEASE_SUFFIX>`, polling every `RENDEZVOUS_POLL` and giving
up after `RENDEZVOUS_TIMEOUT`. Whether and where to hold comes from the
environment alone; which card is held is the card the brief's own result path
names (`<run dir>/<card id>/<phase>.<n>/result.json`). A test uses it to keep
a run live for exactly as long as it needs."""

HOLD_PHASE_ENV = "FAKE_CLAUDE_HOLD_PHASE"
"""Which phase holds. Unset or empty means `HOLD_DEFAULT_PHASE`."""

HOLD_DEFAULT_PHASE = "implement"

HOLD_PHASES = (
    "explore",
    "spec",
    "validate_spec",
    "plan",
    "validate_plan",
    "implement",
    "review",
    "resolve",
)
"""Every phase `build_result` knows. A hold phase outside it is a typo and stops
the fake, instead of silently never holding."""

HOLD_SUFFIX = ".held"
RELEASE_SUFFIX = ".release"

HOLD_AT_ENV = "FAKE_CLAUDE_HOLD_AT"
"""Test scaffolding, never in a brief: which card holds in which phase.

A comma-separated list of `<short id>:<phase>` pairs, the short id the first
eight hex of a card id in lower case and the phase one of `HOLD_PHASES`. Unset
or empty means no targeted hold. Set, it needs `HOLD_DIR_ENV`, may not be set
with `HOLD_PHASE_ENV`, and turns the untargeted hold off. A launch whose own
card and phase form a listed pair writes `<dir>/<short id>.<phase>.held`
holding its pid, then waits for `<dir>/<short id>.<phase>.release`."""

HOLD_AT_TIMEOUT = 120.0
"""Seconds a targeted hold waits for its release before failing. Read at call time, so a test can patch it."""

_HOLD_SHORT = re.compile(r"^[0-9a-f]{8}$")

_HEX32 = re.compile(r"^[0-9a-fA-F]{32}$")


def short_id(card_id):
    """The first eight hex digits of a card id, lower-cased; anything else is refused."""
    hex_only = str(card_id).replace("-", "")
    if not _HEX32.match(hex_only):
        raise FakeClaudeError(f"not a card id: {card_id!r}")
    return hex_only[:8].lower()


def hold_pairs():
    """The `(short id, phase)` pairs `HOLD_AT_ENV` lists, or `None` when it is unset or empty.

    A malformed pair, `HOLD_DIR_ENV` unset, or `HOLD_PHASE_ENV` set beside it
    stops the fake, naming the variable and its value.
    """
    raw = os.environ.get(HOLD_AT_ENV, "")
    if raw == "":
        return None
    if not os.environ.get(HOLD_DIR_ENV):
        raise FakeClaudeError(f"{HOLD_AT_ENV} is {raw!r} but {HOLD_DIR_ENV} is not set: a targeted hold needs its folder")
    if os.environ.get(HOLD_PHASE_ENV):
        raise FakeClaudeError(
            f"{HOLD_AT_ENV} is {raw!r} and {HOLD_PHASE_ENV} is {os.environ[HOLD_PHASE_ENV]!r}: set one or the other"
        )
    pairs = set()
    for item in raw.split(","):
        short, _, phase = item.partition(":")
        if not _HOLD_SHORT.match(short) or phase not in HOLD_PHASES:
            raise FakeClaudeError(
                f"{HOLD_AT_ENV} is {raw!r}: {item!r} is not <8 lower-case hex>:<phase>, the phase one of {list(HOLD_PHASES)}"
            )
        pairs.add((short, phase))
    return pairs


def hold_at(phase, result_path):
    """Hold this launch when its own card and `phase` form a pair of `HOLD_AT_ENV`; a no-op otherwise.

    The pairs are checked on every launch, so a typo stops the fake instead of
    silently holding nothing. The marker is written to a temp name and renamed
    into place, so a test that sees `.held` always reads a whole pid.
    """
    pairs = hold_pairs()
    if not pairs or phase not in {listed for _short, listed in pairs}:
        return
    card = short_id(Path(result_path).parents[1].name)
    if (card, phase) not in pairs:
        return
    folder = Path(os.environ[HOLD_DIR_ENV])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{card}.{phase}"
    staging = folder / f".{name}{HOLD_SUFFIX}.tmp"
    staging.write_text(f"{os.getpid()}\n", encoding="utf-8")
    os.replace(staging, folder / f"{name}{HOLD_SUFFIX}")
    release = folder / f"{name}{RELEASE_SUFFIX}"
    deadline = time.monotonic() + HOLD_AT_TIMEOUT
    while not release.exists():
        if time.monotonic() >= deadline:
            raise FakeClaudeError(f"hold at {card}:{phase} timed out after {HOLD_AT_TIMEOUT}s: {release} was never written")
        time.sleep(RENDEZVOUS_POLL)


def hold(phase, result_path):
    """Announce this card's `phase` and wait for its release. A no-op unless armed.

    With `HOLD_AT_ENV` set, the targeted hold (`hold_at`) decides alone and the
    untargeted one is off. The marker is written to a temp name and renamed
    into place, so a test that sees `.held` always reads a whole pid.
    """
    if os.environ.get(HOLD_AT_ENV, ""):
        hold_at(phase, result_path)
        return
    directory = os.environ.get(HOLD_DIR_ENV)
    if not directory:
        return
    wanted = os.environ.get(HOLD_PHASE_ENV) or HOLD_DEFAULT_PHASE
    if wanted not in HOLD_PHASES:
        raise FakeClaudeError(
            f"{HOLD_PHASE_ENV} is {wanted!r}, not a phase this fake runs "
            f"(one of {list(HOLD_PHASES)})"
        )
    if phase != wanted:
        return
    card = short_id(Path(result_path).parents[1].name)
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    staging = folder / f".{card}{HOLD_SUFFIX}.tmp"
    staging.write_text(f"{os.getpid()}\n", encoding="utf-8")
    os.replace(staging, folder / f"{card}{HOLD_SUFFIX}")
    release = folder / f"{card}{RELEASE_SUFFIX}"
    deadline = time.monotonic() + RENDEZVOUS_TIMEOUT
    while not release.exists():
        if time.monotonic() >= deadline:
            raise FakeClaudeError(
                f"hold in {folder} timed out after {RENDEZVOUS_TIMEOUT}s: "
                f"{release} was never written"
            )
        time.sleep(RENDEZVOUS_POLL)


USAGE_LIMIT_ENV = "FAKE_CLAUDE_USAGE_LIMIT"
"""Test scaffolding, never in a brief: the path of a JSON table of usage-limit hits.

Unset or empty means the fake never reports one. Set, it names a file the test
wrote, mapping a phase to `{"hits": n, "line": "<stdout line>"}`: while `hits`
is above zero the fake spends one, writes the file back, prints `line` and
exits 1 without a result, as the real CLI does when the account's limit is
spent. The line comes from the file alone, so a test controls the reset time."""


def usage_limit_line(phase):
    """The limit line this launch must print, spending one hit, or `None`."""
    raw = os.environ.get(USAGE_LIMIT_ENV, "")
    if raw == "":
        return None
    path = Path(raw)
    if not path.is_file():
        raise FakeClaudeError(f"{USAGE_LIMIT_ENV} names {path}, which is not a file")
    table = json.loads(path.read_text(encoding="utf-8"))
    entry = table.get(phase)
    if not entry or entry["hits"] <= 0:
        return None
    entry["hits"] -= 1
    path.write_text(json.dumps(table, sort_keys=True), encoding="utf-8")
    return entry["line"]


CRITIC_BLOCKS_ENV = "FAKE_CLAUDE_CRITIC_BLOCKS"
"""Test scaffolding, never in a brief: the path of a JSON budget of critic blocks.

Unset or empty means no critic ever blocks. Set,
it names a file the test wrote, mapping a critic phase (one of
`CRITIC_PHASES`) to how many more times it must block, from 0 to
`MAX_CRITIC_BLOCKS`. Each block spends one and writes the file back, so a
count of 1 blocks once and then passes, and 2 blocks twice. Which critic
blocks, and how often, comes from this file alone, never from the brief;
the whole file is checked on every critic call, so a typo stops the fake
instead of reading as "no block"."""

CRITIC_PHASES = ("validate_spec", "validate_plan")
"""The two critic phases, the only keys a budget may name."""

MAX_CRITIC_BLOCKS = 2
"""The highest count a budget may give: one loop plus the block that escalates."""

CRITIC_BLOCK_REASON = (
    "fake-claude critic: the critic-blocks budget told this critic to block"
)
"""The `reason` of every blocked critic result. Fixed, so a test can find it in
the looped-to phase's `## feedback` and in the escalation detail."""


def _critic_budget(path):
    """The budget file's table, refused whole unless every entry is well formed."""
    if not path.is_file():
        raise FakeClaudeError(f"{CRITIC_BLOCKS_ENV} names {path}, which is not a file")
    try:
        table = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise FakeClaudeError(
            f"{CRITIC_BLOCKS_ENV} names {path}, which is not valid JSON: {error}"
        ) from None
    if not isinstance(table, dict):
        raise FakeClaudeError(
            f"{CRITIC_BLOCKS_ENV} names {path}, which is not a JSON object of "
            "critic phases"
        )
    for name, count in table.items():
        if name not in CRITIC_PHASES:
            raise FakeClaudeError(
                f"{CRITIC_BLOCKS_ENV} names {path}, whose key {name!r} is not a "
                f"critic phase (one of {list(CRITIC_PHASES)})"
            )
        if (
            isinstance(count, bool)
            or not isinstance(count, int)
            or not 0 <= count <= MAX_CRITIC_BLOCKS
        ):
            raise FakeClaudeError(
                f"{CRITIC_BLOCKS_ENV} names {path}, which gives {name!r} {count!r} "
                f"blocks; a count is a whole number from 0 to {MAX_CRITIC_BLOCKS}"
            )
    return table


def critic_blocks(phase):
    """`True`, spending one block, when the budget says `phase` must block now.

    A no-op returning `False` unless `CRITIC_BLOCKS_ENV` is set. The file is
    only rewritten when a block is spent.
    """
    raw = os.environ.get(CRITIC_BLOCKS_ENV, "")
    if raw == "":
        return False
    path = Path(raw)
    table = _critic_budget(path)
    remaining = table.get(phase, 0)
    if remaining == 0:
        return False
    table[phase] = remaining - 1
    path.write_text(json.dumps(table, sort_keys=True), encoding="utf-8")
    return True


def _common_dir_file(cwd, name):
    """`<git common dir>/<name>`, found from `cwd`.

    The common dir is relative (`.git`) in a main checkout and absolute in a
    linked worktree; joining it onto `cwd` handles both.
    """
    common = git(cwd, "rev-parse", "--git-common-dir").strip()
    return Path(cwd) / common / name


def review_fail_branches(cwd):
    """The branches the review-fail marker names, or an empty set when there is none."""
    marker = _common_dir_file(cwd, REVIEW_FAIL_MARKER)
    if not marker.is_file():
        return set()
    return {
        line.strip()
        for line in marker.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


PKILL_MARKER = "fake-claude-pkill"
"""A JSON file, in the repo's git common dir, of `pkill -f` patterns every implement runs.

A JSON list of strings, run in list order: JSON so that the empty pattern
`''` can be written. Found from this process's own cwd through
`git rev-parse --git-common-dir`, like `REVIEW_FAIL_MARKER`, so it is in no
worktree's tree. Not keyed by branch: every implement of the run runs the
whole list, after the hold and before any work. A test uses it to make an
agent signal everything it can see. No marker changes nothing, and the log
entry gets no `pkill` key.
"""

PKILL_COMMAND = ("pkill", "-f")

INIT_CMDLINE = Path("/proc/1/cmdline")
"""Whose first argument says whether this process is inside bwrap's PID namespace."""


def parse_pkill_marker(text, marker):
    """The marker's patterns: a JSON list of strings, `""` included, or `FakeClaudeError`."""
    try:
        patterns = json.loads(text)
    except json.JSONDecodeError as error:
        raise FakeClaudeError(
            f"the pkill marker {marker} is not valid JSON: {error}"
        ) from None
    if not isinstance(patterns, list) or not all(
        isinstance(pattern, str) for pattern in patterns
    ):
        raise FakeClaudeError(
            f"the pkill marker {marker} is not a JSON list of pattern strings"
        )
    return patterns


def pkill_patterns(cwd):
    """The pkill marker's patterns, or `None` when there is no marker (or no repo)."""
    try:
        marker = _common_dir_file(cwd, PKILL_MARKER)
    except FakeClaudeError:
        return None
    if not marker.is_file():
        return None
    return parse_pkill_marker(marker.read_text(encoding="utf-8"), marker)


def init_argv(path=None):
    """`/proc/1/cmdline` split on NUL, or `[]` when it cannot be read."""
    try:
        raw = (INIT_CMDLINE if path is None else Path(path)).read_bytes()
    except OSError:
        return []
    return [part.decode("utf-8", "surrogateescape") for part in raw.split(b"\0") if part]


def in_bwrap_namespace(argv):
    """Whether pid 1 is bwrap: its first argument's basename is exactly `bwrap`."""
    return bool(argv) and Path(argv[0]).name == "bwrap"


def run_pkill(argv):
    """Run one `pkill` argv quietly and return its exit code (1 = nothing matched)."""
    return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True).returncode


def run_pkills(patterns, runner=None, read_init=None):
    """Run `pkill -f <pattern>` per pattern, in order, and record each exit code.

    Safety guard: an empty pattern runs only inside bwrap's PID namespace,
    judged by `/proc/1`'s first argument. Otherwise the whole list is refused
    before any pattern runs: un-isolated, `pkill -f ''` signals every process
    of this user. SIGTERM, pkill's default signal, is ignored while the
    pkills run, so `pkill -f ''` in the namespace does not end this fake, and
    the previous handler is restored afterwards, error or not. `runner` and
    `read_init` default to `run_pkill` and `init_argv`, looked up at call time.
    """
    if "" in patterns:
        argv = (init_argv if read_init is None else read_init)()
        if not in_bwrap_namespace(argv):
            raise FakeClaudeError(
                "refusing `pkill -f ''` outside a bwrap PID namespace: /proc/1 "
                f"runs {argv[:1]!r}, and un-isolated it would signal every "
                "process of this user"
            )
    run = run_pkill if runner is None else runner
    previous = signal.signal(signal.SIGTERM, signal.SIG_IGN)
    try:
        return [
            {"pattern": pattern, "returncode": run([*PKILL_COMMAND, pattern])}
            for pattern in patterns
        ]
    finally:
        signal.signal(signal.SIGTERM, previous)


def log_path(result_path):
    """`<run dir>/fake-claude.log`, derived from the result path alone.

    An attempt's folder is `<run dir>/<card>/<phase>.<n>`, so the run directory
    is the result file's third parent. Derived, not configured: this fake gets
    nothing but the brief.
    """
    return Path(result_path).parents[2] / LOG_NAME


def git(cwd, *args):
    """Run one git command in `cwd`, raising `FakeClaudeError` on failure."""
    completed = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if completed.returncode != 0:
        raise FakeClaudeError(
            f"git {' '.join(args)} failed in {cwd}: "
            f"{completed.stderr.strip() or completed.stdout.strip()}"
        )
    return completed.stdout


def plan_hash_of(path):
    """A plan hash: the first 8 hex chars of the file's sha256."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:8]


def _document(cwd, relative, kind):
    """Write the document the phase's `writes:` template declared."""
    path = Path(cwd) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {kind} for this card\n\n{SUMMARY}\n", encoding="utf-8")
    return path


def _section(found, name, phase):
    if name not in found:
        raise FakeClaudeError(
            f"the {phase!r} brief has no `## {name}` section "
            f"(it has: {sorted(found)})"
        )
    return found[name].strip()


def _inside_worktree(relative, marker):
    """`relative` as a `Path`, refusing anything that could land outside the cwd."""
    path = Path(relative)
    if not relative or path.is_absolute() or ".." in path.parts:
        raise FakeClaudeError(
            f"the implement-edits marker {marker} names {relative!r}, which is "
            "not a path inside the worktree"
        )
    return path


def implement_edits(cwd, found, phase):
    """The files the implement-edits marker gives the brief's `## branch`, or `{}`.

    No marker means `{}` without reading the brief, so an implement brief that
    carries no `## branch` still works when no test asked for edits.
    """
    marker = _common_dir_file(cwd, IMPLEMENT_EDITS_MARKER)
    if not marker.is_file():
        return {}
    branch = _section(found, "branch", phase)
    try:
        table = json.loads(marker.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise FakeClaudeError(
            f"the implement-edits marker {marker} is not valid JSON: {error}"
        ) from None
    if not isinstance(table, dict):
        raise FakeClaudeError(
            f"the implement-edits marker {marker} is not a JSON object of branches"
        )
    entry = table.get(branch, {})
    if not isinstance(entry, dict) or not all(
        isinstance(name, str) and isinstance(content, str)
        for name, content in entry.items()
    ):
        raise FakeClaudeError(
            f"the implement-edits marker {marker} entry for {branch!r} is not an "
            "object of path -> content strings"
        )
    return {_inside_worktree(name, marker): content for name, content in entry.items()}


def _is_marker(bare, sigil):
    """A conflict-marker line: the seven-character sigil alone or followed by a space."""
    return bare == sigil or bare.startswith(sigil + " ")


def keep_both_sides(text):
    """`text` with every conflict hunk replaced by its two sides, ours then theirs.

    The marker lines go, and so does a diff3/zdiff3 `|||||||` base section, so
    a developer's `merge.conflictStyle` cannot break the fake. A `=======` line
    counts only inside a hunk, so a markdown underline survives. Line endings
    are kept as they were. A hunk that never closes is refused rather than
    half-rewritten.
    """
    kept = []
    state = None
    for line in text.splitlines(keepends=True):
        bare = line.rstrip("\r\n")
        if state is None:
            if _is_marker(bare, "<<<<<<<"):
                state = "ours"
            else:
                kept.append(line)
        elif state == "ours" and _is_marker(bare, "|||||||"):
            state = "base"
        elif state in ("ours", "base") and bare == "=======":
            state = "theirs"
        elif state == "theirs" and _is_marker(bare, ">>>>>>>"):
            state = None
        elif state != "base":
            kept.append(line)
    if state is not None:
        raise FakeClaudeError(
            "a conflict hunk is never closed: no `>>>>>>>` line after its `<<<<<<<`"
        )
    return "".join(kept)


def resolver_mode():
    """`"resolve"` or `RESOLVER_REFUSE`, from `RESOLVER_ENV`. Anything else is refused."""
    raw = os.environ.get(RESOLVER_ENV, "")
    if raw == "":
        return "resolve"
    if raw == RESOLVER_REFUSE:
        return RESOLVER_REFUSE
    raise FakeClaudeError(
        f"{RESOLVER_ENV} must be unset, empty or {RESOLVER_REFUSE!r}, got {raw!r}"
    )


def conflict_files_of(found, phase):
    """The brief's `## conflict_files`: a JSON list of non-empty path strings."""
    raw = _section(found, "conflict_files", phase)
    try:
        files = json.loads(raw)
    except json.JSONDecodeError:
        raise FakeClaudeError(
            f"the {phase!r} brief's `## conflict_files` is not JSON: {raw!r}"
        ) from None
    if not isinstance(files, list) or not all(
        isinstance(name, str) and name for name in files
    ):
        raise FakeClaudeError(
            f"the {phase!r} brief's `## conflict_files` is not a JSON list of "
            f"paths: {raw!r}"
        )
    return files


def check_merge_head(cwd, tip):
    """Refuse unless `MERGE_HEAD` in `cwd` is the commit the brief's `merge_tip` names."""
    probe = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--verify", "--quiet", "MERGE_HEAD"],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        raise FakeClaudeError(
            f"no merge is in progress in {cwd} (no MERGE_HEAD), yet the brief's "
            f"merge_tip is {tip!r}"
        )
    merge_head = probe.stdout.strip()
    wanted = git(cwd, "rev-parse", "--verify", f"{tip}^{{commit}}").strip()
    if merge_head != wanted:
        raise FakeClaudeError(
            f"MERGE_HEAD in {cwd} is {merge_head}, not the brief's merge_tip "
            f"{tip!r} ({wanted})"
        )


def build_result(phase, payload, text, cwd):
    """The phase's result: the schema skeleton, with what the gates need set.

    A critic blocks only when the critic-blocks budget says so, never because
    of the brief. `implement` meets the rendezvous first, then reads its
    inputs and the implement-edits marker before it writes anything, so an
    unmet rendezvous or a bad marker leaves the tree untouched. Its trailer
    hash is the brief's `## plan_hash`, never a hash of the plan. The file it
    writes names the brief's plan, so a subtask stacked on another's branch
    still has a change to commit; when nothing changed it commits nothing and
    reports `resumed`. A review of a branch the review-fail marker names
    reports one finding, one unresolved blocker and `REVIEW_FAIL_PORCELAIN`.
    `resolve` checks the resolver switch, both brief sections, that the merge
    in the cwd is the brief's and that every listed file is there, before it
    touches anything; refusing, it claims `resolved` and leaves the merge to
    git.
    """
    found = sections(text)
    if phase == "explore":
        suite = json.loads(_section(found, "verification", phase))
        override(
            payload["verification"], full_suite=suite, typecheck="", lint=[]
        )
        return override(
            payload,
            refused=False,
            reason=None,
            summary=SUMMARY,
            verification=payload["verification"],
        )
    if phase in CRITIC_PHASES:
        if critic_blocks(phase):
            return override(
                payload, blockers=True, reason=CRITIC_BLOCK_REASON, summary=SUMMARY
            )
        return override(payload, blockers=False, reason=None, summary=SUMMARY)
    if phase == "spec":
        relative = _section(found, "spec_path", phase)
        _document(cwd, relative, "spec")
        return override(payload, path=relative, note=None)
    if phase == "plan":
        relative = _section(found, "plan_path", phase)
        _document(cwd, relative, "plan")
        return override(payload, path=relative, self_reviewed=True, note=None)
    if phase == "implement":
        rendezvous(cwd)
        digest = _section(found, "plan_hash", phase)
        relative = _section(found, "plan_path", phase)
        edits = implement_edits(cwd, found, phase)
        (Path(cwd) / IMPLEMENTATION_NAME).write_text(
            f"# implementation of {relative}\n\n{SUMMARY}\n", encoding="utf-8"
        )
        for path, content in edits.items():
            target = Path(cwd) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        git(cwd, "add", "-A")
        resumed = git(cwd, "status", "--porcelain").strip() == ""
        if not resumed:
            git(cwd, "commit", "-m", f"feat: implement this card\n\nPlan-Hash: {digest}")
        return override(
            payload,
            blocked=False,
            blocked_reason=None,
            resumed=resumed,
            plan_hash=digest,
            report=SUMMARY,
        )
    if phase == "review":
        relative = _section(found, "plan_path", phase)
        base = _section(found, "base_branch", phase)
        branch = _section(found, "branch", phase)
        recorded = _section(found, "plan_hash", phase)
        revisions = git(cwd, "rev-list", f"{base}..HEAD").split()
        tagged = [
            revision
            for revision in revisions
            if f"Plan-Hash: {recorded}" in git(cwd, "show", "-s", "--format=%B", revision)
        ]
        if branch in review_fail_branches(cwd):
            findings = [f"the review-fail marker names {branch}"]
            porcelain = REVIEW_FAIL_PORCELAIN
        else:
            findings = []
            porcelain = git(cwd, "status", "--porcelain").strip()
        return override(
            payload,
            findings=findings,
            unresolved_blockers=list(findings),
            fix_summary=SUMMARY,
            porcelain=porcelain,
            commit_count=len(revisions),
            tagged_count=len(tagged),
            plan_hash=recorded,
        )
    if phase == "resolve":
        mode = resolver_mode()
        tip = _section(found, "merge_tip", phase)
        files = conflict_files_of(found, phase)
        check_merge_head(cwd, tip)
        missing = [name for name in files if not (Path(cwd) / name).is_file()]
        if missing:
            raise FakeClaudeError(
                f"the brief's `## conflict_files` names paths that are not files "
                f"in {cwd}: {missing}"
            )
        if mode == RESOLVER_REFUSE:
            return override(payload, resolved=True, summary=REFUSE_SUMMARY)
        rewritten = {
            name: keep_both_sides((Path(cwd) / name).read_bytes().decode("utf-8"))
            for name in files
        }
        for name, resolved_text in rewritten.items():
            (Path(cwd) / name).write_bytes(resolved_text.encode("utf-8"))
            git(cwd, "add", "--", name)
        git(cwd, "commit", "--no-edit")
        return override(payload, resolved=True, summary=SUMMARY)
    raise FakeClaudeError(f"no behaviour for phase {phase!r}")


def main(argv):
    """Read the brief, write the result, log the cwd. Exit code 0 on success.

    A spent usage limit prints its line and exits 1 before anything else. An
    armed hold parks before any work. The pkill marker runs after the hold, so
    a held implement has signalled nothing yet, and before any work, so a
    refused marker writes nothing. Stdout is a log, never a channel: nothing
    reads it.
    """
    text = prompt_path_from_argv(argv).read_text(encoding="utf-8")
    phase = phase_of(text)
    result_path = result_path_of(text)
    limit = usage_limit_line(phase)
    if limit is not None:
        sys.stdout.write(f"{limit}\n")
        return 1
    hold(phase, result_path)
    cwd = Path(os.getcwd())
    pkills = None
    if phase == "implement":
        patterns = pkill_patterns(cwd)
        if patterns is not None:
            pkills = run_pkills(patterns)
    payload = build_result(phase, payload_from_schema(schema_of(text)), text, cwd)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    entry = {"phase": phase, "cwd": str(cwd), "result_path": str(result_path)}
    if pkills is not None:
        entry["pkill"] = pkills
    with log_path(result_path).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")
    sys.stdout.write(f"fake-claude ok phase={phase}\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except FakeClaudeError as error:
        sys.stderr.write(f"fake-claude: {error}\n")
        sys.exit(1)
