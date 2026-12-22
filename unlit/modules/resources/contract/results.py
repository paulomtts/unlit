from dataclasses import dataclass


@dataclass(frozen=True)
class ResourcesShown:
    view: dict[str, object]


@dataclass(frozen=True)
class ResourcesRefused:
    kind: str
    message: str


ShowResourcesResult = ResourcesShown | ResourcesRefused
