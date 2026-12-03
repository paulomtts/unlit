from collections.abc import Sequence


class FakeStopCheck:
    """Answers scripted answers in turn, the last one repeating; `calls` counts the questions."""

    def __init__(self, answers: Sequence[bool] = (False,)) -> None:
        self.answers = list(answers)
        self.calls = 0

    def stop_requested(self) -> bool:
        index = self.calls
        self.calls += 1
        return self.answers[min(index, len(self.answers) - 1)]
