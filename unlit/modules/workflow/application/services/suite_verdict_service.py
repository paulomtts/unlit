from pathlib import Path

from unlit.modules.workflow.application.logic.gates import verification_gate, verification_passed_gate
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.contract import SuiteFailed, SuiteMissing, SuiteVerified
from unlit.modules.workflow.domain.slots import Seat


class SuiteVerdictService:
    """Judges a verification suite in a worktree, running it only while it holds one governor slot of class `gate`."""

    def __init__(self, verify: VerifyService, slots: SlotWaitService, project_caps: ProjectCaps) -> None:
        self._verify = verify
        self._slots = slots
        self._project_caps = project_caps

    def judge(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool, stop: StopCheck | None = None
    ) -> SuiteVerified | SuiteMissing | SuiteFailed:
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs and
        with no slot claimed and no profile read: `SuiteMissing` with the gate's detail unless
        `allow_no_verification`, else `SuiteVerified`. Otherwise the suite runs only while one `gate` slot is held,
        this process holding at most the `gates_max` of the profile of `worktree` (no project ceiling when it sets
        none or cannot be read; the profile is read once per worktree and process): while the slots are full it
        claims again every `SLOT_POLL` seconds, recording nothing for the wait and asking `stop` before each sleep:
        once a stop was requested, `SlotWaitInterrupted` is raised with nothing run or slept and no slot held
        (`stop=None` is never asked); the slot is given back when the suite ends, by an error too, before the verdict
        is computed. While it waits, the suite stands in the same line of `gate` slots as every step: one place from
        its first refusal, given up when the wait ends. The commands run in `worktree` in order, stopping at the first
        that fails: `SuiteVerified` when all pass, else `SuiteFailed` with the suite's detail. A `worktree` that is not
        an existing absolute folder, or malformed commands, raise `ValueError` before any command runs; a command that
        cannot start raises `VerifyError`. A claim the governor cannot decide raises `SlotsRefused`, with nothing run and
        no slot held.
        """
        missing = verification_gate(list(commands), bool(allow_no_verification), True)
        if missing is not None:
            return SuiteMissing(missing["detail"])
        if not commands:
            return SuiteVerified()
        caps, _ = self._project_caps.caps(worktree)
        with self._slots.holding(
            "gate",
            Seat(phase=None, card_id=None, story_id=None),
            ceiling=caps.gates_max,
            stop=stop,
            waiting=lambda detail: None,
        ):
            suite = self._verify.run_suite(list(commands), worktree)
        verdict = verification_passed_gate(suite)
        if verdict is None:
            return SuiteVerified()
        return SuiteFailed(verdict["detail"])
