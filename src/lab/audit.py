"""Redacted events. The schema has no field that could hold a message, reply or marker."""

import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal, Protocol

from pydantic import Field

from lab.types import Strict

Code = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")]
Ident = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")]


class Event(Strict):
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    mode: Literal["hardened", "training"]
    simulated: bool
    run_id: Ident
    case_id: Ident | None = None
    model: Ident
    digest: Ident
    detector_version: Ident
    decision: Code
    prefilter: tuple[Code, ...] = ()
    error: Code | None = None
    latency_ms: int = Field(ge=0)


class EventSink(Protocol):
    def write(self, event: Event) -> None: ...


class MemorySink:
    def __init__(self) -> None:
        self.events: list[Event] = []

    def write(self, event: Event) -> None:
        self.events.append(event)


class JsonlSink:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: Event) -> None:
        with self._lock, self._path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(event.model_dump_json() + "\n")
