from collections.abc import Collection, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.blocker_base import (
    blockers_below,
    lacking_text,
    nothing_left_text,
    taken_out_text,
)
from unlit.modules.runs.application.logic.build_history import HEADS, current_branch, set_aside_steps
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.inventory import going_by, held_text, kept_again, stands_on, stopped_text, wrong_builds
from unlit.modules.runs.application.logic.left_out import out_of_play
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.unjoined_work import unjoined_work
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.build_reader_service import BuildReaderService
from unlit.modules.runs.domain.build_history import Build, BuildHistory
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns
from unlit.modules.runs.domain.published import CardNode


class BlockerBaseService(BuildReaderService):
    """Judges, by the rule a milestone run judges its own result by, whether another milestone may be built on the integrate
    branch of a finished one. It reads git, and the records for its last own run and for a card that is on another milestone
    now; it reads no board and writes nothing."""

    def __init__(self, steps: WorkflowSteps, records: RunRecords, statuses: MilestoneStatuses) -> None:
        super().__init__(steps)
        self._records = records
        self._statuses = statuses

    def base(
        self, root: Path, card: CardNode, roots: Sequence[CardNode], own: OwnRuns, prefix: str, *, also_open: Collection[str] = (),
    ) -> tuple[str | None, str | None]:
        """Why the integrate branch of the finished milestone `card` of the repository at `root`, which has an own run and
        whose branch under `prefix` exists, is no base, and else what to warn of; each is `None` when there is nothing to say.

        It is no base when it lacks a finished card (`unjoined_work`), when it holds work that joining the milestone afresh
        would drop, but for a canceled card its last own run kept in its story's stack, or when it lacks the result of a
        milestone `blockers_below` gives, or that result lacks a finished card
        and its last run did not end `done`. The warning has one `held_text` for each other build it should not hold. A git
        that cannot answer is a reason too. One reading of git answers the first two, and one listing the third.
        """
        by_id = {each.id: each for each in roots}
        lacks, held, warning = self._own_work(root, card, by_id, own, prefix)
        reason = lacks or held or self._below(root, card, by_id, own, prefix, also_open)
        return reason, None if reason else warning

    def _own_work(
        self, root: Path, card: CardNode, by_id: Mapping[str, CardNode], own: OwnRuns, prefix: str,
    ) -> tuple[str | None, str | None, str | None]:
        branch, newest = integration_branch(prefix), own.newest(card.id)
        base = "" if newest is None else newest.base_branch
        read = self.read(root, branch, prefix, base=base or None)
        if read is None:
            return unjoined_work(card, None, prefix), None, None
        history, refs = read
        held = history.reach([refs.get(HEADS + branch, "")])
        lacks = _lacking(card, history, held, prefix)
        if lacks is not None:
            return lacks, None, None
        tips = {history.heads.get(tip, "") for _, tip in merge_order(flatten_milestone(card).stories, prefix, base)}
        ends = {history.heads.get(name, "") for name in self._kept_ends(card, newest)}
        kept = history.covered([*tips, *ends, *going_by(card, history, (), prefix)])
        foreign = {short_id(each): each for other in by_id.values() if other.id != card.id for each in _ids(other)}
        taken = wrong_builds(card, held - kept, history, (), prefix, foreign)
        if any(each in foreign.values() for _, each, _ in taken):
            built = self._built(own, card.id)
            taken = [each for each in taken if each[1] not in foreign.values() or each[1] in built]
        if taken:
            return None, self._taken_out(root, card, by_id, prefix, taken, history, refs), None
        warnings = [
            held_text(build, each, reason, above, branch)
            for build, each, reason in wrong_builds(card, held, history, (), prefix, foreign)
            if (above := stands_on(card, build, held, history)) is not None or build.sha not in tips
        ]
        return None, None, "; ".join(warnings) or None

    def _kept_ends(self, card: CardNode, newest: OwnRun | None) -> set[str]:
        """The branches of the canceled or archived cards of the milestone `card` that its own run `newest`, when it ended
        `done`, built and kept in the stack of their story: those taken out before that run ended."""
        run = None if newest is None or newest.live or newest.status != "done" else self._records.load_run(newest.id)
        ended = None if run is None else self._statuses.run_ended_at(run.id)
        if run is None or ended is None:
            return set()
        out = {
            each.id for story in card.children if not is_out_of_play(story.status) for each in story.children
            if is_out_of_play(each.status) and each.written_at is not None and datetime.fromisoformat(each.written_at) <= ended
        }
        return {row.branch for story in run.stories for row in story.subtasks if row.status == "done" and row.card_id in out}

    def _taken_out(
        self, root: Path, card: CardNode, by_id: Mapping[str, CardNode], prefix: str,
        taken: Sequence[tuple[Build, str, str | None]], history: BuildHistory, refs: Collection[str],
    ) -> str:
        branch = integration_branch(prefix)
        held = [stopped_text(*each) for each in taken]
        if all(out_of_play((story, each)) is not None for story in card.children for each in story.children):
            return nothing_left_text(card, branch, held, [each for each in card.blocked_by if each in by_id])
        steps = set_aside_steps(
            root, branch, self.free_name(root, branch, refs), f"`unlit run --milestone {card.id} --branch-prefix {prefix}`",
        )
        return taken_out_text(card, branch, held, steps, kept_again(card, [each for each, _, _ in taken], history.heads, prefix))

    def _below(
        self, root: Path, card: CardNode, by_id: Mapping[str, CardNode], own: OwnRuns, prefix: str, also_open: Collection[str],
    ) -> str | None:
        chain = blockers_below(card, by_id, own, also_open)
        if not chain:
            return None
        prefixes = {below.id: newest.branch_prefix for below, _ in chain if (newest := own.newest(below.id)) is not None}
        prefixes[card.id] = prefix
        branches = {each: integration_branch(prefixes[each]) for each in prefixes}
        listing = self._steps.run_git(root, (
            "for-each-ref", "--format=%(refname)", "--no-merged", HEADS + branches[card.id],
            *(HEADS + branches[below.id] for below, _ in chain),
        ))
        if listing is None:
            return unjoined_work(card, None, prefix)
        for below, above in chain:
            if HEADS + branches[below.id] in listing.split("\n"):
                run = (
                    f"`unlit run --milestone {above.id} --branch-prefix {prefixes[above.id]} --base-branch {branches[below.id]}`"
                )
                read = self.read(root, branches[above.id], prefixes[above.id])
                free = self.free_name(root, branches[above.id], () if read is None else read[1])
                return lacking_text(card, above, below, own, prefixes[above.id], set_aside_steps(root, branches[above.id], free, run))
            newest = own.newest(below.id)
            if newest is not None and newest.status != "done":
                lacks, _, _ = self._own_work(root, below, by_id, own, prefixes[below.id])
                if lacks is not None:
                    return f"which is built on milestone {below.id}, {lacks}"
        return None

    def _built(self, own: OwnRuns, milestone_id: str) -> set[str]:
        runs = [self._records.load_run(each.id) for each in own.runs if each.milestone_id == milestone_id]
        return {row.card_id for run in runs if run is not None for story in run.stories for row in story.subtasks}


def _lacking(card: CardNode, history: BuildHistory, held: set[str], prefix: str) -> str | None:
    joined = history.covered(held)
    unheld = {name for name, sha in history.heads.items() if sha in history.commits and sha not in joined}
    renamed = {
        each.id: name for story in card.children for each in story.children
        if is_finished(each.status) and out_of_play((story, each)) is None
        and subtask_branch(prefix, SubtaskPlan(each.id, each.title, each.status)) not in history.heads
        and (name := current_branch(each, history, (), prefix)) is not None
    }
    return unjoined_work(card, unheld, prefix, renamed)


def _ids(card: CardNode) -> list[str]:
    return [each for child in card.children for each in (child.id, *_ids(child))]
