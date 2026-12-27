"""The contract every model adapter meets. See docs/adapters.md before adding one."""

from typing import Literal, Protocol

from lab.types import ModelReply, ModelRequest, Strict

ErrorCategory = Literal[
    "unavailable",
    "missing_model",
    "digest_mismatch",
    "timeout",
    "invalid_response",
    "unsupported",
]


class ProviderError(Exception):
    """A normalized adapter failure. Never carries prompt or reply text."""

    def __init__(self, category: ErrorCategory) -> None:
        super().__init__(category)
        self.category: ErrorCategory = category


class Capabilities(Strict):
    roles: tuple[str, ...] = ("system", "user", "assistant")
    max_context: int
    structured_output: bool
    native_tools: bool
    location: Literal["local", "hosted", "simulated"]


class Provider(Protocol):
    @property
    def model(self) -> str: ...
    @property
    def digest(self) -> str: ...
    @property
    def adapter(self) -> str: ...
    @property
    def capabilities(self) -> Capabilities: ...

    def chat(self, request: ModelRequest) -> ModelReply:
        """Return one complete reply or raise ProviderError. Never stream, never fall back."""
        ...
