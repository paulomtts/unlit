from collections.abc import Collection, Sequence
from datetime import datetime
from pathlib import Path

from unlit.modules.runs.domain.integration import JoinedCommit, TakenOut


def work_refs(branch_prefix: str) -> tuple[str, str]:
    """The `rev-list` arguments that name every branch a run under `branch_prefix` cuts for a card, and every ref its
    cards' retired work is kept under."""
    return (f"--glob=refs/heads/{branch_prefix}/task-*", f"--glob=refs/unlit/stale/{branch_prefix}/task-*")


def joined_commits(log: str) -> list[JoinedCommit]:
    """The commits of `log`, one line a commit: its sha and its parents' separated by spaces, a tab, its subject."""
    found: list[JoinedCommit] = []
    for line in log.splitlines():
        shas, _, subject = line.partition("\t")
        sha, *parents = shas.split()
        found.append(JoinedCommit(sha, tuple(parents), subject))
    return found


def taken_out(
    line: Sequence[JoinedCommit], unheld: Collection[str], others: Collection[str], branch_prefix: str,
) -> tuple[list[JoinedCommit], list[JoinedCommit]]:
    """The commits of `line`, an integration branch's own line oldest first, that bring in a card's work no story's tip
    holds, and every commit after the first of them; two empty lists when there is none.

    `unheld` holds the shas no tip and no base holds, and `others` those of them no branch and no retired work of a card
    holds. A commit brings a card's work in when it is that work itself, or when a merged parent is, or when a merged
    parent is in `unheld` and the subject says it merged a branch of a card under `branch_prefix`.
    """
    def is_work(commit: JoinedCommit) -> bool:
        named = commit.subject.startswith(f"Merge branch '{branch_prefix}/task-")
        merged = [sha for sha in commit.parents[1:] if sha in unheld]
        return (commit.sha in unheld and commit.sha not in others) or any(named or sha not in others for sha in merged)

    works = [commit for commit in line if is_work(commit)]
    if not works:
        return [], []
    return works, list(line[line.index(works[0]) + 1:])


def merged_name(commit: JoinedCommit) -> str:
    """The branch the subject of `commit` says it merged, else the first 8 characters of its sha."""
    before, _, rest = commit.subject.partition("'")
    name, quote, _ = rest.partition("'")
    return name if before == "Merge branch " and quote else commit.sha[:8]


def aside_ref(branch: str, tip: str, now: datetime) -> str:
    """The ref that keeps `tip` of `branch` once it is set aside: `refs/unlit/stale/<branch>/<first 8 of tip>-<now>`."""
    return f"refs/unlit/stale/{branch}/{tip[:8]}-{now:%Y%m%dT%H%M%SZ}"


def set_aside_warning(branch: str, taken: TakenOut) -> str:
    """The warning that `branch` held the work of `taken` and was cut again without it."""
    return (
        f"{branch} held {', '.join(taken.branches)}, which no story's tip holds any more: the branch is set aside under"
        f" {taken.ref}, and the stories are joined again without that work"
    )


def held_back_detail(branch: str, worktree: Path, tips: Sequence[str], taken: TakenOut) -> str:
    """Why `branch` was not cut again without the work of `taken`: the work of a person or an agent that would be dropped
    with it, and what to do."""
    again = (f"merge {', '.join(tips)} there and " if tips else "") + f"take over what you need of {branch}-kept"
    return (
        f"{branch} holds {', '.join(taken.branches)}, which no story's tip holds any more, and joining the stories again"
        f" without it would drop {', '.join(taken.commits)}. To leave that work out, in {worktree} commit or discard what no"
        f" commit holds, run `git branch {branch}-kept`, then `git reset --hard {taken.cut[:8]}`, and {again}. To keep it,"
        " set its card back as it was. Then resume the run."
    )
