from pathlib import Path


class ProfileInvalid(Exception):
    def __init__(self, problems: tuple) -> None:
        super().__init__(problems)
        self.problems = problems


class ProfileUnreadable(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProfileUnwritable(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProfileExists(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(path)
        self.path = path


class UnknownKey(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name


class PromptUnreadable(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
