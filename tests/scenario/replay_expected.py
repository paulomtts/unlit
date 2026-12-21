"""The form a replayed scenario must take: its recording renamed for `unlit`, with each decided difference applied.

`expected_form` reads a recording and never writes it. Each `Expectation` names the section of
`docs/project/engine-deviations.md` that decides it; its rewrite returns a new value and leaves its input unchanged, and
a rewrite that matches nothing changes nothing. `card-shape-refusal` reads only a top-level body of `contract_run` and
changes only the `envelope` and `exit_code` of its command labelled `dry-run-creates-nothing`.
"""

import importlib.metadata
import re
from collections.abc import Callable
from dataclasses import dataclass

from tests.scenario import recording
from tests.scenario.drive import TERMINAL_PINS
from tests.scenario.masking import as_unlit
from tests.scenario.replay_help import HELP_TEXTS


@dataclass(frozen=True)
class Expectation:
    """One decided difference: its name, the heading anchor of the deviation that decides it, and its rewrite."""

    name: str
    deviation: str
    rewrite: Callable[[object], object]


AM_RUN_TREE = "<tmp>/sandbox/data/agent-manager/"
"""Where a recording names `am`'s run tree."""

UNLIT_RUN_TREE = "<tmp>/sandbox/data/unlit/"
"""Where `unlit` keeps the run tree, as the replay masks it."""

TIMED_KEYS = frozenset({"started_at", "ended_at"})
"""The keys whose time a recording holds in the space form and `unlit` prints in the `T` form."""

SPACE_OFFSET = re.compile(r"<time:(?P<rank>\d+):space-offset>")
"""A masked time in the space form with an offset, as a whole string."""

LANE_SPACE_OFFSET = "<lane-time:space-offset>"
"""A time the mask writes unranked in a lane-form body, in the space form with an offset, as a whole string."""

LANE_ISO_OFFSET = "<lane-time:iso-offset>"
"""What `iso-datetime` turns `LANE_SPACE_OFFSET` into under a key of `TIMED_KEYS`."""

WORKTREE_DOCS_ROOT = re.compile(r"(?P<root>no CLAUDE\.md or AGENTS\.md at <tmp>/sandbox/project)/\.claude/worktrees/[^\n]*")
"""The `repo_docs` line of a brief that names the worktree, up to the end of its line."""

SCHEMA_DESCRIPTIONS: tuple[tuple[str, str], ...] = (
    (
        "What Explore reports about how this repo is verified (addendum R1).",
        "What the explore phase reports about how the repository is verified.",
    ),
    ("The `explore` phase's result file.", "The explore phase's result file."),
    (
        "The `spec` phase's result file.\\n\\n`PlanResult`'s shape minus `self_reviewed`: nothing asks the spec author to"
        "\\nself-review, so a result claiming it is an unknown key. `path` is what the\\nagent says it wrote; "
        "`walk._document_paths` still derives `spec_path` from\\nthe phase's `writes:` template, so this field is the "
        "agent's claim on record\\nrather than the engine's input. No `serialization_alias` on either field: no\\nreducer "
        "in `steps/reducers.py` reads a spec result, so there is no camelCase\\nport to honour.",
        "The spec phase's result file: the path the agent says it wrote, and an optional note.",
    ),
    (
        "The `validate_spec` and `validate_plan` phases' result file.",
        "The validate_spec and validate_plan phases' result file.",
    ),
    (
        "The `plan` phase's result file.\\n\\nNo `skill_invoked`: D6 inlines the planning methodology into the prompt, so"
        "\\nthere is no skill invocation left to report.",
        "The plan phase's result file.",
    ),
    (
        "The `implement` phase's result file.\\n\\n`plan_hash` carries no format constraint: `reducers.is_plan_hash` owns "
        "the\\n\\\"8 lowercase hex characters\\\" judgement, and a malformed hash has to reach\\nthat gate as data rather than "
        "dying here.",
        "The implement phase's result file.\\n\\nplan_hash is any string; whether it is a well-formed plan hash is a gate's "
        "judgement, not this model's.",
    ),
    (
        "The `review` phase's result file.\\n\\n`commit_count` and `tagged_count` carry camelCase serialisation aliases"
        "\\nbecause `reducers.review_gate` reads `commitCount`/`taggedCount` off the\\ndumped mapping (lines 187-188) -- "
        "that port is a behavioural specification\\nand does not move. Serialisation only: validation stays snake_case, "
        "so the\\nJSON Schema embedded in the agent's prompt names exactly one spelling.",
        "The review phase's result file.\\n\\nValidation reads snake_case only; a dump with by_alias=True writes "
        "commit_count and tagged_count as commitCount and\\ntaggedCount.",
    ),
)
"""Each `(am text, unlit text)` of a result model's description as it stands inside a brief's embedded JSON schema."""

AM_REFUSAL_NAME = "`agent-manager "
"""How `am`'s read and control refusals name the program: a backtick, the distribution's name, a space."""

UNLIT_REFUSAL_NAME = "`unlit "
"""How `unlit`'s refusals name it."""

BOARD_ERROR_ARGV = re.compile(r" \(argv=\[[^\]]*\], exit_code=[^)]*\)")
"""The ` (argv=[...], exit_code=N)` that ends `am`'s `BoardError` message."""

AM_BOARD_INIT = "run `brd init` there"
"""The end of `brd`'s refusal outside a registered project."""

UNLIT_BOARD_INIT = "run `unlit init` there"
"""The end of `unlit`'s."""

AM_STORE = "<tmp>/sandbox/data/unlit/unlit.db"
"""`am`'s store as a recording names it after `as_unlit` (which renames `am.db`) and `run-tree`."""

UNLIT_STORE = "<tmp>/sandbox/data/unlit/runs.db"
"""`unlit`'s run store, as the replay masks it."""

AM_DEFAULT_BACKUP = "<tmp>/sandbox/data/unlit/backups/am-<stamp>.db"
"""`am backup`'s default target after `run-tree`."""

UNLIT_DEFAULT_BACKUP = "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db"
"""`unlit backup`'s default target, as the replay masks it."""

HELLO_EVENT = "watch"
"""The `event` of a follower's hello."""

HELLO_KEY = "am"
"""The hello's version key, part of the frozen stream shape (`feed_contract.HELLO_KEYS`)."""

HELLO_RENAMED_KEY = "unlit"
"""The hello's version key after `as_unlit`, which renames every key."""

UNLIT_VERSION = importlib.metadata.version("unlit")
"""The version of the `unlit` the replay runs: this interpreter's."""

TERMINAL_WIDTH = int(dict(TERMINAL_PINS)["COLUMNS"])
"""The width the drive renders help and usage text to."""

BOX_EDGE = "│"
"""The right edge of a Rich box line."""

USAGE_EXIT = 2
"""The exit code of a usage error."""

CARD_SHAPE_SCENARIO = "contract_run"
"""The scenario whose milestone dry run previews a misshapen milestone."""

CARD_SHAPE_LABEL = "dry-run-creates-nothing"
"""The label of that dry run: the contract board's story holds four subtasks with no edge between them."""

CARD_SHAPE_MESSAGE = (
    'card shape: milestone "Contract milestone" (<uuid:1>) has 3 problem(s) — '
    'subtask "Second subtask" (<uuid:4>) of story "Contract story" (<uuid:2>) is not blocked by "First subtask" (<uuid:3>), '
    "the subtask before it; "
    'subtask "Third subtask" (<uuid:5>) of story "Contract story" (<uuid:2>) is not blocked by "Second subtask" (<uuid:4>), '
    "the subtask before it; "
    'subtask "Fourth subtask" (<uuid:6>) of story "Contract story" (<uuid:2>) is not blocked by "Third subtask" (<uuid:5>), '
    "the subtask before it — "
    "a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
)
"""The masked refusal `unlit` prints for that dry run."""

CARD_SHAPE_EXIT = 3
"""The exit code of that refusal."""


def _in_strings(change: Callable[[str], str]) -> Callable[[object], object]:
    def rewrite(value: object) -> object:
        if isinstance(value, str):
            return change(value)
        if isinstance(value, list):
            return [rewrite(item) for item in value]
        if isinstance(value, dict):
            return {change(key): rewrite(item) for key, item in value.items()}
        return value

    return rewrite


def _run_tree(text: str) -> str:
    return text.replace(AM_RUN_TREE, UNLIT_RUN_TREE)


def _iso_time(text: str) -> str | None:
    if text == LANE_SPACE_OFFSET:
        return LANE_ISO_OFFSET
    found = SPACE_OFFSET.fullmatch(text)
    return None if found is None else f"<time:{found['rank']}:iso-offset>"


def _iso_datetimes(value: object) -> object:
    if isinstance(value, list):
        return [_iso_datetimes(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    for key, item in value.items():
        changed = _iso_time(item) if key in TIMED_KEYS and isinstance(item, str) else None
        rebuilt[key] = changed if changed is not None else _iso_datetimes(item)
    return rebuilt


def _repo_docs_root(text: str) -> str:
    return WORKTREE_DOCS_ROOT.sub(r"\g<root>", text)


def _result_schemas(text: str) -> str:
    for am_text, unlit_text in SCHEMA_DESCRIPTIONS:
        text = text.replace(am_text, unlit_text)
    return text


def _refusal_name(text: str) -> str:
    return text.replace(AM_REFUSAL_NAME, UNLIT_REFUSAL_NAME)


def _board_error_argv(text: str) -> str:
    return BOARD_ERROR_ARGV.sub("", text)


def _board_init(text: str) -> str:
    return text.replace(AM_BOARD_INIT, UNLIT_BOARD_INIT)


def _store_file(text: str) -> str:
    return text.replace(AM_STORE, UNLIT_STORE)


def _backup_name(text: str) -> str:
    return text.replace(AM_DEFAULT_BACKUP, UNLIT_DEFAULT_BACKUP)


def _hello_version(value: object) -> object:
    if isinstance(value, list):
        return [_hello_version(item) for item in value]
    if not isinstance(value, dict):
        return value
    if value.get("event") != HELLO_EVENT or HELLO_RENAMED_KEY not in value:
        return {key: _hello_version(item) for key, item in value.items()}
    return {
        (HELLO_KEY if key == HELLO_RENAMED_KEY else key): (UNLIT_VERSION if key == HELLO_RENAMED_KEY else item)
        for key, item in value.items()
    }


def _help_text(value: object) -> object:
    if isinstance(value, list):
        return [_help_text(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt = {key: _help_text(item) for key, item in value.items()}
    argv = value.get("argv")
    if isinstance(argv, list) and "stdout" in value and tuple(argv) in HELP_TEXTS:
        rebuilt["stdout"] = HELP_TEXTS[tuple(argv)]
    return rebuilt


def _narrowed(line: str) -> str:
    excess = len(line) - TERMINAL_WIDTH
    if excess <= 0 or not line.endswith(BOX_EDGE) or line[-1 - excess:-1] != " " * excess:
        return line
    return line[:-1 - excess] + BOX_EDGE


def _usage_width(value: object) -> object:
    if isinstance(value, list):
        return [_usage_width(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt = {key: _usage_width(item) for key, item in value.items()}
    if "argv" in value and value.get("exit_code") == USAGE_EXIT and isinstance(value.get("stderr"), str):
        rebuilt["stderr"] = "\n".join(_narrowed(line) for line in value["stderr"].split("\n"))
    return rebuilt


def _card_shape_refusal(value: object) -> object:
    if not isinstance(value, dict) or value.get("scenario") != CARD_SHAPE_SCENARIO:
        return value
    observed, commands = value.get("observed"), value.get("commands")
    labels = observed.get("labels") if isinstance(observed, dict) else None
    if not isinstance(labels, list) or not isinstance(commands, list) or CARD_SHAPE_LABEL not in labels:
        return value
    index = labels.index(CARD_SHAPE_LABEL)
    if index >= len(commands) or not isinstance(commands[index], dict):
        return value
    refused = {
        **commands[index],
        "envelope": {"error": {"message": CARD_SHAPE_MESSAGE, "type": "CardShapeError"}, "ok": False},
        "exit_code": CARD_SHAPE_EXIT,
    }
    return {**value, "commands": [*commands[:index], refused, *commands[index + 1:]]}


RESUMED_CARD_COMMENTS: dict[str, tuple[str, str]] = {
    "contract_cancel": (
        "<uuid:6>",
        "unlit · canceled · run <run:4>\nstopped before: review\nbranch: c1/task-fourth-subtask-<uuid8:6>\n"
        "relaunch: `unlit run --card <uuid:6>`\nunlit-key: <run:4>/<uuid:6>/cancelled",
    ),
    "milestone_card_killed_in_plan": (
        "<uuid:5>",
        "unlit · done · run <run:1>\n(resumed at plan)\nbranch: m3/task-a1-first-subtask-of-<uuid8:5>\ncommits: 2\n"
        "Plan-Hash: 8dd3cfd8\nspec: docs/superpowers/specs/a1-first-subtask-of-<uuid8:5>.md\n"
        "plan: docs/superpowers/plans/a1-first-subtask-of-<uuid8:5>.md\nverified: `git rev-parse --verify HEAD`\n"
        "review findings fixed: 0\nunlit-key: <run:1>/<uuid:5>/done",
    ),
}
"""Per scenario that resumes a `task` run to an outcome, the card and the body of the comment `unlit` leaves on it."""


def _resumed_card_comment(value: object) -> object:
    if not isinstance(value, dict) or value.get("scenario") not in RESUMED_CARD_COMMENTS:
        return value
    card, body = RESUMED_CARD_COMMENTS[value["scenario"]]

    def added(rows: list[dict], key: str) -> list[dict]:
        comment = {"author": "unlit", "body": body}
        return [{**row, key: [*row[key], comment]} if row["id"] == card else row for row in rows]

    board = value["board"]
    return {**value, "board": {
        **board, "after": added(board["after"], "comments"), "changes": added(board["changes"], "comments_added"),
    }}


def _task_run_ids(value: object) -> set[str]:
    if isinstance(value, list):
        return set().union(*(_task_run_ids(item) for item in value))
    if not isinstance(value, dict):
        return set()
    own = {value["id"]} if value.get("workflow") == "task" and isinstance(value.get("id"), str) else set()
    return own.union(*(_task_run_ids(item) for item in value.values()))


def _task_relaunch(value: object) -> object:
    refusals = {
        f"run {run} was canceled; start new work with `unlit run --milestone`":
            f"run {run} was canceled; start new work with `unlit run --card`"
        for run in _task_run_ids(value)
    }
    return _in_strings(lambda text: refusals.get(text, text))(value)


PARKED_RELAUNCH = re.compile(
    r"(?P<line>branch: (?P<prefix>[^/\n]+)/task-[^\n]*\nrelaunch: `unlit run --(?:card|milestone|story) <uuid:\d+>)`"
)
"""A cancel comment's relaunch line, with the branch line before it that gives the run's branch prefix."""

RUN_END_RELAUNCH = re.compile(r"(?P<line>next: `unlit run --(?:milestone|story) <uuid:\d+>)`")
"""A run-end comment's relaunch line."""

RUN_END_PREFIXES = {"integrate_red_suite": "m3", "live_cancel_relaunch": "m3"}
"""Per scenario whose run-end comment names a relaunch, the run's branch prefix."""


def _relaunch_flags(value: object) -> object:
    def parked(text: str) -> str:
        return PARKED_RELAUNCH.sub(r"\g<line> --branch-prefix \g<prefix> --base-branch main`", text)

    rewritten = _in_strings(parked)(value)
    if not isinstance(value, dict) or value.get("scenario") not in RUN_END_PREFIXES:
        return rewritten
    flags = rf"\g<line> --branch-prefix {RUN_END_PREFIXES[value['scenario']]} --base-branch main`"
    return _in_strings(lambda text: RUN_END_RELAUNCH.sub(flags, text))(rewritten)


ESCALATED_REFUSAL = re.compile(
    r"\(found: (?P<card><uuid:\d+>)=escalated\); `unlit status <run:\d+>` shows the run as it stands$"
)
"""The end of the refusal to resume a run whose card escalated."""

ESCALATED_NEXT = re.compile(
    r"next: `unlit resume <run:\d+>`(?P<why>\nwhy: `unlit logs <run:\d+> (?P<card><uuid:\d+>) --phase explore`)"
)
"""The next command of an escalation comment of a card that stopped at `explore`."""


def _with_a_suite(card: str) -> str:
    return f"`unlit run --card {card} --branch-prefix c1 --base-branch main --verify <command>`"


def _escalated_resume(value: object) -> object:
    def refusal(text: str) -> str:
        return ESCALATED_REFUSAL.sub(
            lambda found: f"{found[0]}; it has no verification suite, and a resume cannot add one to the walk it"
            f" continues: start it again with {_with_a_suite(found['card'])}",
            text,
        )

    rewritten = _in_strings(refusal)(value)
    if not isinstance(value, dict) or value.get("scenario") != "contract_run":
        return rewritten
    comment = _in_strings(lambda text: ESCALATED_NEXT.sub(
        lambda found: f"next: {_with_a_suite(found['card'])}{found['why']}", text,
    ))
    return comment(rewritten)


OUT_OF_PLAY = frozenset({"canceled", "archived"})
"""The statuses, in any case, that keep a card out of a run's plan."""


def _live_stories(board: list[dict], milestone: str) -> list[str]:
    stories = [card for card in board if card.get("parent_id") == milestone and card["status"].lower() not in OUT_OF_PLAY]
    ids = [card["id"] for card in stories]
    waiting = {card["id"]: {blocker for blocker in card.get("blocked_by") or [] if blocker in ids} for card in stories}
    ordered: list[str] = []
    while waiting:
        ready = next(card for card in ids if card in waiting and not waiting[card] - set(ordered))
        ordered.append(ready)
        del waiting[ready]
    return ordered


def _story_cards_claimed(value: object) -> object:
    if not isinstance(value, dict) or not isinstance(value.get("board"), dict):
        return value
    before = value["board"].get("before") or []
    seen = {card["id"] for card in before}
    board = [*before, *(card for card in value["board"].get("after") or [] if card["id"] not in seen)]
    milestones = {card["id"] for card in board if card.get("parent_id") is None}

    def milestone_of(key: str) -> str | None:
        card = key.removeprefix("card:")
        return card if key.startswith("card:") and card in milestones else None

    def with_stories(key: str) -> list[str]:
        milestone = milestone_of(key)
        return [key] if milestone is None else [key, *(f"card:{story}" for story in _live_stories(board, milestone))]

    def claims(keys: list[str], sort: bool) -> list[str]:
        if any(key.startswith("branch:") and key.endswith("-integrate") for key in keys):
            grown = [each for key in keys for each in with_stories(key)]
        else:
            grown = [key for key in keys if milestone_of(key) is None]
        unique = list(dict.fromkeys(grown))
        return sorted(unique) if sort else unique

    def walk(item: object) -> object:
        if isinstance(item, list):
            return [walk(each) for each in item]
        if not isinstance(item, dict):
            return item
        rebuilt = {key: walk(each) for key, each in item.items()}
        found = rebuilt.get("claims")
        if isinstance(found, list) and found and all(isinstance(key, str) for key in found):
            rebuilt["claims"] = claims(found, set(rebuilt) == {"lease", "requests", "claims"})
        return rebuilt

    return {key: item if key == "board" else walk(item) for key, item in value.items()}


EXPECTATIONS: tuple[Expectation, ...] = (
    Expectation("run-tree", "the-run-tree-lies-in-unlits-data-folder", _in_strings(_run_tree)),
    Expectation("iso-datetime", "every-datetime-prints-as-iso-8601-with-a-t", _iso_datetimes),
    Expectation("repo-docs-root", "the-walk-seeds-repo_documents-through-the-reader", _in_strings(_repo_docs_root)),
    Expectation("result-schemas", "a-result-schemas-descriptions-state-the-contract", _in_strings(_result_schemas)),
    Expectation("refusals-name-unlit", "every-refusal-names-the-unlit-command", _in_strings(_refusal_name)),
    Expectation("board-error-argv", "boarderror-carries-no-argv-and-no-exit_code", _in_strings(_board_error_argv)),
    Expectation("board-init-names-unlit", "the-boards-no-project-refusal-names-unlit-init", _in_strings(_board_init)),
    Expectation("store-file", "the-run-database-is-runsdb", _in_strings(_store_file)),
    Expectation("backup-name", "the-default-backup-is-named-for-unlit", _in_strings(_backup_name)),
    Expectation("hello-version", "the-followers-hello-carries-unlits-version-under-the-key-am", _hello_version),
    Expectation("help-text", "help-and-usage-text-is-unlits-own", _help_text),
    Expectation("usage-width", "help-and-usage-text-is-unlits-own", _usage_width),
    Expectation(
        "card-shape-refusal", "a-misshapen-milestone-is-refused-before-anything-starts", _card_shape_refusal,
    ),
    Expectation("task-relaunch", "a-run-that-cannot-be-resumed-is-told-its-own-relaunch", _task_relaunch),
    Expectation("resumed-card-comment", "a-resumed-card-run-leaves-its-outcome-comment", _resumed_card_comment),
    Expectation("relaunch-flags", "a-relaunch-comment-carries-the-branch-prefix-and-the-base", _relaunch_flags),
    Expectation("escalated-resume", "an-escalated-card-run-is-resumed", _escalated_resume),
    Expectation(
        "story-cards-claimed", "a-story-run-claims-its-story-and-a-milestone-run-claims-every-story", _story_cards_claimed,
    ),
)
"""Every decided difference between a recording and its replay, in the order `expected_form` applies them."""


def expected_form(name: str) -> dict:
    """The recording of the scenario `name`, renamed with `as_unlit`, without its `am` key, with each of `EXPECTATIONS`
    applied in order."""
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    value: object = {key: item for key, item in renamed.items() if key != "am"}
    for expectation in EXPECTATIONS:
        value = expectation.rewrite(value)
    return value
