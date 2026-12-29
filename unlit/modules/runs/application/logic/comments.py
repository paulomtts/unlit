from collections.abc import Mapping, Sequence
from typing import Any

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES
from unlit.modules.runs.application.logic.relaunch_command import with_run_flags
from unlit.modules.runs.domain.comment import Comment

CAP = 1500
"""No body a composer returns is longer than this many characters, unless its first and last lines alone are."""


ELLIPSIS = "…"
"""The one character that opens a truncation marker."""


_REASON_FIELDS = {
    "validate_spec": "reason",
    "validate_plan": "reason",
    "implement": "blocked_reason",
    "review": "unresolved_blockers",
}


def key(run_id: str, card_id: str, event: str) -> str:
    """The idempotency key `<run_id>/<card_id>/<event>`."""
    return f"{run_id}/{card_id}/{event}"


def _field(value: Any, name: str) -> Any:
    """`name` read by key off a mapping, else by attribute; `None` when absent. Never raises."""
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def agent_reason(results: Mapping[str, Any], failed_phase: str) -> str | None:
    """The agent's own explanation of `failed_phase`'s failure, or `None`.

    One field per phase: `reason` for `validate_spec` and `validate_plan`, `blocked_reason` for `implement`,
    `unresolved_blockers` for `review` (its non-empty items joined with `"; "`). Another phase, a missing entry, an
    unreadable value, or a blank string gives `None`; any other string is returned as it is.
    """
    name = _REASON_FIELDS.get(failed_phase)
    if name is None:
        return None
    value = _field(results.get(failed_phase), name)
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(item) for item in value if item)
    if not isinstance(value, str) or not value.strip():
        return None
    return value


def _unlink(text: str) -> str:
    """`text` with every `[[` broken to `[ [` until none is left."""
    while "[[" in text:
        text = text.replace("[[", "[ [")
    return text


def _cmd(command: str) -> str:
    """`command` in backticks."""
    return f"`{command}`"


def render(
    first: str,
    before: Sequence[str],
    last: str,
    *,
    see: str,
    quote: tuple[str, str] | None = None,
    after: Sequence[str] = (),
) -> str:
    """The lines `first`, `before`, the quoted line, `after`, `last`, cut to at most `CAP` characters.

    The quoted text (`quote` is `(label, text)`) is escaped, then cut first; when even an empty quote does not fit,
    the quoted line is dropped and the joined `before` lines are cut. A cut is followed by a marker naming `see`.
    `first`, `after` and `last` are never cut.
    """
    marker = f"{ELLIPSIS} (truncated; see {_cmd(see)})"
    if quote is not None:
        label, text = quote
        text = _unlink(text)
        body = "\n".join([first, *before, f'{label}: "{text}"', *after, last])
        if len(body) <= CAP:
            return body
        empty = "\n".join([first, *before, f'{label}: "" {marker}', *after, last])
        room = CAP - len(empty)
        if room > 0:
            cut = f'{label}: "{text[:room]}" {marker}'
            return "\n".join([first, *before, cut, *after, last])
    else:
        body = "\n".join([first, *before, *after, last])
        if len(body) <= CAP:
            return body
    kept = "\n".join([first, marker, *after, last])
    room = CAP - len(kept) - 1
    head = "\n".join(before)[: max(room, 0)]
    return "\n".join([first, head, marker, *after, last])


def compose_escalated(
    *,
    run_id: str,
    card_id: str,
    token: str,
    failed_phase: str,
    detail: str | None,
    reason: str | None,
    following: str | None = None,
) -> Comment:
    """A subtask's escalation: its phase, the escaped detail, the agent's quoted reason, and what to run next:
    `following`, else the resume of the run.

    The key is scoped to the lease `token`, so each lease of one run makes its own comment.
    """
    comment_key = key(run_id, card_id, f"escalated:{token}")
    logs = f"unlit logs {run_id} {card_id} --phase {failed_phase}"
    before = [f"phase: {failed_phase}"]
    if detail:
        before.append(f"detail: {_unlink(detail)}")
    body = render(
        f"unlit · escalated · run {run_id}",
        before,
        f"unlit-key: {comment_key}",
        see=logs,
        quote=("reason", reason) if reason else None,
        after=[f"next: {_cmd(following or f'unlit resume {run_id}')}", f"why: {_cmd(logs)}"],
    )
    return Comment(card_id=card_id, key=comment_key, body=body)


def _advice(results: Mapping[str, Any]) -> list[str]:
    """One `advice (<step>): <text>` line per entry of `results`, in its order, whose value is a mapping with exactly
    the keys `ok` and `feedback` and whose `feedback` is a string with a non-whitespace character.

    `<text>` is the feedback with every `[[` broken, each line break turned into one space, and its ends stripped.
    """
    lines: list[str] = []
    for step, value in results.items():
        if not isinstance(value, Mapping) or set(value) != {"ok", "feedback"}:
            continue
        feedback = value["feedback"]
        if not isinstance(feedback, str) or not feedback.strip():
            continue
        text = " ".join(_unlink(feedback).splitlines()).strip()
        lines.append(f"advice ({step}): {text}")
    return lines


def compose_done(
    *,
    run_id: str,
    card_id: str,
    results: Mapping[str, Any],
    branch: str,
    resumed_at: str | None,
) -> Comment:
    """A subtask's done comment, read from the walk's `results` by phase.

    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the note path (the `path` of `results["note"]`, when a non-empty string, with every `[[` broken), the Plan-Hash
    (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
    `plan_check`'s), the verify commands that passed, and the number of review findings fixed. When `results` has
    no `verify` entry, `verified: nothing (this flow has no verify step)` stands where the verify commands would.
    Then one `advice (<step>): <text>` line per own step that advised, in the order of `results`: an entry whose
    value is a mapping with exactly the keys `ok` and `feedback`, `feedback` a non-blank string, written on one
    line with every `[[` broken. The advice lines are the only agent text the comment holds.
    """
    review = results.get("review")
    lines: list[str] = []
    if resumed_at is not None:
        lines.append(f"(resumed at {resumed_at})")
    lines.append(f"branch: {branch}")
    commits = _field(review, "commit_count")
    if commits is not None:
        lines.append(f"commits: {commits}")
    note = _field(results.get("note"), "path")
    if isinstance(note, str) and note:
        lines.append(f"note: {_unlink(note)}")
    plan_hash = _field(results.get("implement"), "plan_hash") or _field(results.get("docs_commit"), "plan_hash")
    if plan_hash:
        lines.append(f"Plan-Hash: {plan_hash}")
    spec_path = _field(results.get("spec"), "path")
    if spec_path:
        lines.append(f"spec: {spec_path}")
    plan_path = _field(results.get("plan"), "path") or _field(results.get("plan_check"), "path")
    if plan_path:
        lines.append(f"plan: {plan_path}")
    if "verify" in results:
        rows = _field(results["verify"], "verified") or []
        verified = [str(_field(row, "command")) for row in rows if _field(row, "ok")]
        if verified:
            lines.append("verified: " + ", ".join(_cmd(command) for command in verified))
    else:
        lines.append("verified: nothing (this flow has no verify step)")
    findings = _field(review, "findings")
    if findings is not None:
        lines.append(f"review findings fixed: {len(findings)}")
    lines.extend(_advice(results))
    comment_key = key(run_id, card_id, "done")
    body = render(f"unlit · done · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}")
    return Comment(card_id=card_id, key=comment_key, body=body)


def compose_canceled(
    *,
    run_id: str,
    card_id: str,
    before_phase: str | None,
    branch: str,
    relaunch: str,
) -> Comment:
    """A subtask a cancel left in progress: the phase it stopped before, its branch, and the `relaunch` command.

    The key's event is spelled `cancelled`, so a cancel comment already queued or posted under it is this comment.
    """
    lines: list[str] = []
    if before_phase is not None:
        lines.append(f"stopped before: {before_phase}")
    lines.append(f"branch: {branch}")
    lines.append(f"relaunch: {_cmd(relaunch)}")
    comment_key = key(run_id, card_id, "cancelled")
    body = render(
        f"unlit · {CANCELED} · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=card_id, key=comment_key, body=body)


def compose_base_failed(
    *,
    run_id: str,
    story_id: str,
    base_branch: str,
    detail: str | None,
) -> Comment:
    """A merged base that failed, on the story it roots: the base branch and the escaped detail."""
    lines = [f"base branch: {base_branch}"]
    if detail:
        lines.append(f"detail: {_unlink(detail)}")
    comment_key = key(run_id, story_id, "base-failed")
    body = render(
        f"unlit · base failed · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=story_id, key=comment_key, body=body)


_RUN_OUTCOMES = ("escalated", "paused", "done")


def _ref(card_id: str) -> str:
    """`card_id` as a board link."""
    return f"[[{card_id}]]"


def _escalation(payload: Mapping[str, Any]) -> tuple[Any, Any] | None:
    """The escalated subtask and its phase: the top level's, else the first `escalations` row with a subtask."""
    subtask = payload.get("subtask")
    if subtask and payload.get("failed_phase"):
        return subtask, payload["failed_phase"]
    for row in payload.get("escalations") or []:
        if _field(row, "subtask"):
            return _field(row, "subtask"), _field(row, "failed_phase")
    return None


def _next_command(outcome: str, *, integrate_failed: bool, run_id: str, relaunch: str, integrated: Any) -> str | None:
    """What a person runs next: `relaunch`, resume the run, merge the integrated branch, or nothing."""
    if outcome == CANCELED or integrate_failed:
        return relaunch
    if outcome in ("escalated", "paused"):
        return f"unlit resume {run_id}"
    if outcome == "done" and integrated:
        return f"git merge {integrated}"
    return None


def compose_run_end(
    *,
    run_id: str,
    milestone_id: str,
    token: str,
    payload: Mapping[str, Any],
    story_id: str | None = None,
    branch_prefix: str | None = None,
    base_branch: str | None = None,
    workflow: str | None = None,
) -> Comment:
    """The milestone card's run-end comment, read from the milestone run's outcome `payload`. `story_id` is the story
    of a story run: its relaunch is `unlit run --story`, any other run's `unlit run --milestone`, each followed by
    `--branch-prefix`, `--base-branch` and `--workflow` as given (`with_run_flags`).

    The outcome is `canceled` when `canceled` or `cancelled` holds a truthy value, else the first truthy of
    `escalated`, `paused`, `done`, else `ended`. An `escalated` payload with a `phase` key equal to `"replan"` and no
    `failed_phase` key is a refused board: its line is `the board could not be planned`, followed by `: <detail>`
    when `detail` is truthy, and its next command is `unlit resume <run_id>`. An `escalated` payload with any other
    `phase` key and no `failed_phase` key is an integrate failure, whose next command is the relaunch. Lines: the done
    count (`of <total>` when `total` is an `int`), the escalated card, the parked cards, the integrated branch, the
    refused board or the integrate failure, and the next command. Every `[[` of a detail is broken. A payload of any
    shape composes; an unreadable value reads as absent. The key is scoped to the lease `token`.
    """
    if any(payload.get(name) for name in CANCELED_STATUSES):
        outcome = CANCELED
    else:
        outcome = next((name for name in _RUN_OUTCOMES if payload.get(name)), "ended")
    stopped = outcome == "escalated" and "phase" in payload and "failed_phase" not in payload
    refused = stopped and payload["phase"] == "replan"
    integrate_failed = stopped and not refused
    completed = payload.get("completed") or []
    total = payload.get("total")
    lines = [f"done: {len(completed)} of {total}" if isinstance(total, int) else f"done: {len(completed)}"]
    escalation = _escalation(payload)
    if escalation is not None:
        card, phase = escalation
        lines.append(f"escalated: {_ref(card)} at {phase}")
    parked = [_field(row, "subtask") or _field(row, "story") for row in payload.get("stopped") or []]
    parked = [card for card in parked if card]
    if parked:
        lines.append("parked: " + ", ".join(_ref(card) for card in parked))
    integrated = _field(payload.get("integrated"), "branch")
    if integrated:
        lines.append(f"integrated: {integrated}")
    detail = payload.get("detail")
    if refused:
        line = "the board could not be planned"
        lines.append(f"{line}: {_unlink(str(detail))}" if detail else line)
    if integrate_failed:
        story = payload.get("story")
        where = f"{payload['phase']} on {_ref(story)}" if story else str(payload["phase"])
        line = f"integrate failed at {where}"
        lines.append(f"{line}: {_unlink(str(detail))}" if detail else line)
    following = _next_command(
        outcome, integrate_failed=integrate_failed, run_id=run_id, integrated=integrated,
        relaunch=with_run_flags(
            f"unlit run --milestone {milestone_id}" if story_id is None else f"unlit run --story {story_id}",
            branch_prefix, base_branch, workflow,
        ),
    )
    if following:
        lines.append(f"next: {_cmd(following)}")
    comment_key = key(run_id, milestone_id, f"run-end:{token}")
    body = render(
        f"unlit · {outcome} · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=milestone_id, key=comment_key, body=body)
