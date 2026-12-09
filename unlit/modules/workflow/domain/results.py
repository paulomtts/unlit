"""The models that validate an agent phase's result file, and the table of them by name."""

from pydantic import BaseModel, ConfigDict, Field


class _Result(BaseModel):
    """Every result model: unknown keys are refused and no value is coerced."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Verification(_Result):
    """What the explore phase reports about how the repository is verified."""

    full_suite: list[str] = Field(serialization_alias="fullSuite")
    typecheck: str = Field(
        description=(
            "The repo's typecheck command, exactly as you would type it, or an empty "
            "string when it has none. Never prose such as 'none' or 'n/a'."
        )
    )
    lint: list[str] = Field(
        description=(
            "The repo's lint commands, each exactly as you would type it, or an empty "
            "list when it has none."
        )
    )


class ExploreResult(_Result):
    """The explore phase's result file."""

    refused: bool
    reason: str | None
    summary: str
    verification: Verification


class CriticResult(_Result):
    """The validate_spec and validate_plan phases' result file."""

    blockers: bool
    reason: str | None
    summary: str


class SpecResult(_Result):
    """The spec phase's result file: the path the agent says it wrote, and an optional note."""

    path: str
    note: str | None


class PlanResult(_Result):
    """The plan phase's result file."""

    path: str
    self_reviewed: bool
    note: str | None


class ImplementResult(_Result):
    """The implement phase's result file.

    plan_hash is any string; whether it is a well-formed plan hash is a gate's judgement, not this model's.
    """

    blocked: bool
    blocked_reason: str | None
    resumed: bool
    plan_hash: str
    report: str


class ReviewResult(_Result):
    """The review phase's result file.

    Validation reads snake_case only; a dump with by_alias=True writes commit_count and tagged_count as commitCount and
    taggedCount.
    """

    findings: list[str]
    unresolved_blockers: list[str]
    fix_summary: str
    porcelain: str
    commit_count: int = Field(serialization_alias="commitCount")
    tagged_count: int = Field(serialization_alias="taggedCount")
    plan_hash: str


class ResolveResult(_Result):
    """The resolve phase's result file.

    resolved is the agent's claim; whether the merge completed is judged from the repository.
    """

    resolved: bool
    summary: str


class FixResult(_Result):
    """The fix phase's result file.

    fixed is the agent's claim; whether the check passes is judged by running the check again.
    """

    fixed: bool
    summary: str


class StepResult(_Result):
    """An own step's answer: whether the card may go on, and what must change."""

    ok: bool = Field(description="false when something must change before this card can go on; true otherwise")
    feedback: str = Field(description="what must change, written for whoever will change it; with ok true, "
                                      "advice or an empty string")
