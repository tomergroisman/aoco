class SolutionResult:
    def __init__(self, answer: str, is_test: bool, logs: str = "", display_answer: str | None = None):
        self.answer = answer
        self.is_test = is_test
        self.logs = logs
        self.display_answer = display_answer if display_answer is not None else answer
