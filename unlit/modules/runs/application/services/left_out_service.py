from collections.abc import Collection, Iterator, Mapping, Sequence
from itertools import count
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.left_out import (
    finished_out_of_play,
    finished_rows,
    left_out,
    left_out_elsewhere,
    out_of_play,
    still_joined_text,
)
from unlit.modules.runs.application.logic.taken_out import (
    HEADS,
    current_builds,
    is_card_branch,
    joined_builds,
    kept_again,
    taken_out,
    taken_out_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.integration import LeftOut
from unlit.modules.runs.domain.published import CardNode


class LeftOutService:
    """Judges, from git and not from the plan, whether the integration branch of the run `run_id` of the milestone
    `milestone_id` holds every card that run finished, and every other finished card of the stories it integrates. It
    writes nothing."""

    def __init__(
        self, steps: WorkflowSteps, records: RunRecords, board: RunsBoard, run_id: str, milestone_id: str,
    ) -> None:
        self._steps = steps
        self._records = records
        self._board = board
        self._run_id = run_id
        self._milestone_id = milestone_id

    def judge(self, repo_dir: Path, branch: str, tips: Mapping[str, str]) -> LeftOut:
        """The finished work the local branch `branch` of the repository at `repo_dir` does not hold, as `left_out` tells
        it for the cards the run finished, then as `left_out_elsewhere` tells it for the other finished cards of the board,
        `tips` mapping each integrated story to its tip.

        One `git for-each-ref` lists the local branches `branch` does not hold, so a deleted branch is no evidence;
        when `tips` is empty one lookup first asks whether `branch` exists, and without it no branch is held. The
        board is read only when the branch of a card the run finished, or a card's branch under the run's prefix, is
        listed. A git that cannot answer is itself one of `missing`. A `BoardError` and a `WorkflowStepError`
        propagate.
        """
        held = bool(tips) or self._steps.ref_exists(repo_dir, f"refs/heads/{branch}")
        unmerged = ("--no-merged", f"refs/heads/{branch}") if held else ()
        listing = self._steps.run_git(repo_dir, ("for-each-ref", "--format=%(refname)", *unmerged, "refs/heads/"))
        if listing is None:
            return LeftOut((f"git could not list the branches {branch} does not hold; resume the run to ask again",))
        run = self._records.load_run(self._run_id)
        listed = {line.removeprefix("refs/heads/") for line in listing.splitlines()}
        if run is None:
            return LeftOut()
        rows = finished_rows(run, listed)
        if not rows and not any(name.startswith(f"{run.branch_prefix}/task-") for name in listed):
            return LeftOut()
        root = self._board.tree(self._milestone_id, repo_dir=repo_dir)
        found = left_out(rows, root, tips, branch, self._run_id)
        told = {row.branch for _, row in rows}
        others = left_out_elsewhere(root, listed, told, tips, branch, run)
        return LeftOut((*found.missing, *others.missing), (*found.warnings, *others.warnings))

    def still_joined(self, repo_dir: Path, branch: str) -> list[str]:
        """One `still_joined_text` for each card `finished_out_of_play` gives of which the local branch `branch` of the
        repository at `repo_dir` holds a branch that a branch of a card in play, held by it too, holds as well; the card in
        play is the first in the order of the board. None for a branch that is the very commit of that other one, or that
        the run's base holds.

        The board is read only when `branch` holds a card's branch under the run's prefix. A git that cannot answer tells
        nothing. A `BoardError` and a `WorkflowStepError` propagate.
        """
        run = self._records.load_run(self._run_id)
        if run is None:
            return []
        pattern = f"refs/heads/{run.branch_prefix}/"
        listing = self._steps.run_git(repo_dir, (
            "for-each-ref", "--merged", f"refs/heads/{branch}", "--format=%(objectname) %(refname)", pattern,
        ))
        heads = {
            name: sha for sha, name in (line.split(" ", 1) for line in (listing or "").splitlines())
            if is_card_branch(name.removeprefix(HEADS), run.branch_prefix)
        }
        if not heads:
            return []
        root = self._board.tree(self._milestone_id, repo_dir=repo_dir)
        in_play = [card for story in root.children for card in story.children if out_of_play((story, card)) is None]
        bases = {f"refs/heads/{run.base_branch}", f"refs/remotes/origin/{run.base_branch}"}
        texts: dict[str, str] = {}
        for card, reason in finished_out_of_play(root, run):
            for head in [name for name in heads if name.endswith(short_id(card.id))]:
                held = self._steps.run_git(
                    repo_dir, ("for-each-ref", "--contains", head, "--format=%(refname)", pattern, *sorted(bases)),
                )
                holders = set((held or "").splitlines())
                over = [name for name in holders if name in heads and heads[name] != heads[head]]
                above = next((each.id for each in in_play if any(name.endswith(short_id(each.id)) for name in over)), None)
                if above is not None and not holders & bases:
                    texts.setdefault(card.id, still_joined_text(card.id, reason, above, branch))
        return list(texts.values())

    def taken_out(
        self, repo_dir: Path, branch: str, base_branch: str, tips: Sequence[str], planned: Collection[str],
    ) -> str | None:
        """Why no story may be joined into the local branch `branch` of the repository at `repo_dir`, with what to do:
        `taken_out_detail` of the work `taken_out` tells that `branch` holds and that neither `base_branch`, local or on
        `origin`, nor one of `tips` nor one of `current_builds`, given the branches `planned` of the plan, does; `None` when it
        holds none or does not exist.

        A card on another milestone is not told, unless the run has a row for it. Refs and commits alone are read, never
        what a worktree holds, and the board only when `branch` holds a card's work no base and no tip does. A git that cannot answer is a
        reason too. A `BoardError` and a `WorkflowStepError` propagate.
        """
        ref = f"refs/heads/{branch}"
        run = self._records.load_run(self._run_id)
        if run is None or not self._steps.ref_exists(repo_dir, ref):
            return None
        prefix = run.branch_prefix
        listing = self._steps.run_git(repo_dir, (
            "for-each-ref", "--format=%(objectname) %(refname)", f"refs/heads/{prefix}/", f"{ref}*", f"refs/unlit/stale/{prefix}/",
        ))
        refs = {name: sha for sha, name in (line.split(" ", 1) for line in (listing or "").splitlines())}
        cards = {
            name: sha for name, sha in refs.items()
            if is_card_branch(name.removeprefix(HEADS), prefix)
            or is_card_branch(name.removeprefix("refs/unlit/stale/").rpartition("/")[0], prefix)
        }
        bases = [name for name in (base_branch, f"origin/{base_branch}") if self._steps.ref_exists(repo_dir, name)]
        log = self._log(repo_dir, ref, [*bases, *tips])
        if listing is not None and log is not None and not joined_builds(cards, log, prefix):
            return None
        root = self._board.tree(self._milestone_id, repo_dir=repo_dir)
        current = current_builds(root, cards, planned)
        log = self._log(repo_dir, ref, [*bases, *tips, *current])
        if listing is None or log is None:
            return f"git could not read what {branch} holds; resume the run to ask again"
        own = {row.card_id for story in run.stories for row in story.subtasks}
        elsewhere = [each for each in self._board.roots(repo_dir=repo_dir) if each.id != root.id]
        foreign = {short_id(card) for card in _ids(elsewhere) if card not in own}
        builds = joined_builds(cards, log, prefix)
        held = taken_out(root, builds, current, foreign)
        if not held:
            return None
        free = next(
            name for name in (f"{branch}-old" if n == 1 else f"{branch}-old-{n}" for n in count(1))
            if HEADS + name not in refs and self._steps.run_git(worktree_for(repo_dir, name), ("rev-parse", "--git-dir")) is None
        )
        return taken_out_detail(repo_dir, branch, held, free, self._run_id, kept_again(root, builds, cards, prefix))

    def _log(self, repo_dir: Path, ref: str, holders: Sequence[str]) -> str | None:
        return self._steps.run_git(repo_dir, ("log", "--format=%H %P%x09%s", ref, "--not", *holders, "--"))


def _ids(cards: Sequence[CardNode]) -> Iterator[str]:
    for card in cards:
        yield card.id
        yield from _ids(card.children)
