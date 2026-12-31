class MachineConfigError(Exception):
    """The machine file cannot be used: `problems` holds each problem as `(key, message)`, never empty, in the order
    found; `key` is the dotted path of the key in the file, `""` for a problem of the whole file."""

    def __init__(self, problems: tuple[tuple[str, str], ...]) -> None:
        """Raises `ValueError` when `problems` is empty."""
        if not problems:
            raise ValueError("a machine config error needs at least one problem")
        super().__init__(problems)
        self.problems = problems

    def at(self, path: str) -> str:
        """The refusal text for the file at `path` from the first problem: `"<path>: <key>: <message>"`, or
        `"<path>: <message>"` when its key is empty."""
        key, message = self.problems[0]
        return f"{path}: {key}: {message}" if key else f"{path}: {message}"


class SlotLocksUnavailable(Exception):
    """The slot files cannot be locked: `text` is the text of the `OSError` that said so, and `str(error)` is `text`."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text


class SlotLineUnavailable(Exception):
    """The line's tickets cannot be taken: `text` is the text of the failure, and `str(error)` is `text`."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text
