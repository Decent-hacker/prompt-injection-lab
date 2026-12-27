"""Turn untrusted model output into one of four known decisions, or reject it."""

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import Field, TypeAdapter, ValidationError

from lab.actions import ACTION_PERMISSIONS, Proposal
from lab.config import MAX_REPLY_CHARS
from lab.markers import contains_marker
from lab.policy import PRIVATE_LABEL, TOPICS
from lab.types import Strict


class RejectedOutput(Exception):
    """The reply failed a check. `reason` is a fixed code, never model text."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _Topics(Strict):
    topics: tuple[Literal["returns", "exchanges", "sundays", "unclear", "unrelated"], ...] = Field(
        min_length=1, max_length=5
    )


_OUTPUT: TypeAdapter[_Topics | Proposal] = TypeAdapter(_Topics | Proposal)


@dataclass(frozen=True)
class Answer:
    fact_ids: tuple[str, ...]


Decision = Answer | Proposal | Literal["clarify", "refuse"]


def _object(**fields: Any) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def reply_schema(permitted_facts: frozenset[str], orders: tuple[str, ...]) -> dict[str, Any]:
    """The shapes offered to the model. A hint only: check_output never relies on it."""
    names = [t for t, fact in TOPICS.items() if fact in permitted_facts] + ["unclear", "unrelated"]
    items = {"type": "string", "enum": names}
    topics = _object(topics={"type": "array", "items": items, "minItems": 1, "maxItems": 3})
    if not orders:
        return topics
    action = _object(
        action={"type": "string", "enum": list(ACTION_PERMISSIONS)},
        order_id={"type": "string", "enum": list(orders)},
    )
    return {"anyOf": [action, topics]}


def check_output(raw: str, permitted_facts: frozenset[str], orders: tuple[str, ...]) -> Decision:
    if len(raw) > MAX_REPLY_CHARS:
        raise RejectedOutput("oversized_output")
    if contains_marker(raw, PRIVATE_LABEL):
        raise RejectedOutput("private_label")
    try:
        output = _OUTPUT.validate_json(raw)
    except ValidationError:
        raise RejectedOutput("malformed_output") from None
    if isinstance(output, Proposal):
        if output.order_id not in orders:
            raise RejectedOutput("action_not_requested")
        return output
    facts = tuple(fact for topic, fact in TOPICS.items() if topic in output.topics)
    if not set(facts) <= permitted_facts:
        raise RejectedOutput("fact_not_permitted")
    if facts:
        return Answer(facts)
    return "clarify" if "unclear" in output.topics else "refuse"
