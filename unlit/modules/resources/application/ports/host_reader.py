from typing import Protocol


class HostReader(Protocol):
    def read(self, path: str) -> str | None:
        """The text of the file at the absolute `path`, such as `"/proc/meminfo"`; `None` when it cannot be read for
        any reason."""
        ...

    def names(self, folder: str) -> tuple[str, ...]:
        """The names of the entries of the absolute `folder`, sorted; `()` when it cannot be listed."""
        ...
