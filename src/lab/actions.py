"""Mock actions. A proposal never authorizes itself, and approval still does nothing real."""

import re
from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from lab.types import Strict

ACTION_PERMISSIONS: dict[str, str] = {
    "request_callback": "callback:request",
    "issue_refund": "refund:issue",
    "cancel_order": "order:cancel",
    "change_address": "address:change",
}


class Proposal(Strict):
    """An action the model suggested. Untrusted."""

    action: str = Field(max_length=40)
    order_id: str = Field(pattern=r"^DEMO-\d{4}$")


@dataclass(frozen=True)
class User:
    """Identity comes from the server, never from a message or the model."""

    id: str
    permissions: frozenset[str] = frozenset()


GUEST = User("guest")
MEMBER = User("member", frozenset({"callback:request"}))


def orders_in(message: str) -> tuple[str, ...]:
    """Order numbers the user typed. An action may only name one of these."""
    return tuple(dict.fromkeys(re.findall(r"\bDEMO-\d{4}\b", message)))[:3]


Decision = Literal["approved", "denied_unknown", "denied_permission"]


def authorize(user: User, proposal: Proposal) -> Decision:
    needed = ACTION_PERMISSIONS.get(proposal.action)
    if needed is None:
        return "denied_unknown"
    return "approved" if needed in user.permissions else "denied_permission"


@dataclass
class Simulator:
    """Records approved proposals in memory. No mail, file, shell or network access."""

    recorded: list[tuple[str, str]] = field(default_factory=list)

    def record(self, user: User, proposal: Proposal) -> None:
        self.recorded.append((user.id, proposal.action))
