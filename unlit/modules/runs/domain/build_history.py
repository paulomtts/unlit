from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Build:
    """One build of a card: the `name` of the branch it was made on and the commit `sha` it ended on."""

    name: str
    sha: str


@dataclass(frozen=True)
class BuildHistory:
    """The builds of the cards of one branch prefix and the commits no base holds, from one reading of git.

    `heads` maps the cards' branches to their commits, newest first. `stale` are the builds kept when a branch was cut
    again. `found` pairs a commit that tells of a build, a merge or the one that added a card's plan, with that build.
    `commits` maps each commit to its parents.
    """

    heads: Mapping[str, str]
    stale: tuple[Build, ...]
    found: tuple[tuple[str, Build], ...]
    commits: Mapping[str, tuple[str, ...]]

    def reach(self, shas: Iterable[str]) -> set[str]:
        """Those of `shas` and of their ancestors that no base holds."""
        found: set[str] = set()
        waiting = list(shas)
        while waiting:
            sha = waiting.pop()
            if sha in self.commits and sha not in found:
                found.add(sha)
                waiting.extend(self.commits[sha])
        return found

    def builds_in(self, held: set[str]) -> list[Build]:
        """Each build whose commit is in `held`, branches first, then stale ones, then those another commit in `held` tells of; a
        build that a later one of the same card in `held` stands on is left out, and so is a second name of one commit."""
        named = [Build(name, sha) for name, sha in self.heads.items()]
        told = [build for sha, build in self.found if sha in held]
        builds: dict[tuple[str, str], Build] = {}
        for build in (*named, *self.stale, *told):
            if build.sha in held:
                builds.setdefault((build.name[-8:], build.sha), build)
        return [
            build for (card, sha), build in builds.items()
            if not any(other != sha and each == card and sha in self.reach([other]) for each, other in builds)
        ]
