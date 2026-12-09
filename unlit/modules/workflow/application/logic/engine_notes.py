"""The engine notes: the fixed paragraphs, by name, that a brief's `## Engine notes` section is made of."""

from collections.abc import Mapping, Sequence

from unlit.modules.workflow.domain.errors import EngineError

NOTES_HEADING = "## Engine notes"
"""Heading of the section that carries the engine notes."""

NOTES_LEAD = "The engine that runs you adds these. Where they differ from the instructions above, these win."
"""The sentence the section opens with."""

NOTES: Mapping[str, str] = {
    "one_shot": (
        "You run headless and one-shot: the process exits the moment your turn ends. Run every command to completion in "
        "the foreground, however long it takes; if a command outlasts your shell tool's default timeout, raise the "
        "timeout rather than backgrounding it. Never background a command and end your turn to wait for a notification: "
        "none ever comes, the process dies without writing the result file, and the step is lost."
    ),
    "no_commit": "Never run `git commit`. A later step of this flow commits the documents.",
    "writes_spec": "Write the spec to exactly the path in this brief's `## spec_path` section.",
    "writes_plan": "Write the plan to exactly the path in this brief's `## plan_path` section.",
    "trailer": (
        "End every commit message you write with the trailer `Plan-Hash: <hash>` on its own last line, where `<hash>` is "
        "the value of this brief's `## plan_hash` section, exactly as written there. Never compute the hash yourself, "
        "and never leave a commit without the trailer."
    ),
    "answer_explore": (
        "Your answer: `refused` and `reason` say whether you declined the card and why, and no gate reads them; "
        "`summary` is your findings, and the gate stops the step when it is shorter than 60 characters or a "
        "placeholder; `verification.full_suite` is the list of commands that make up this repository's suite: the gate "
        "stops the step when it is not a list or a command in it is shorter than 3 characters; "
        "`verification.typecheck` is the type-check command (\"\" with none) and `verification.lint` the list of lint "
        "commands (empty with none): no gate reads them, and a flow that verifies runs them after its suite, so give "
        "only commands exactly as you would type them."
    ),
    "answer_spec": (
        "Your answer: `path` is the path you wrote the spec to and `note` a remark or null; no gate reads either."
    ),
    "answer_plan": (
        "Your answer: `path` is the path you wrote the plan to, `self_reviewed` whether you checked the plan against the "
        "spec, and `note` a remark or null; no gate reads any of them."
    ),
    "answer_critic": (
        "Your answer: `blockers` is true when the document has a problem that must be fixed before the work goes on, "
        "and the gate then stops the step with `reason` as what must change (with no `reason`, \"spec has "
        "unresolvable blockers\"); `summary` is your review, and no gate reads it."
    ),
    "answer_implement": (
        "Your answer: `blocked` is true only when you could not finish the work, and the gate then stops the card with "
        "`blocked_reason` as the reason; `resumed` says whether you continued an earlier attempt's commits, "
        "`plan_hash` is the hash your commit trailers carry (\"\" with none) and `report` what you did, and no gate "
        "reads these three."
    ),
    "review_facts_tagged": (
        "Commit every change you make. Then, once you have finished committing, run exactly these three commands and "
        "report their output verbatim: `git status --porcelain`, `git rev-list --count <base>..HEAD` and "
        "`PLAN_HASH=<hash>; git log <base>..HEAD --format=%B | grep -c \"^Plan-Hash: $PLAN_HASH\"`, where `<base>` is "
        "the value of this brief's `## base_branch` section and `<hash>` the value of its `## plan_hash` section. "
        "Report the first as `porcelain`, the second as `commit_count`, the third as `tagged_count`, and the value of "
        "`## plan_hash` as `plan_hash`. The engine stops the card on a tree that is not clean, on no commits, on fewer "
        "tagged commits than commits, and warns on a `plan_hash` that is not the one it recorded."
    ),
    "review_facts": (
        "Commit every change you make. Then, once you have finished committing, run exactly these two commands and "
        "report their output verbatim: `git status --porcelain` and `git rev-list --count <base>..HEAD`, where "
        "`<base>` is the value of this brief's `## base_branch` section. Report the first as `porcelain` and the second "
        "as `commit_count`; give `tagged_count` 0 and `plan_hash` \"\": this flow commits no documents, so there is no "
        "trailer to count. The engine stops the card on a tree that is not clean and on no commits."
    ),
    "fix_rules": (
        "Change no path that this brief's `## protected` section lists. Commit your work, and leave the worktree clean: "
        "nothing uncommitted and nothing untracked."
    ),
    "no_explore": (
        "This flow has no explore step, so this brief has no `## explore` section: work from the sections it has."
    ),
    "no_spec": (
        "This flow has no spec, so this brief has no `## spec_path` section: work from the card and the sections this "
        "brief has."
    ),
    "no_plan": (
        "This flow has no plan, so this brief has no `## plan_path` section: work from the sections it has. A "
        "`## plan_hash` section this brief has is the hash of the spec; use it as you would a plan's."
    ),
    "no_plan_hash": (
        "This flow commits no documents, so this brief has no `## plan_hash` section: add no `Plan-Hash` trailer, and "
        "give \"\" and 0 wherever an answer asks for a plan hash or a count of tagged commits."
    ),
}
"""Each engine note's name and its paragraph, one line with no newline."""


def engine_notes(notes: Sequence[str]) -> str | None:
    """The `## Engine notes` section of the notes named `notes`, in the order given; `None` when `notes` is empty.

    The section is `NOTES_HEADING`, a blank line, `NOTES_LEAD`, a blank line, then one `- ` bullet per name holding its
    `NOTES` paragraph, one per line, with no trailing newline. The first name, in the given order, that is not a key of
    `NOTES` raises `EngineError` naming it and every note there is, its `phase` `None`. Reads no file, clock or
    environment.
    """
    if not notes:
        return None
    for name in notes:
        if name not in NOTES:
            raise EngineError(f"names no engine note: {name!r}; the notes are: {', '.join(NOTES)}")
    return NOTES_HEADING + "\n\n" + NOTES_LEAD + "\n\n" + "\n".join("- " + NOTES[name] for name in notes)
