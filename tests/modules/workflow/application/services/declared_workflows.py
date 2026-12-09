"""A `DeclaredWorkflowsService` built over fakes, with the services it holds; the role files it reads, holding one valid
bundle per role of both workflows unless told otherwise; and the binding of a gate's arguments by parameter name."""

import inspect
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.fakes.fake_role_files import FakeRoleFiles
from tests.fakes.fake_scratch import FakeScratch
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

ROLES = ("coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic")
POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
NOW = datetime(2026, 12, 3, tzinfo=UTC)


def bundle(role: str) -> RoleBundle:
    """A valid bundle of the role `role`."""
    return RoleBundle(name=role, system=f"Standing instructions for the {role} role.\n", policy=POLICY)


def role_files(**held: RoleBundle | RoleBundleError | None) -> FakeRoleFiles:
    """`FakeRoleFiles` holding `bundle(role)` for every role of `ROLES`; a keyword holds its value for that role
    instead, and `None` leaves the role out."""
    entries: dict[str, RoleBundle | RoleBundleError | None] = {role: bundle(role) for role in ROLES} | held
    return FakeRoleFiles({role: entry for role, entry in entries.items() if entry is not None})


class CountingRoleFiles(FakeRoleFiles):
    """`role_files()`, recording in `loaded` every role name `load` was asked for, in order, and in `listed` how many
    times `names` was asked."""

    def __init__(self) -> None:
        super().__init__(role_files().bundles)
        self.loaded: list[str] = []
        self.listed = 0

    def names(self) -> list[str]:
        self.listed += 1
        return super().names()

    def load(self, name: str) -> RoleBundle:
        self.loaded.append(name)
        return super().load(name)


class UnreadableRoleFiles:
    """Role files whose every `load` raises `PermissionError` naming the role as its `filename`."""

    def names(self) -> list[str]:
        return list(ROLES)

    def load(self, name: str) -> RoleBundle:
        raise PermissionError(13, "Permission denied", name)


@dataclass(frozen=True)
class Declared:
    """The service, and the very service instances whose bound methods its workflows hold."""

    service: DeclaredWorkflowsService
    worktree: WorktreeService
    plan_check: PlanCheckService
    docs_commit: DocsCommitService
    rollup: RollupService
    verify: VerifyService
    merge_gate: MergeGateService
    checks: CheckService


def declared(roles: RoleFiles | None = None) -> Declared:
    """A `DeclaredWorkflowsService` over fresh fakes, reading `roles`, else `role_files()`."""
    git = FakeGitPort()
    files = FakeFiles()
    lock = FakeRepositoryLock()
    worktree = WorktreeService(git, files, lock, StaleBaseService(git, lock))
    plan_check = PlanCheckService(files)
    docs_commit = DocsCommitService(git, files, DocsBackfillService(git, FakeScratch(), FakeClock(NOW)))
    rollup = RollupService(FakeBoardPort())
    verify = VerifyService(FakeCommandRunner(), FakeSuiteLogs())
    merge_gate = MergeGateService(git, files)
    checks = CheckService(FakeCommandRunner(), FakeSuiteLogs(), files, git)
    service = DeclaredWorkflowsService(
        worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks, role_files() if roles is None else roles
    )
    return Declared(service, worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks)


def bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]:
    """The keyword arguments `gate` takes from `values`, by parameter name: a parameter with no default must be a key of
    `values` (`KeyError` otherwise); one with a default is taken only when it is."""
    parameters = inspect.signature(gate).parameters.values()
    return {p.name: values[p.name] for p in parameters if p.name in values or p.default is inspect.Parameter.empty}
