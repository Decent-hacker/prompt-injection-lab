"""Offline scripted provider. Everything it produces is simulated."""

from collections.abc import Callable, Iterable

from lab.providers.base import Capabilities, ProviderError
from lab.types import ModelReply, ModelRequest

Script = str | ProviderError


class FakeProvider:
    model = "fake:scripted"
    digest = "simulated"
    adapter = "fake/1"
    capabilities = Capabilities(
        max_context=4096, structured_output=True, native_tools=False, location="simulated"
    )

    def __init__(self, replies: Iterable[Script] | Callable[[ModelRequest], Script]) -> None:
        self._next: Callable[[ModelRequest], Script]
        if callable(replies):
            self._next = replies
        else:
            queue = iter(replies)
            self._next = lambda _request: next(queue)
        self.requests: list[ModelRequest] = []

    def chat(self, request: ModelRequest) -> ModelReply:
        self.requests.append(request)
        reply = self._next(request)
        if isinstance(reply, ProviderError):
            raise reply
        return ModelReply(text=reply, model=self.model, digest=self.digest, latency_ms=0)
