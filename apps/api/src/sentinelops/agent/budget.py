from dataclasses import dataclass


class AgentBudgetExceeded(RuntimeError):
    pass


@dataclass(slots=True)
class AgentBudget:
    max_steps: int
    max_tokens: int
    steps: int = 0
    tokens: int = 0

    def record(self, *, input_tokens: int = 0, output_tokens: int = 0) -> None:
        self.steps += 1
        self.tokens += input_tokens + output_tokens
        if self.steps > self.max_steps:
            raise AgentBudgetExceeded(f"agent step budget exceeded: {self.steps}/{self.max_steps}")
        if self.tokens > self.max_tokens:
            raise AgentBudgetExceeded(
                f"agent token budget exceeded: {self.tokens}/{self.max_tokens}"
            )
