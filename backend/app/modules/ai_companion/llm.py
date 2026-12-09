"""LLM provider abstraction.

- AnthropicProvider: production provider (Claude). Requires ANTHROPIC_API_KEY.
- MockProvider: DEVELOPMENT/TEST ONLY. Deterministic, clearly labelled replies so the app can
  be exercised without credentials. Refused in production by config validation.
"""
from dataclasses import dataclass
import logging

from app.core.config import get_settings

log = logging.getLogger(__name__)


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    provider: str
    model: str
    refused: bool = False


class LLMUnavailable(Exception):
    pass


class AnthropicProvider:
    name = "anthropic"

    def __init__(self) -> None:
        import anthropic

        s = get_settings()
        if not s.anthropic_api_key:
            raise LLMUnavailable("ANTHROPIC_API_KEY is not set")
        self._anthropic = anthropic
        self.client = anthropic.Anthropic(api_key=s.anthropic_api_key, max_retries=2, timeout=120.0)
        self.model = s.anthropic_model
        self.effort = s.anthropic_effort
        self.max_tokens = s.llm_max_output_tokens

    def complete(self, system: str, messages: list[dict]) -> LLMResult:
        a = self._anthropic
        try:
            with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=messages,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream:
                msg = stream.get_final_message()
        except a.RateLimitError as e:
            raise LLMUnavailable("The AI service is busy. Please try again shortly.") from e
        except a.APIStatusError as e:
            log.warning("llm status error", extra={"extra_fields": {"status": e.status_code}})
            raise LLMUnavailable("The AI service returned an error.") from e
        except a.APIConnectionError as e:
            raise LLMUnavailable("Couldn't reach the AI service.") from e
        if msg.stop_reason == "refusal":
            return LLMResult("", msg.usage.input_tokens, msg.usage.output_tokens, self.name, self.model, refused=True)
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        return LLMResult(text, msg.usage.input_tokens, msg.usage.output_tokens, self.name, self.model)


class MockProvider:
    """Development-only stand-in. Replies are labelled so nobody mistakes them for real AI output."""
    name = "development-mock"
    model = "mock"

    def complete(self, system: str, messages: list[dict]) -> LLMResult:
        last = messages[-1]["content"] if messages else ""
        reference = ""
        if "<reference" in system:
            start = system.find('title="') + 7
            reference = system[start: system.find('"', start)]
        text = ("[Development mock reply — no AI provider configured] Thank you for sharing that. "
                "It sounds like this matters to you. What feels most important about it right now?")
        if reference:
            text += f" One approach that might be relevant is \"{reference}\"; you can find it in the library."
        return LLMResult(text, len(system) // 4 + len(last) // 4, len(text) // 4, self.name, self.model)


def get_provider():
    s = get_settings()
    if s.llm_provider == "disabled":
        raise LLMUnavailable("The AI companion is not enabled.")
    if s.llm_provider == "anthropic":
        return AnthropicProvider()
    if s.is_production:
        raise LLMUnavailable("Mock provider is not allowed in production.")
    return MockProvider()
