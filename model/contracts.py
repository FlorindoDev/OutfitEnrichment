from typing import Any, Protocol

DecisionState = str | dict[str, Any] | list[Any]
DecisionQuestions = dict[str, dict[str, Any]]


class LLM(Protocol):
    model_name: str

    def generate(self, prompt: str) -> str:
        """Generate text from a prompt."""
        ...


class LDM(Protocol):
    model_name: str

    def decide(self, state: DecisionState, questions: DecisionQuestions) -> dict[str, Any]:
        """Answer named decision questions about a shared state."""
        ...
