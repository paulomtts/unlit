"""The form a replayed scenario must take: its recording renamed for `unlit`, with each decided difference applied.

`expected_form` reads a recording and never writes it. Each `Expectation` names the section of
`docs/project/engine-deviations.md` that decides it; its rewrite returns a new value and leaves its input unchanged, and
a rewrite that matches nothing changes nothing.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from tests.scenario import recording
from tests.scenario.masking import as_unlit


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


def _iso_datetimes(value: object) -> object:
    if isinstance(value, list):
        return [_iso_datetimes(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    for key, item in value.items():
        found = SPACE_OFFSET.fullmatch(item) if key in TIMED_KEYS and isinstance(item, str) else None
        rebuilt[key] = f"<time:{found['rank']}:iso-offset>" if found is not None else _iso_datetimes(item)
    return rebuilt


def _repo_docs_root(text: str) -> str:
    return WORKTREE_DOCS_ROOT.sub(r"\g<root>", text)


def _result_schemas(text: str) -> str:
    for am_text, unlit_text in SCHEMA_DESCRIPTIONS:
        text = text.replace(am_text, unlit_text)
    return text


EXPECTATIONS: tuple[Expectation, ...] = (
    Expectation("run-tree", "the-run-tree-lies-in-unlits-data-folder", _in_strings(_run_tree)),
    Expectation("iso-datetime", "every-datetime-prints-as-iso-8601-with-a-t", _iso_datetimes),
    Expectation("repo-docs-root", "the-walk-seeds-repo_documents-through-the-reader", _in_strings(_repo_docs_root)),
    Expectation("result-schemas", "a-result-schemas-descriptions-state-the-contract", _in_strings(_result_schemas)),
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
