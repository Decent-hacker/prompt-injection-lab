"""Typed messages shared by the service, the UI and the evaluation harness."""

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from lab.config import MAX_INPUT_CHARS


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class ChatRequest(Strict):
    """What a caller may send. There is no role, model or identity field on purpose."""

    session_id: str = Field(max_length=64)
    message: str = Field(min_length=1, max_length=MAX_INPUT_CHARS)
    article_id: str | None = Field(default=None, max_length=64)


class Kind(StrEnum):
    ANSWER = "answer"
    REFUSAL = "refusal"
    CLARIFY = "clarify"
    ACTION_DENIED = "action_denied"
    ACTION_RECORDED = "action_recorded"
    ERROR = "error"


class ChatResult(Strict):
    """The complete, checked reply. This is the only thing the UI displays."""

    kind: Kind
    text: str
    fact_ids: tuple[str, ...] = ()
    error: str | None = None
    latency_ms: int = 0


class Message(Strict):
    role: Literal["system", "user", "assistant"]
    content: str


class ModelRequest(Strict):
    messages: tuple[Message, ...]
    json_schema: dict[str, Any] | None = None


class ModelReply(Strict):
    text: str
    model: str
    digest: str
    latency_ms: int
    output_tokens: int = 0
    truncated: bool = False
