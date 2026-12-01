"""The lane form of a recording whose lanes ran at once, the board form of one whose runs ran at once, the watch form of
an `am watch --all` read of such runs, and the orders `am` does fix, kept as named properties.

A lane is one story of a milestone run; the run's own events (`story` null: leases, `run_upsert`) form lane 0. Within
a lane `am` fixes the order; between lanes it does not. `lane_form` rewrites a whole format-2 body, before masking, so
it no longer depends on the order between lanes. `board_form` does the same for the runs of `am run --board`, one per
milestone, that share one store. `order_properties` names every order `am` does fix within one run; `story_before`,
`spans_disjoint` and `phases_meet` name the orders between two runs. All are pure functions of their arguments.
"""

import copy
from collections.abc import Callable, Mapping, Sequence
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


def _rank(order: Sequence[str]) -> Callable[[object], int]:
    positions = {item: index for index, item in enumerate(order)}
    return lambda item: positions.get(item, len(positions))


def _renumbered(events: list[dict], offset: int) -> list[dict]:
    return [{**event, "gseq": offset + index} for index, event in enumerate(events, start=1)]


def _ok_data(entry: object) -> object:
    envelope = entry.get("envelope") if isinstance(entry, dict) else None
    return envelope.get("data") if isinstance(envelope, dict) and envelope.get("ok") is True else None


def board_form(body: dict, run_order: Sequence[str]) -> dict:
    """A copy of `body` that no longer depends on the order between its runs, marked `observed.order == LANE_ORDER`.

    `runs` is put in `run_order` (a run not in it follows in its given order). Each run keeps its events in their own
    order and `seq`; `gseq` is renumbered over the runs in that order: run k's i-th event gets `offset_k + i`,
    `offset_k` the number of events of the runs before it, and its `am events` read (when it answered ok) the same.
    The `am runs` listing (when it answered ok) and `observed.run_dirs` are stably sorted by position in `run_order`,
    others last in their given order; git is formed as `lane_form` forms it. Nothing is dropped.
    """
    formed = copy.deepcopy(body)
    rank = _rank(run_order)
    offset = 0
    runs = sorted(formed.get("runs") or [], key=lambda run: rank(run["run"]))
    for run in runs:
        data = _ok_data(run["reads"]["events"])
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            data["events"] = _renumbered(data["events"], offset)
        run["events"] = _renumbered(run["events"], offset)
        offset += len(run["events"])
    if "runs" in formed:
        formed["runs"] = runs
    listing = _ok_data(formed.get("listing"))
    if isinstance(listing, dict) and isinstance(listing.get("runs"), list):
        listing["runs"] = sorted(listing["runs"], key=lambda row: rank(row.get("id") if isinstance(row, dict) else None))
    observed = formed.setdefault("observed", {})
    if isinstance(observed.get("run_dirs"), list):
        observed["run_dirs"] = sorted(observed["run_dirs"], key=rank)
    for side in ("before", "after"):
        state = (formed.get("git") or {}).get(side)
        if isinstance(state, dict):
            _form_git_state(state)
    observed["order"] = LANE_ORDER
    return formed


WATCH_ALL = "--all"
"""The argument that makes `am watch` read every run of the store."""

WATCH_LINE_KEYS = ("story", "seq", "gseq")
"""What an event line of `am watch` must hold for `watch_form` to place it."""


def _answered(entry: object) -> dict | None:
    data = _ok_data(entry)
    return data if isinstance(entry, dict) and entry.get("exit_code") == 0 and isinstance(data, dict) else None


def _watch_lines(lines: list[dict], run_order: Sequence[str], story_order: Sequence[str], where: str) -> list[dict]:
    others = [line for line in lines if "run_id" not in line]
    events = [line for line in lines if "run_id" in line]
    for line in events:
        if any(key not in line for key in WATCH_LINE_KEYS):
            raise ValueError(f"{where}: the line {line!r} has no story, seq or gseq")
    grouped: dict = {}
    for line in events:
        grouped.setdefault(line["run_id"], []).append(line)
    formed: list[dict] = []
    for run_id in sorted(grouped, key=_rank(run_order)):
        formed += _renumbered(lane_events(grouped[run_id], story_order), len(formed))
    return others + formed


def watch_form(body: dict, run_order: Sequence[str], story_order: Sequence[str]) -> dict:
    """A copy of `body` whose `am watch --all` output no longer depends on the order between its runs, marked
    `observed.order == LANE_ORDER`.

    In each stream whose `argv` holds `--all`, and in the `data.events` of each `am watch --all` command that answered
    ok, the lines without a `run_id` come first, in their order; the event lines follow, grouped by `run_id` in
    `run_order` (a run not in it after, in first-appearance order), each run's lines as `lane_events` sorts them, and
    `gseq` renumbered over the runs as `board_form` renumbers them: run k's i-th line gets `offset_k + i`. The
    `data.runs` rows of each `am runs` that answered ok are stably sorted by position in `run_order`, others last.
    Nothing is dropped. An event line without `story`, `seq` or `gseq` raises `ValueError` naming where it is and the
    line.
    """
    formed = copy.deepcopy(body)
    for index, stream in enumerate(formed.get("streams") or []):
        if WATCH_ALL in stream["argv"]:
            stream["lines"] = _watch_lines(stream["lines"], run_order, story_order, f"streams[{index}]")
    rank = _rank(run_order)
    for index, entry in enumerate(formed.get("commands") or []):
        data = _answered(entry)
        if data is None:
            continue
        if entry["argv"] == ["watch", WATCH_ALL] and isinstance(data.get("events"), list):
            data["events"] = _watch_lines(data["events"], run_order, story_order, f"commands[{index}]")
        elif entry["argv"][:1] == ["runs"] and isinstance(data.get("runs"), list):
            data["runs"] = sorted(data["runs"], key=lambda row: rank(row.get("id") if isinstance(row, dict) else None))
    formed.setdefault("observed", {})["order"] = LANE_ORDER
    return formed


def story_before(earlier_status: dict, earlier_story: str, later_status: dict, later_story: str) -> bool:
    """Whether `earlier_story`'s latest phase end is no later than `later_story`'s earliest phase start, each read from
    its own run's raw `am status`; false when either side is missing."""
    _, end = story_span(earlier_status, earlier_story)
    start, _ = story_span(later_status, later_story)
    return end is not None and start is not None and end <= start


def spans_disjoint(first_status: dict, first_story: str, second_status: dict, second_story: str) -> bool:
    """Whether the two stories' spans, each from its own run's raw `am status`, do not overlap in either order; false
    when any bound is missing."""
    first_start, first_end = story_span(first_status, first_story)
    second_start, second_end = story_span(second_status, second_story)
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_end <= second_start or second_end <= first_start


def phases_meet(first_status: dict, first_card: str, second_status: dict, second_card: str, phase: str) -> bool:
    """Whether the two subtasks' `phase` intervals, each from its own run's raw `am status`, intersect; false when any
    bound is missing."""
    first_start, first_end = phase_interval(first_status, first_card, phase)
    second_start, second_end = phase_interval(second_status, second_card, phase)
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_start <= second_end and second_start <= first_end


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
