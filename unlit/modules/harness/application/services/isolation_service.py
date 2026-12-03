from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.application.ports.probe_runner import ProbeRunner
from unlit.modules.harness.domain.errors import IsolationUnavailableError, ProbeTimedOutError
from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation


class IsolationService:
    def __init__(self, runner: ProbeRunner) -> None:
        self._runner = runner
        self._answers: dict[str, str | None] = {}

    def probe(self, mode: str) -> str | None:
        """`None` when this host can start `mode` (`bwrap` or `unshare`), else a one-line reason that starts with the
        probe's argv (`<prefix> true`), so an operator can rerun it by hand.

        A mode other than `bwrap` or `unshare` raises `ValueError` and runs nothing. The probe runs at most once per
        mode on this instance: the first answer, a failure included, is returned again without running anything. A
        runner error other than `OSError` propagates and nothing is remembered.
        """
        if mode not in ("bwrap", "unshare"):
            raise ValueError(f"only bwrap and unshare can be probed, not {mode!r}")
        if mode in self._answers:
            return self._answers[mode]
        argv = wrap_argv(mode, ["true"])
        shown = " ".join(argv)
        try:
            exit_code = self._runner.run(argv)
            reason = None if exit_code == 0 else f"{shown} exited {exit_code}"
        except ProbeTimedOutError as error:
            reason = f"{shown} timed out after {error.seconds:g}s"
        except OSError as error:
            reason = f"{shown} could not start: {error}"
        self._answers[mode] = reason
        return reason

    def resolve(self, requested: str) -> Isolation:
        """The launcher mode a request gives on this host, and the warning to show.

        `none` is `direct` and probes nothing. `bwrap` or `unshare` probes only itself and never falls back: when it
        cannot start, `IsolationUnavailableError(requested, reason)`. `auto` takes `bwrap`, else `unshare` (no warning),
        else `direct` with `ISOLATION_NONE_WARNING`, probing `unshare` only when `bwrap` cannot start. Any other request
        raises `ValueError` and probes nothing.
        """
        if requested == "none":
            return Isolation("direct", None)
        if requested == "bwrap" or requested == "unshare":
            reason = self.probe(requested)
            if reason is not None:
                raise IsolationUnavailableError(requested, reason)
            return Isolation(requested, None)
        if requested == "auto":
            if self.probe("bwrap") is None:
                return Isolation("bwrap", None)
            if self.probe("unshare") is None:
                return Isolation("unshare", None)
            return Isolation("direct", ISOLATION_NONE_WARNING)
        raise ValueError(f"isolation must be auto, bwrap, unshare or none, got {requested!r}")
