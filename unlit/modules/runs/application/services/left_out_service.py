from collections.abc import Collection, Iterator, Mapping, Sequence
from itertools import count
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.build_history import HEADS, build_history, current_branch, set_aside_detail
from unlit.modules.runs.application.logic.inventory import (
    OPEN,
    held_text,
    kept_again,
    missing_work,
    stands_on,
    stopped_text,
    wrong_builds,
)
from unlit.modules.runs.application.logic.left_out import out_of_play
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.build_history import BuildHistory
from unlit.modules.runs.domain.integration import LeftOut
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.settings import DEFAULT_PLANS_DIR


class LeftOutService:
    """Compares, for the run `run_id` of the milestone `milestone_id`, the builds of the cards that git shows with the board:
    what the integration branch lacks, and what it should not hold. It writes nothing. `statuses`, when given, tells which
    cards other runs of the milestone built."""

    def __init__(
        self, steps: WorkflowSteps, records: RunRecords, board: RunsBoard, run_id: str, milestone_id: str | None,
        statuses: MilestoneStatuses | None = None,
    ) -> None:
        self._steps = steps
        self._records = records
        self._board = board
        self._run_id = run_id
        self._milestone_id = milestone_id
        self._statuses = statuses

    def judge(self, repo_dir: Path, branch: str, tips: Mapping[str, str], planned: Collection[str] = ()) -> LeftOut:
        """What the joined local branch `branch` of the repository at `repo_dir` lacks and holds against the board: the
        `missing_work`, then one `held_text` for each of the `wrong_builds` it holds; `tips` maps each integrated story to its
        tip and `planned` holds the branches of the run's plan.

        A canceled card that is the tip of its story stays by the plan and is not told. A git that cannot answer is itself
        one of `missing`. With no build of a card nothing is judged and the board is not read. A `BoardError` propagates.
        """
        run = self._records.load_run(self._run_id)
        if run is None:
            return LeftOut()
        read = self._read(repo_dir, branch, run.branch_prefix, base=run.base_branch)
        if read is None or (tips and HEADS + branch not in read[1]):
            return LeftOut((f"git could not list the branches {branch} does not hold; resume the run to ask again",))
        history, refs = read
        if self._milestone_id is None or not (history.heads or history.found):
            return LeftOut()
        root, foreign = self._milestone(repo_dir)
        held = history.reach([refs.get(HEADS + branch, "")])
        found = missing_work(root, run, tips, branch, held, history, planned)
        warnings = [*found.warnings]
        ends = {history.heads.get(tip) for tip in tips.values()}
        built = {row.card_id for story in run.stories for row in story.subtasks if row.status == "done"}
        for build, card, reason in wrong_builds(root, held, history, planned, run.branch_prefix, foreign, built):
            above = stands_on(root, build, held, history)
            if above is not None or build.sha not in ends or reason == OPEN:
                warnings.append(held_text(build, card, reason, above, branch))
        return LeftOut(found.missing, tuple(warnings))

    def taken_out(self, repo_dir: Path, branch: str, tips: Sequence[str], planned: Collection[str]) -> str | None:
        """Why no story may be joined into the local branch `branch` of the repository at `repo_dir`, with what to do:
        `set_aside_detail` of the `wrong_builds` that `branch` holds and that joining `tips` afresh would drop; `None` when
        there is none or `branch` does not exist.

        What the base, one of `tips` or the `current_branch` of a card in play holds is no such build, and neither is one of
        a card of another milestone that no run of this one built. Refs and commits alone are read, never what a worktree
        holds. A git that cannot answer is a reason too. A `BoardError` propagates.
        """
        run = self._records.load_run(self._run_id)
        read = None if run is None else self._read(repo_dir, branch, run.branch_prefix, base=run.base_branch, tips=tips)
        if run is None or read is None:
            return None if run is None else f"git could not read what {branch} holds; resume the run to ask again"
        history, refs = read
        held = history.reach([refs.get(HEADS + branch, "")]) - history.covered(history.heads.get(tip, "") for tip in tips)
        if self._milestone_id is None or not history.builds_in(held):
            return None
        root, foreign = self._milestone(repo_dir)
        held -= history.covered(_going_by(root, history, planned, run.branch_prefix))
        found = wrong_builds(root, held, history, planned, run.branch_prefix, foreign)
        if any(card in foreign.values() for _, card, _ in found):
            own = self._built_by_the_milestone(run)
            found = [each for each in found if each[1] not in foreign.values() or each[1] in own]
        if not found:
            return None
        keep = kept_again(root, [build for build, _, _ in found], history.heads, run.branch_prefix)
        return set_aside_detail(
            repo_dir, branch, "the stories are joined on", [stopped_text(*each) for each in found],
            self._free_name(repo_dir, branch, refs), "To join the stories again without it", f"`unlit resume {self._run_id}`",
        ) + (f" To keep that work instead, skip steps 1 and 2, set {keep} to `done` again and do step 3." if keep else "")

    def leftover(self, repo_dir: Path, branch: str, tips: Sequence[str]) -> str | None:
        """Why the merged base `branch` of an earlier try is not to be used again for `tips`: `set_aside_detail` of the
        builds it holds and neither a tip nor the `current_branch` of a card in play does; `None` when there is none or `branch`
        does not exist."""
        if not self._steps.ref_exists(repo_dir, HEADS + branch):
            return None
        read = self._read(repo_dir, branch, branch.rpartition("/")[0], tips=tips)
        if read is None:
            return f"git could not read what {branch} holds; resume the run to ask again"
        history, refs = read
        root, _ = self._milestone(repo_dir)
        right = [*(history.heads.get(tip, "") for tip in tips), *_going_by(root, history, (), branch.rpartition("/")[0])]
        held = history.reach([refs[HEADS + branch]]) - history.covered(right)
        builds = [f"a build of card {build.name[-8:]} (commit {build.sha[:8]})" for build in history.builds_in(held)]
        return None if not builds else set_aside_detail(
            repo_dir, branch, "this story starts from, merged in an earlier try", builds, self._free_name(repo_dir, branch, refs),
            "To merge it again without it", f"`unlit resume {self._run_id}`",
        )

    def _read(
        self, repo_dir: Path, branch: str, prefix: str, *, base: str | None = None, tips: Sequence[str] = (),
    ) -> tuple[BuildHistory, dict[str, str]] | None:
        """In three git commands, the builds under `prefix` and the commits of `branch`, `tips` and every build that `base`,
        local or on `origin`, does not hold, with the commit of each ref read; `None` when git could not answer."""
        ref, bases = HEADS + branch, [] if base is None else [HEADS + base, f"refs/remotes/origin/{base}"]
        listing = self._steps.run_git(repo_dir, (
            "for-each-ref", "--sort=-committerdate", "--format=%(objectname) %(refname)",
            f"{HEADS}{prefix}/", f"refs/unlit/stale/{prefix}/", ref, f"{ref}-*", *bases,
        ))
        refs = {name: sha for sha, name in (line.split(" ", 1) for line in filter(None, (listing or "").split("\n")))}
        cards = {name: sha for name, sha in refs.items() if f"/{prefix}/task-" in name}
        wanted = [*([ref] if ref in refs else []), *tips, *dict.fromkeys(cards.values())]
        if listing is None or not wanted:
            return None if listing is None else (build_history(refs, "", "", prefix), refs)
        commits = [*wanted, "--not", *[name for name in bases if name in refs], "--"]
        log = self._steps.run_git(repo_dir, ("log", "--format=%H %P%x09%T %at%x09%s", *commits))
        plans = self._steps.run_git(repo_dir, (
            "log", "--full-history", "--diff-filter=A", "--name-only", "--format=%x09%H", *commits, DEFAULT_PLANS_DIR,
        ))
        return None if log is None or plans is None else (build_history(refs, log, plans, prefix), refs)

    def _free_name(self, repo_dir: Path, branch: str, refs: Collection[str]) -> str:
        names = (f"{branch}-old" if n == 1 else f"{branch}-old-{n}" for n in count(1))
        return next(
            name for name in names
            if HEADS + name not in refs and self._steps.run_git(worktree_for(repo_dir, name), ("rev-parse", "--git-dir")) is None
        )

    def _milestone(self, repo_dir: Path) -> tuple[CardNode, dict[str, str]]:
        roots = {root.id: root for root in self._board.roots(repo_dir=repo_dir)}
        root = roots.pop(self._milestone_id or "")
        return root, {short_id(card): card for card in _ids([*roots.values()])}

    def _built_by_the_milestone(self, run: Run) -> set[str]:
        listed = () if self._statuses is None else self._statuses.own_milestone_runs(run.repo_dir).runs
        runs = [self._records.load_run(each.id) for each in listed if each.milestone_id == self._milestone_id]
        return {row.card_id for each in (run, *runs) if each is not None for story in each.stories for row in story.subtasks}


def _going_by(root: CardNode, history: BuildHistory, planned: Collection[str], prefix: str) -> list[str]:
    """The commit of the `current_branch` of each card in play of the milestone `root` that has one."""
    in_play = (card for story in root.children for card in story.children if out_of_play((story, card)) is None)
    return [history.heads[name] for card in in_play if (name := current_branch(card, history, planned, prefix)) is not None]


def _ids(cards: Sequence[CardNode]) -> Iterator[str]:
    for card in cards:
        yield card.id
        yield from _ids(card.children)
