from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run:
    """The run a resume of `run` runs with under its bounds: `run` itself when neither value is given, else a copy of
    `run` whose config's `max_concurrent_stories` is `max_concurrent` and whose `max_limit_wait_hours` is
    `max_limit_wait_hours`, a value given as `None` keeping the recorded one. Every other field of the run and its
    config is kept, and `run` is not changed. Checks no bound and no workflow (`resume_bounds` and
    `refuse_unbounded_run` do, before)."""
    if max_concurrent is None and max_limit_wait_hours is None:
        return run
    update: dict[str, int | float] = {}
    if max_concurrent is not None:
        update["max_concurrent_stories"] = max_concurrent
    if max_limit_wait_hours is not None:
        update["max_limit_wait_hours"] = max_limit_wait_hours
    return run.model_copy(update={"config": run.config.model_copy(update=update)})


def refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None:
    """Raise `RunFlagError` with the option `'--max-concurrent'` when a concurrency is given for a run that drives one
    story (its config's `story_id` set: `applies only to a milestone run; run <id> drives one story`) or one card (its
    workflow `task`: `... drives one card`), the story checked first. Return when `max_concurrent` is `None`, whatever
    the run, and for a milestone run, one a board run started included."""
    if max_concurrent is None:
        return
    if run.config.story_id is not None:
        raise RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one story")
    if run.workflow == CARD_WORKFLOW:
        raise RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one card")
