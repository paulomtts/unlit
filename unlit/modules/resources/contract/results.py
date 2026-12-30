from dataclasses import dataclass


@dataclass(frozen=True)
class ResourcesShown:
    view: dict[str, object]


@dataclass(frozen=True)
class ResourcesRefused:
    kind: str
    message: str


ShowResourcesResult = ResourcesShown | ResourcesRefused


@dataclass(frozen=True)
class LimitChanged:
    """The limit of the class `kind` went from `old` to `new` for `reason`, judged on `inputs`; `old` is `None` for the
    first limit."""

    kind: str
    old: int | None
    new: int
    reason: str
    inputs: dict[str, object]


@dataclass(frozen=True)
class SlotGranted:
    """The step may start; `hold` is given back to `ReleaseSlot` when it ends, `0` meaning no slot was taken.
    `changes` are the limit changes seen by this claim."""

    hold: int
    changes: tuple[LimitChanged, ...] = ()


@dataclass(frozen=True)
class SlotWithheld:
    """The step must not start now and may ask again later: `running` steps of the class run against its `limit`
    (`-1` when they could not be counted), for `reason`: `"busy"`, `"limit"`, `"memory"`, `"project ceiling"` or
    `"line"`, ending in `"; line fault: <error>"` when the claim named a place and the line of its class has a fault.
    `changes` are the limit changes seen by this claim. `place` is the place to name at the next ask: the place the
    line gave or kept, the claim's own `place` unchanged on `"busy"`, `None` when the claim named none or the line
    gave it up."""

    limit: int
    running: int
    reason: str
    changes: tuple[LimitChanged, ...] = ()
    place: int | None = None


@dataclass(frozen=True)
class SlotRefused:
    """The claim cannot be decided; the step fails with `message`."""

    kind: str
    message: str


@dataclass(frozen=True)
class SlotReleased:
    """The hold is given back, or there was nothing to give back."""


@dataclass(frozen=True)
class SlotUnknown:
    """The hold was not given by this process, or is already released; nothing changed."""

    hold: int


@dataclass(frozen=True)
class LineLeft:
    """The place is given up, or there was none."""


ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused

ReleaseSlotResult = SlotReleased | SlotUnknown

LeaveLineResult = LineLeft
