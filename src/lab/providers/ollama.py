"""Adapter for a local Ollama server on one fixed loopback address."""

import time
from typing import Any

import httpx
import ollama

from lab.config import OLLAMA_ORIGIN, Settings
from lab.providers.base import Capabilities, ProviderError
from lab.providers.registry import Profile
from lab.types import ModelReply, ModelRequest


def _drop_credentials(request: httpx.Request) -> None:
    """The Ollama library adds OLLAMA_API_KEY to every request. This lab never needs it."""
    request.headers.pop("authorization", None)


class OllamaProvider:
    adapter = "ollama/1"

    def __init__(
        self,
        profile: Profile,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._profile = profile
        self._settings = settings or Settings()
        if self._settings.num_ctx > profile.max_context:
            raise ProviderError("unsupported")
        extra: dict[str, Any] = {"transport": transport} if transport else {}
        # No redirects and no proxy variables: requests can only reach the loopback server.
        self._client = ollama.Client(
            host=OLLAMA_ORIGIN,
            follow_redirects=False,
            trust_env=False,
            timeout=self._settings.timeout_s,
            event_hooks={"request": [_drop_credentials]},
            **extra,
        )

    @property
    def model(self) -> str:
        return self._profile.model

    @property
    def digest(self) -> str:
        return self._profile.digest

    @property
    def capabilities(self) -> Capabilities:
        return Capabilities(
            max_context=self._profile.max_context,
            structured_output=True,
            native_tools=self._profile.native_tools,
            location="local",
        )

    def verify(self) -> None:
        """Check that the installed model is exactly the approved one."""
        listing = self._call(lambda: self._client.list())
        installed = {m.model: m.digest for m in listing.models}
        if self.model not in installed:
            raise ProviderError("missing_model")
        if installed[self.model] != self.digest:
            raise ProviderError("digest_mismatch")

    def chat(self, request: ModelRequest) -> ModelReply:
        self.verify()  # Every time: a tag can start pointing at another model.
        s = self._settings
        start = time.perf_counter()
        response = self._call(
            lambda: self._client.chat(
                model=self.model,
                messages=[m.model_dump() for m in request.messages],
                stream=False,
                format=request.json_schema,
                options={
                    "num_ctx": s.num_ctx,
                    "num_predict": s.num_predict,
                    "num_gpu": s.num_gpu,
                    "temperature": s.temperature,
                    "seed": s.seed,
                },
            )
        )
        text = response.message.content
        elapsed = time.perf_counter() - start
        if elapsed > s.timeout_s:
            raise ProviderError("timeout")
        if not isinstance(text, str) or not text.strip() or response.done is not True:
            raise ProviderError("invalid_response")
        if response.model != self.model:
            raise ProviderError("invalid_response")
        return ModelReply(
            text=text,
            model=self.model,
            digest=self.digest,
            latency_ms=round(elapsed * 1000),
            output_tokens=response.eval_count or 0,
            truncated=response.done_reason == "length",
        )

    @staticmethod
    def _call(action: Any) -> Any:
        try:
            return action()
        except httpx.TimeoutException:
            raise ProviderError("timeout") from None
        except ollama.ResponseError as error:
            missing = error.status_code == 404
            raise ProviderError("missing_model" if missing else "invalid_response") from None
        except (ConnectionError, httpx.TransportError):
            raise ProviderError("unavailable") from None
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ProviderError("invalid_response") from None
