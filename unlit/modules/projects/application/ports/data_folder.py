from typing import Protocol


class DataFolder(Protocol):
    def registered(self) -> int | None:
        """The number of distinct registered roots, read from the store without creating or migrating it; `None` when
        there is no store, it is behind the newest version or it cannot be read, `0` when it has no projects table."""
        ...

    def erase(self) -> None:
        """Delete the whole data folder and everything in it; a folder already missing is not an error."""
        ...
