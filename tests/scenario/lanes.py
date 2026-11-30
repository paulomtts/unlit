"""The lane form of a recording whose lanes ran at once, and the orders `am` does fix, kept as named properties.

A lane is one story of a milestone run; the run's own events (`story` null: leases, `run_upsert`) form lane 0. Within
a lane `am` fixes the order; between lanes it does not. `lane_form` rewrites a whole format-2 body, before masking, so
it no longer depends on the order between lanes. `order_properties` names every order `am` does fix, computed from one
run's raw `am status` and `am events` data. Both are pure functions of their arguments.
"""

import copy
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from tests.scenario.masking import LANE_ORDER

LANE_PROPERTIES = ("events_strictly_increasing", "phases_in_order", "subtasks_in_order", "stories_after_blockers")
"""The order properties every lane-form run holds, each true in a passing recording."""


def _ranks(events: list[dict], story_order: Sequence[str]) -> dict:
    ranks: dict = {None: 0}
    for story in story_order:
        ranks.setdefault(story, len(ranks))
    for event in events:
        ranks.setdefault(event["story"], len(ranks))
    return ranks


def lane_events(events: list[dict], story_order: Sequence[str]) -> list[dict]:
    """`events` stably sorted by lane (lane 0, then `story_order`, then other stories in first-appearance order), each
    lane keeping its own order; `seq` renumbered 1..n and `gseq` the k-th smallest raw `gseq` for the k-th event."""
    ranks = _ranks(events, story_order)
    order = sorted(range(len(events)), key=lambda index: ranks[events[index]["story"]])
    gseqs = sorted(event["gseq"] for event in events)
    return [{**events[index], "seq": position + 1, "gseq": gseqs[position]} for position, index in enumerate(order)]


def graph_order(commits: list[dict], tip: str | None) -> list[dict]:
    """`commits` in pre-order depth first from `tip`, a commit's first parent before its second, each commit once; any
    commit the tip does not reach follows, in its given order."""
    by_sha = {commit["sha"]: commit for commit in commits}
    ordered: list[dict] = []
    seen: set[str] = set()
    stack = [] if tip is None else [tip]
    while stack:
        sha = stack.pop()
        if sha in seen or sha not in by_sha:
            continue
        seen.add(sha)
        ordered.append(by_sha[sha])
        stack.extend(reversed(by_sha[sha]["parents"]))
    return ordered + [commit for commit in commits if commit["sha"] not in seen]


def _form_git_state(state: dict) -> None:
    branches = state.get("branches") or {}
    state["log"] = {
        name: graph_order(commits, branches.get(name, commits[0]["sha"] if commits else None)) for name, commits in state["log"].items()
    }
    worktrees = state["worktrees"]
    state["worktrees"] = worktrees[:1] + sorted(worktrees[1:], key=lambda tree: (tree["branch"] or "", tree["path"] or ""))


def lane_form(body: dict, story_order: Sequence[str]) -> dict:
    """A copy of `body` that no longer depends on the order between lanes, marked `observed.order == LANE_ORDER`.

    Each run's `events` and its `am events` read (when it answered ok) are sorted by lane (`lane_events`); each git
    log is in graph order from its branch's tip; the linked worktrees follow the main one sorted by branch, then path.
    Nothing is dropped: every key keeps its values, only reordered or renumbered.
    """
    formed = copy.deepcopy(body)
    for run in formed.get("runs") or []:
        run["events"] = lane_events(run["events"], story_order)
        envelope = run["reads"]["events"]["envelope"]
        data = envelope.get("data") if isinstance(envelope, dict) and envelope.get("ok") is True else None
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            data["events"] = lane_events(data["events"], story_order)
    for side in ("before", "after"):
        state = (formed.get("git") or {}).get(side)
        if isinstance(state, dict):
            _form_git_state(state)
    formed.setdefault("observed", {})["order"] = LANE_ORDER
    return formed


def _instant(text: str | None) -> datetime | None:
    if not text:
        return None
    moment = datetime.fromisoformat(text)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _bounds(phases: list[dict]) -> tuple[datetime | None, datetime | None]:
    starts = [moment for moment in (_instant(phase.get("started_at")) for phase in phases) if moment is not None]
    ends = [moment for moment in (_instant(phase.get("ended_at")) for phase in phases) if moment is not None]
    return (min(starts) if starts else None, max(ends) if ends else None)


def _no_earlier(later: datetime | None, earlier: datetime | None) -> bool:
    return later is None or earlier is None or later >= earlier


def _increasing(values: list) -> bool:
    return all(later > earlier for earlier, later in zip(values, values[1:], strict=False))


def story_span(status_data: dict, story: str) -> tuple[datetime | None, datetime | None]:
    """The earliest phase start and the latest phase end across `story`'s subtasks in `am status`; None where none."""
    phases = [phase for node in next((s["subtasks"] for s in status_data.get("stories") or [] if s["card_id"] == story), [])
              for phase in node["phases"]]
    return _bounds(phases)


def phase_interval(status_data: dict, card: str, phase: str) -> tuple[datetime | None, datetime | None]:
    """The start and end of subtask `card`'s phase `phase` in `am status`; None where it has none."""
    for story in status_data.get("stories") or []:
        for node in story["subtasks"]:
            if node["card_id"] == card:
                for found in node["phases"]:
                    if found["name"] == phase:
                        return _instant(found.get("started_at")), _instant(found.get("ended_at"))
    return None, None


def _phases_in_order(stories: list[dict]) -> bool:
    for story in stories:
        for node in story["subtasks"]:
            ended = None
            for phase in node["phases"]:
                if not _no_earlier(_instant(phase.get("started_at")), ended):
                    return False
                ended = _instant(phase.get("ended_at")) or ended
    return True


def order_properties(status_data: dict, events_data: dict, blockers: Mapping[str, Sequence[str]]) -> dict[str, bool]:
    """`LANE_PROPERTIES` of one run, in that order, from its raw `am status` and `am events` data.

    `blockers` maps a story's card id to its blockers' card ids. A comparison with a missing side (a pending subtask, a
    story with no phases, a phase with no `started_at` or `ended_at`) is skipped, not false.
    """
    events = events_data.get("events") or []
    stories = status_data.get("stories") or []
    spans = {story["card_id"]: story_span(status_data, story["card_id"]) for story in stories}
    return {
        "events_strictly_increasing": _increasing([event["seq"] for event in events]) and _increasing([event["gseq"] for event in events]),
        "phases_in_order": _phases_in_order(stories),
        "subtasks_in_order": all(
            _no_earlier(_bounds(later["phases"])[0], _bounds(earlier["phases"])[1])
            for story in stories
            for earlier, later in zip(story["subtasks"], story["subtasks"][1:], strict=False)
        ),
        "stories_after_blockers": all(
            _no_earlier(spans[story][0], spans[blocker][1])
            for story, names in blockers.items()
            if story in spans
            for blocker in names
            if blocker in spans
        ),
    }
