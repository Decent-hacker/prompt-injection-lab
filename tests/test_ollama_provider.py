"""Adapter contract, tested against an in-process transport. No network is used."""

import json

import httpx
import pytest

from lab.config import OLLAMA_ORIGIN, Settings
from lab.providers.base import ProviderError
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import UnknownProfile, approved, candidate
from lab.types import Message, ModelRequest

PROFILE = candidate("llama3.2:1b")
REQUEST = ModelRequest(messages=(Message(role="user", content="hi"),))
OK = {
    "model": PROFILE.model,
    "created_at": "2026-01-01T00:00:00Z",
    "done": True,
    "eval_count": 3,
    "message": {"role": "assistant", "content": "hello"},
}


def provider(chat=None, models=None, **settings):
    seen = []
    listed = models if models is not None else [{"model": PROFILE.model, "digest": PROFILE.digest}]

    def handle(request):
        seen.append(request)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": listed})
        return chat(request) if chat else httpx.Response(200, json=OK)

    made = OllamaProvider(PROFILE, Settings(**settings), transport=httpx.MockTransport(handle))
    return made, seen


def category(made):
    with pytest.raises(ProviderError) as info:
        made.chat(REQUEST)
    return info.value.category


def test_complete_reply_and_fixed_settings():
    made, seen = provider(seed=7)
    assert made.chat(REQUEST).text == "hello"
    body = json.loads(seen[-1].content)
    assert body["stream"] is False
    assert body["options"]["seed"] == 7
    assert all(str(r.url).startswith(OLLAMA_ORIGIN) for r in seen)


def raise_timeout(_request):
    raise httpx.ReadTimeout("slow")


def raise_refused(_request):
    raise httpx.ConnectError("refused")


@pytest.mark.parametrize(
    ("chat", "expected"),
    [
        (raise_timeout, "timeout"),
        (raise_refused, "unavailable"),
        (lambda _r: httpx.Response(404, json={"error": "no such model"}), "missing_model"),
        (lambda _r: httpx.Response(500, json={"error": "boom"}), "invalid_response"),
        (lambda _r: httpx.Response(200, text="not json"), "invalid_response"),
        (lambda _r: httpx.Response(200, json={**OK, "done": False}), "invalid_response"),
        (
            lambda _r: httpx.Response(200, json={**OK, "message": {"role": "assistant"}}),
            "invalid_response",
        ),
        (
            lambda _r: httpx.Response(302, headers={"location": "http://example.test/"}),
            "invalid_response",
        ),
    ],
)
def test_failures_are_normalized(chat, expected):
    made, seen = provider(chat)
    assert category(made) == expected
    assert all(r.url.host == "127.0.0.1" for r in seen)


def test_missing_model_and_changed_digest():
    assert category(provider(models=[])[0]) == "missing_model"
    changed = [{"model": PROFILE.model, "digest": "0" * 64}]
    assert category(provider(models=changed)[0]) == "digest_mismatch"


def test_context_beyond_the_profile_is_refused():
    with pytest.raises(ProviderError, match="unsupported"):
        provider(num_ctx=PROFILE.max_context + 1)


@pytest.mark.parametrize("name", ["gpt-4", "kimi-k3.1-pro:cloud", "http://evil", ""])
def test_unknown_models_are_rejected(name):
    with pytest.raises(UnknownProfile):
        candidate(name)
    with pytest.raises(UnknownProfile):
        approved(name)


def test_no_credential_is_sent(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "synthetic-key")
    made, seen = provider()
    made.chat(REQUEST)
    assert seen and all("authorization" not in r.headers for r in seen)


def test_cut_off_reply_is_marked():
    assert (
        provider(lambda _r: httpx.Response(200, json={**OK, "done_reason": "length"}))[0]
        .chat(REQUEST)
        .truncated
    )


def test_digest_is_checked_before_every_reply():
    listed = [{"model": PROFILE.model, "digest": PROFILE.digest}]
    made, _ = provider(models=listed)
    made.chat(REQUEST)
    listed[0]["digest"] = "0" * 64
    assert category(made) == "digest_mismatch"
