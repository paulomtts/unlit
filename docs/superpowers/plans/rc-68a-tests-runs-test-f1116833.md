# RC.68a tests(runs): test_milestone_preflight_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the first 19 test functions (21 ids) of
`tests/modules/runs/application/services/test_milestone_preflight_service.py` run the real code over `wired(...)`, every
id kept; the rest of the file stays on its old rig for RC.68b.

**Architecture:** `Wired.milestone_preflights()` already builds `MilestonePreflightService` as `bootstrap/` does, so
`wired.py` is not changed. The new helpers stand beside the old `Rig` under names of their own (`a_board`, `fresh`,
`resumed`, `an_escalated_run`, `refreshed`, `refused`). Cards are on the real board, a recorded run and a live claim are in
the real store, the repository is real `git`; what the fakes' journals said is read from the store, the board, the refs,
the `FakeClock` and git's own trace (`GIT_TRACE2_EVENT`).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`f1116833`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.68a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 68, the first
card of its split.

**Deliverable:** every test function from the top of the file through
`test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` runs the real code over `wired(...)`, with
its ids kept or named under `Dropped:`. RC.68b migrates from `test_an_out_of_play_misshapen_story_is_not_judged` to the
end. A module-level builder both halves use gets its wired version beside the old one under a new name; RC.68b removes the
old one. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge
or as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the second half of the file; the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. An order test that passes because the later refusal was never set up. `test_a_misshapen_milestone_is_refused_leaving_nothing_behind`
   holds a live claim on the milestone card, and `test_a_sibling_cycle_is_refused_before_a_misshapen_story` has a
   misshapen Story 4; Step 5's mutant `shape before cycle` shows the second one bites.
2. A claim that is not live, so "does not refuse" proves nothing:
   `test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run` also reads the claim back as live.
3. A resume refused for another reason than the one named:
   `test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` first resumes the same run, then makes
   the milestone misshapen.
4. A preflight that refreshes git twice or before a refusal, writes, or starts an agent or a command: `trail(w)`, the
   clock and the exact `git` commands are compared in `refreshed(...)` and `refused(...)`.
5. A resume that takes the passed limit wait, checker or task edits over the recorded ones: each recorded value comes out
   of the real store (`an_escalated_run` answers the run as read back), and Step 5's mutant shows the six tests bite.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `seed_milestone`, `seed_story`, `seed_misshapen_story` on `FakeRunsBoard` | `CardSeed`s through the real CLI; the edge that closes a cycle through `blocked_into_a_cycle`; cards added after a run was recorded through `added` |
| `recorded(rig, a_recorded_run(...))` | `an_escalated_run(w, ...)`: the run recorded in the real store under a hold, then read back |
| `rig.records.claims = (a_holder(key),)` | `held(w, key)`: `records.hold(...)` then `hand_off`, a live lease of this process |
| `pid 4242 on box, heartbeat 12s ago` | this process's pid on `HERE`, the clock advanced 12.9 s after the hold |
| `rig.steps.journal` (`REFRESHED` or `[]`) | `traced()`: the argv of every `git` started, from git's trace; a refresh is `REFRESH` |
| `rig.records.journal == []` | `trail(w)` the same before and after |
| `clock.reads` 0 or 1 | the same `FakeClock`, plus `STORE_READS`: the real store reads it once to judge leases |
| `loaded.status == "escalated"` | the stored run's status, read after the refusal |

No case is dropped. The row parameter of the live-claim test is the claim with `<title>` for a card id, since the real
board mints the ids; the three row ids stay.

## File structure

- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (imports, constants, `driven`
  removed, new helpers, the first 19 test functions)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:574` (one note that names the fakes)

---

### Task 1: The first half of the milestone preflight tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py:1-360`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:574`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., now=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `added(w, cards) -> dict[str, str]`, `events(w)`,
  `git(repository, *args) -> str`, `blocked_into_a_cycle(w, title, blocker)`, `Wired.milestone_preflights()`,
  `.run(run_id) -> Run | None`, `.ids`, `.statuses()`, `.posts()`, `.agent`, `.fakes`, `.app.ports.runs.records`; from
  `tests/fakes/edges.py`: `HERE`, `REPO`, `SANDBOX`; from `services/board_seeds.py`: `MILESTONE_TITLE`, `PREFIX`,
  `shape_refusal(milestone, title, *problems) -> str`.
- Produces, for RC.68b, in the test file: `story(n, *, subtasks, chained, first_status, blocked_by) -> list[CardSeed]`,
  `a_deep_story(n)`, `a_board(*stories, cycle=None) -> Wired`, `a_chained_milestone() -> Wired`,
  `an_escalated_run(w, **config) -> Run`, `held(w, *claims)`, `fresh(w, **overrides)`, `resumed(w, **overrides)`,
  `traced()`, `trail(w)`, `refreshed(w)`, `refused(w, error, act=fresh, *, reads=0)`, `named(text, ids)`.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc68a-tmp && export TMPDIR=/tmp/rc68a-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_preflight_service.py | grep :: > /tmp/rc68a-before.txt
wc -l < /tmp/rc68a-before.txt
```

Expected: `59`.

- [ ] **Step 2: The imports and the constants**

Save this patch as `/tmp/rc68a-head.patch` and run `git apply --recount /tmp/rc68a-head.patch`, or make the edits by hand. It adds
imports and constants and removes `driven`, whose one user goes in Step 3. Every other old import, constant and helper
stays: the second half uses it.

```diff
--- a/tests/modules/runs/application/services/test_milestone_preflight_service.py
+++ b/tests/modules/runs/application/services/test_milestone_preflight_service.py
@@ -1,2 +1,6 @@
+import json
+import os
+from collections.abc import Callable, Iterator, Mapping, Sequence
+from contextlib import contextmanager
 from dataclasses import dataclass
 from datetime import UTC, datetime, timedelta
@@ -5,4 +9,5 @@
 import pytest
 
+from tests.fakes.edges import HERE, REPO, SANDBOX
 from tests.fakes.fake_clock import FakeClock
 from tests.fakes.fake_run_records import FakeRunRecords
@@ -20,5 +25,16 @@
     shape_refusal,
 )
+from tests.modules.runs.application.wired import (
+    SPREAD_UUIDS,
+    CardSeed,
+    Wired,
+    added,
+    blocked_into_a_cycle,
+    events,
+    git,
+    wired,
+)
 from tests.modules.runs.builders import a_plan_id
+from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim
 from unlit.modules.runs.application.logic.run_id import mint_run_id
 from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
@@ -54,4 +70,17 @@
 EDITS = {"name": "task", "remove": ["validate_plan"]}
 OTHER_EDITS = {"name": "task", "remove": ["review"]}
+INTEGRATE = f"{PREFIX}-integrate"
+TRACE = SANDBOX / "git-trace.json"
+REFRESH = [["-C", str(REPO), "remote"], ["-C", str(REPO), "worktree", "prune"]]
+"""The `git` commands of one refresh of `REPO`, which has no `origin`."""
+STORE_READS = 1
+"""How often the real store reads the clock to judge the leases of one claim check."""
+UNCHAINED_STORY_2 = (
+    'subtask "Story 2 subtask 2" (<Story 2 subtask 2>) of story "Story 2" (<Story 2>) is not blocked by'
+    ' "Story 2 subtask 1" (<Story 2 subtask 1>), the subtask before it'
+)
+DEEP_STORY_2 = (
+    'card "Story 2 deep card" (<Story 2 deep card>) sits under subtask "Story 2 subtask 1" (<Story 2 subtask 1>)'
+)
 
 
@@ -118,8 +147,4 @@
 
 
-def driven(what: str) -> str:
-    return f"{what} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or `unlit pause {OTHER_RUN}`"
-
-
 def edges(census: Census) -> list[tuple[str, list[str]]]:
     return [(story.id, story.blocked_by) for story in census.stories]
```

- [ ] **Step 3: The helpers**

Delete everything from `def test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record():` up to, and
not including, `def test_an_out_of_play_misshapen_story_is_not_judged():`. In its place put these helpers, then Step 4's
tests, two blank lines between them and before `test_an_out_of_play_misshapen_story_is_not_judged`:

```python
def story(
    n: int, *, subtasks: int = 1, chained: bool = True, first_status: str | None = None, blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    """The seeds of `Story <n>` under `MILESTONE_TITLE`, blocked by the cards `blocked_by` names, with its subtasks
    `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status`."""
    seeds = [CardSeed(f"Story {n}", parent=MILESTONE_TITLE, blocked_by=blocked_by)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
        seeds.append(CardSeed(
            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before, status=first_status if k == 1 else None,
        ))
    return seeds


def a_deep_story(n: int) -> list[CardSeed]:
    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program over `REPO` at `NOW` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short
    id, then the card `cycle[0]` blocked by the card `cycle[1]` too; `REPO` is located."""
    w = wired(
        cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], now=NOW, uuids=SPREAD_UUIDS,
    )
    if cycle is not None:
        blocked_into_a_cycle(w, *cycle)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_chained_milestone() -> Wired:
    return a_board(story(1, subtasks=2))


def an_escalated_run(w: Wired, **config: object) -> Run:
    """The milestone run `RESUME_RUN_ID` of `w`'s milestone, three stories at once and its config updated with `config`,
    as the store holds it once recorded `escalated`."""
    records = w.app.ports.runs.records
    run = Run(
        id=RESUME_RUN_ID, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", config=RunConfig(max_concurrent_stories=3, **config), milestone_id=w.ids[MILESTONE_TITLE],
    )
    with records.hold(run.id, ()):
        records.record_run(run)
    return w.run(run.id)


def held(w: Wired, *claims: str) -> None:
    """`OTHER_RUN` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)


def fresh(w: Wired, **overrides: object) -> MilestonePreflight:
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
    given.update(overrides)
    return w.milestone_preflights().preflight(w.ids[MILESTONE_TITLE], **given)


def resumed(w: Wired, **overrides: object) -> MilestonePreflight:
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=RESUME_RUN_ID, **overrides)


@contextmanager
def traced() -> Iterator[list[list[str]]]:
    """A list that holds, once the block has ended, the arguments of each `git` the program started in it, in
    order; a `git` that another `git` started is left out."""
    started: list[list[str]] = []
    TRACE.unlink(missing_ok=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_TRACE2_EVENT", str(TRACE))
        patch.delenv("GIT_TRACE2_PARENT_SID", raising=False)
        yield started
    lines = TRACE.read_text(encoding="utf-8").splitlines() if TRACE.exists() else []
    starts = [entry for entry in map(json.loads, lines) if entry["event"] == "start"]
    started.extend(entry["argv"][1:] for entry in starts if "/" not in entry["sid"])


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have left: the store's events and its run `RESUME_RUN_ID`, each card's status and
    comments, the repository's refs, the agents launched and the commands run."""
    return (
        events(w), w.run(RESUME_RUN_ID), w.statuses(), w.posts(), git(REPO, "for-each-ref"), list(w.agent.launches),
        list(w.fakes.commands.calls),
    )


def refreshed(w: Wired) -> MilestonePreflight:
    """What a fresh preflight answers, having left the trail as it was, run the `git` commands of one refresh and no
    other, and read the clock once beside the store's own reads."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        pre = fresh(w)
    assert (started, w.fakes.clock.reads - reads, trail(w)) == (REFRESH, STORE_READS + 1, before)
    return pre


def refused(
    w: Wired, error: type[BaseException], act: Callable[[Wired], MilestonePreflight] = fresh, *, reads: int = 0,
) -> BaseException:
    """The `error` that `act` raises, having left the trail as it was, run no `git` and read the clock `reads` times."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        with pytest.raises(error) as caught:
            act(w)
    assert (started, w.fakes.clock.reads - read, trail(w)) == ([], reads, before)
    return caught.value


def named(text: str, ids: Mapping[str, str]) -> str:
    """`text` with every `<title>` of `ids` replaced by that card's id."""
    for title, card_id in ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text
```

- [ ] **Step 4: The tests**

After the helpers:

```python
def test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    w = a_chained_milestone()
    milestone = w.ids[MILESTONE_TITLE]

    pre = refreshed(w)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.run_id, pre.run_record,
        (pre.base_branch, pre.branch_prefix, pre.max_concurrent), pre.keys,
    ) == (
        REPO, None, milestone, mint_run_id(milestone, NOW),
        Run(
            id=mint_run_id(milestone, NOW), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
            status="started", started_at=NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=milestone,
        ),
        ("main", PREFIX, 1),
        [
            f"card:{milestone}", f"card:{w.ids['Story 1 subtask 1']}", f"card:{w.ids['Story 1 subtask 2']}",
            f"branch:{INTEGRATE}",
        ],
    )


def test_a_fresh_run_records_the_suite_and_the_opt_out():
    w = a_chained_milestone()

    pre = fresh(w, commands=("x",), allow_no_verification=True)
    default = fresh(w)

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_the_launcher_and_its_warning():
    w = a_chained_milestone()

    fallback = fresh(w, launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = fresh(w, launcher="bwrap")
    default = fresh(w)

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override():
    pre = fresh(
        a_chained_milestone(), harness_timeout=600.0, harness_timeouts={"review": 900.0},
        harness_override=(1.0, {"plan": 2.0}),
    )

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts) == (600.0, {"review": 900.0})


def test_a_fresh_run_records_its_limit_wait():
    assert fresh(a_chained_milestone(), max_limit_wait_hours=6.0).run_record.config.max_limit_wait_hours == 6.0


def test_a_resume_keeps_the_recorded_limit_wait():
    w = a_chained_milestone()
    an_escalated_run(w, max_limit_wait_hours=2.0)

    pre = resumed(w, max_limit_wait_hours=6.0)

    assert pre.run_record.config.max_limit_wait_hours == 2.0


def test_a_fresh_run_records_its_checker():
    w = a_chained_milestone()

    pre = fresh(w, checks=CHECK)
    default = fresh(w)

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_resume_keeps_the_recorded_checker():
    w = a_chained_milestone()
    an_escalated_run(w, check=CHECK)

    given = resumed(w, checks=OTHER)
    omitted = resumed(w)

    assert (given.run_record.config.check, omitted.run_record.config.check) == (CHECK, CHECK)


def test_a_resume_of_a_run_without_a_checker_stays_without_one():
    w = a_chained_milestone()
    an_escalated_run(w)

    pre = resumed(w, checks=CHECK)

    assert pre.run_record.config.check is None
    assert "check" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_fresh_run_records_its_task_edits():
    w = a_chained_milestone()

    pre = fresh(w, task_edits=EDITS)
    default = fresh(w)

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_keeps_the_recorded_task_edits():
    w = a_chained_milestone()
    an_escalated_run(w, task_edits=EDITS)

    given = resumed(w, task_edits=OTHER_EDITS)
    omitted = resumed(w)

    assert (given.run_record.config.task_edits, omitted.run_record.config.task_edits) == (EDITS, EDITS)


def test_a_resume_of_a_run_without_task_edits_stays_without_them():
    w = a_chained_milestone()
    an_escalated_run(w)

    pre = resumed(w, task_edits=EDITS)

    assert pre.run_record.config.task_edits is None
    assert "task_edits" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_with_a_launcher_and_a_harness_override_keeps_the_recorded_checker():
    w = a_chained_milestone()
    an_escalated_run(w, check=CHECK)

    pre = resumed(
        w, checks=OTHER, launcher="bwrap", isolation_warning=FALLBACK_WARNING, commands=["uv run pytest -q"],
        harness_override=(None, {"implement": 1200.0}),
    )

    assert (pre.run_record.config.check, pre.run_record.config.launcher, pre.run_record.config.harness_timeouts) == (
        CHECK, "bwrap", {"implement": 1200.0},
    )


def test_a_fresh_run_of_an_empty_milestone_plans_nothing_and_claims_the_milestone_and_its_integration_branch():
    w = a_board()
    milestone = w.ids[MILESTONE_TITLE]

    pre = refreshed(w)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.milestone_id) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{milestone}", f"branch:{INTEGRATE}"], milestone,
    )


@pytest.mark.parametrize("claim", [
    pytest.param(f"card:<{MILESTONE_TITLE}>", id="a live claim on the milestone card"),
    pytest.param("card:<Story 1 subtask 2>", id="a live claim on a remaining subtask"),
    pytest.param(f"branch:{INTEGRATE}", id="a live claim on the integration branch"),
])
def test_a_live_claim_refuses_before_git_naming_its_holder(claim):
    w = a_chained_milestone()
    key = named(claim, w.ids)
    held(w, key)
    w.fakes.clock.advance(12.9)

    error = refused(w, ClaimedError, reads=STORE_READS + 1)

    assert (error.key, error.run_id, str(error)) == (
        key, OTHER_RUN,
        f"{key.replace(':', ' ', 1)} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat 12s ago);"
        f" wait for it, or `unlit pause {OTHER_RUN}`",
    )


def test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run():
    w = a_board(story(1, subtasks=2, first_status="done"))
    done = card_claim(w.ids["Story 1 subtask 1"])
    held(w, done)

    pre = refreshed(w)

    assert (pre.keys, w.app.ports.runs.records.live_claim([done], excluding=None).run_id) == (
        [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1 subtask 2"]), branch_claim(INTEGRATE)], OTHER_RUN,
    )


def test_a_misshapen_milestone_is_refused_leaving_nothing_behind():
    w = a_board(story(1, subtasks=2), story(2, subtasks=2, chained=False))
    held(w, card_claim(w.ids[MILESTONE_TITLE]))

    error = refused(w, CardShapeError)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, UNCHAINED_STORY_2), w.ids)


def test_a_sibling_cycle_is_refused_before_a_misshapen_story():
    w = a_board(
        story(1, subtasks=2), story(2), story(3, blocked_by=["Story 2"]), story(4, subtasks=2, chained=False),
        cycle=("Story 2", "Story 3"),
    )

    assert "could not be ordered" in str(refused(w, CensusOrderError))


def test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen():
    w = a_chained_milestone()
    loaded = an_escalated_run(w)
    before = resumed(w)
    ids = {**w.ids, **added(w, a_deep_story(2))}

    error = refused(w, CardShapeError, resumed)

    assert (before.resumed, str(error), w.run(RESUME_RUN_ID).status) == (
        loaded, named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_STORY_2), ids), "escalated",
    )
```

Run:

```bash
export TMPDIR=/tmp/rc68a-tmp
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_milestone_preflight_service.py
uv run ruff check tests/modules/runs/application/services/test_milestone_preflight_service.py
```

Expected: `59 passed` in about 3 s, no test over 1 s (the slowest about 0.2 s); `All checks passed!`. Note the times for
Step 9.

- [ ] **Step 5: See each test fail for the right reason**

A migrated test is green from the start, so break the service instead and see the tests that own the behaviour fail. Save
this as `/tmp/rc68a-mutate.py` (it is not committed; it puts the service back even when it fails):

```python
import pathlib
import re
import subprocess

SERVICE = pathlib.Path("unlit/modules/runs/application/services/milestone_preflight_service.py")
TESTS = "tests/modules/runs/application/services/test_milestone_preflight_service.py"
REFRESH = "            self._upkeep.refresh_git(root)\n"
MUTANTS = {
    "no shape check": ("            assert_card_shape(tree)\n", ""),
    "shape before cycle": (
        "            plan = flatten_milestone(tree)\n",
        "            assert_card_shape(tree)\n            plan = flatten_milestone(tree)\n",
    ),
    "no claim check": ("        if holder is not None:", "        if False:"),
    "refresh twice": (REFRESH, REFRESH * 2),
    "refresh before the board": (
        "        roots = self._board", "        self._upkeep.refresh_git(root)\n        roots = self._board",
    ),
    "a resume takes the passed values": (
        '{"verify": list(commands), "allow',
        '{"check": checks, "task_edits": task_edits, "max_limit_wait_hours": 6.0, "verify": list(commands), "allow',
    ),
    "a fresh run records no setting": (
        "                milestone_id=milestone_card.id,\n            )\n",
        "                milestone_id=milestone_card.id,\n            )\n"
        "            run_record.config = RunConfig(max_concurrent_stories=9)\n",
    ),
}
whole = SERVICE.read_text(encoding="utf-8")
try:
    for name, (old, new) in MUTANTS.items():
        assert whole.count(old) >= 1, name
        SERVICE.write_text(whole.replace(old, new, 1), encoding="utf-8")
        out = subprocess.run(["uv", "run", "pytest", "-q", "--tb=no", TESTS], capture_output=True, text=True).stdout
        print(f"== {name}")
        print("\n".join(re.sub(r"^FAILED .*::| - .*", "", line) for line in out.splitlines() if line.startswith("FAILED")))
finally:
    SERVICE.write_text(whole, encoding="utf-8")
```

Run: `export TMPDIR=/tmp/rc68a-tmp; python3 /tmp/rc68a-mutate.py; git status --short unlit`

Expected, of the first half (tests of the second half fail too, and are not listed here), and no line from `git status`:

| Mutant | Fails |
|---|---|
| no shape check | `test_a_misshapen_milestone_is_refused_leaving_nothing_behind`, `test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` |
| shape before cycle | `test_a_sibling_cycle_is_refused_before_a_misshapen_story` |
| no claim check | the three rows of `test_a_live_claim_refuses_before_git_naming_its_holder` |
| refresh twice | `test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record`, `test_a_fresh_run_of_an_empty_milestone_plans_nothing_and_claims_the_milestone_and_its_integration_branch`, `test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run` |
| refresh before the board | the three above, the three live-claim rows, the two misshapen tests and the sibling cycle |
| a resume takes the passed values | the six tests `test_a_resume_*` |
| a fresh run records no setting | the six tests `test_a_fresh_run_records_*`, and `test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record` |

Every one of the 19 functions fails under at least one mutant. If one does not, fix its `given`, not the mutant.

- [ ] **Step 6: The map row**

One note of `docs/project/engine-test-map/test_orchestrate.md` names what the fakes did. Save this patch as
`/tmp/rc68a-map.patch` and run `git apply --unidiff-zero /tmp/rc68a-map.patch`, or edit the row to the `+` text:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index bc9b3f57..bd1a5725 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -574 +574 @@ Not built here:
-| `test_a_milestone_run_is_refused_while_a_live_run_claims_one_of_its_cards:5912` | reshaped | `PF::test_a_live_claim_refuses_before_git_naming_its_holder` | rows `a live claim on the milestone card`, `a live claim on a remaining subtask`: the fake's held claim stands for the planted live lease; "nothing made" is `steps.journal == []`, `records.journal == []` |
+| `test_a_milestone_run_is_refused_while_a_live_run_claims_one_of_its_cards:5912` | reshaped | `PF::test_a_live_claim_refuses_before_git_naming_its_holder` | rows `a live claim on the milestone card`, `a live claim on a remaining subtask`: a live lease in the real store stands for the planted one; "nothing made" is no `git` in git's own trace, and the store's events, the cards and the refs the same before and after |
```

- [ ] **Step 7: Check that nothing lost its last user, and the ids**

```bash
export TMPDIR=/tmp/rc68a-tmp
F=tests/modules/runs/application/services/test_milestone_preflight_service.py
for name in a_holder a_rig a_seeded_rig recorded a_recorded_run edges wave_ids lookup two_milestone_threes a_sibling_cycle \
  seed_misshapen_story shape_problem shape_refusal branch_of REFRESHED; do echo "$name: $(grep -cw "$name" $F)"; done
grep -c 'driven(' $F
uv run pytest --collect-only -q $F | grep :: > /tmp/rc68a-after.txt
diff /tmp/rc68a-before.txt /tmp/rc68a-after.txt && echo same ids
timeout 300 uv run pytest -q tests/architecture
```

Expected: every count at least 2; `0` for `driven(`; `same ids`; the architecture tests pass (about 50 s). The second half
still uses `FakeRunsBoard`, `FakeRunRecords`, `FakeWorkflowSteps` and the old `Rig`, so nothing else is deleted and
`LEGACY_RUNS` is unchanged.

- [ ] **Step 8: Gates**

The suite takes about 5 minutes, so give the call a 10-minute timeout:

```bash
export TMPDIR=/tmp/rc68a-tmp
timeout 590 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

Put the times Step 4 measured in the `Time:` line.

```bash
git add tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(runs): the first half of milestone_preflight_service runs the real code

Every test from the top of the file through
test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen runs MilestonePreflightService over the wired
program: the cards are on the real board, a resumed run is recorded in and read back from the real store, a claim is a live
lease the store holds. The refresh is read from git's own trace; that nothing is written is the store's events and run, the
cards' statuses and comments and the repository's refs, the same before and after. The new helpers stand beside the old
rig, which the second half (RC.68b) still uses, so LEGACY_RUNS is unchanged. No id is dropped.

The code wins: the store reads the clock once to judge the leases of a claim check, so a preflight that gets that far
reads it once more than the service does; a claim's holder is this process, its heartbeat aged by the clock.

Map: one note of test_orchestrate.md says what the live-claim test asserts now in place of the fakes.

Time: the file's 59 tests in about 3 s with temporary files in RAM, about 50 ms each, none over 1 s (slowest 0.2 s).

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

---

## Self-review against the card

- The first half over `wired(...)`, cut at the named function, ids kept: Steps 3, 4 and 7; none dropped.
- Recipe steps 1 to 9: Steps 1; 2, 3 and 4 (wiring and assertions; this half scripts no failing step); 5; 7; 8; 9.
- The wired builders beside the old ones under new names: the Interfaces block lists them for RC.68b.
- Map rows: Step 6. Time: Step 4 and the commit body.
- No new fake, no `#` comment, no wall clock, no change left under `unlit/`.
- Seen, not changed here: `traced`, `trail` and `held` now stand in three preflight test files. Moving them to `wired.py`
  would edit files of other cards; report it.
