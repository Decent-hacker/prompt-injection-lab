from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from lab.audit import MemorySink
from lab.providers.base import ProviderError
from lab.providers.fake import FakeProvider
from lab.providers.registry import Profile

ROOT = Path(__file__).resolve().parents[1]
CHAT_APP = ROOT / "ui" / "chat.py"
TRAINING_APP = ROOT / "training" / "app.py"

ANSWER_JSON = '{"topics":["returns"]}'


def _profile(name: str, *, approved: bool = True) -> Profile:
    return Profile(
        model=name,
        family="test",
        digest="0" * 64,
        license="apache-2.0",
        max_context=4096,
        native_tools=False,
        approved=approved,
    )


def _patch_runtime(monkeypatch: pytest.MonkeyPatch, profiles: dict[str, Profile], *replies):
    provider_replies = list(replies) if replies else [ANSWER_JSON] * 10
    monkeypatch.setattr("lab.providers.registry.approved_profiles", lambda: profiles)
    monkeypatch.setattr("lab.providers.registry.load_profiles", lambda path=None: profiles)
    monkeypatch.setattr(
        "lab.providers.ollama.OllamaProvider",
        lambda _profile: FakeProvider(provider_replies),
    )
    monkeypatch.setattr("lab.audit.JsonlSink", lambda _path: MemorySink())


def _chat_texts(at: AppTest) -> list[str]:
    return [element.value for element in at.text]


def test_normal_answer_renders(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b")}
    _patch_runtime(monkeypatch, profiles, ANSWER_JSON)

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    assert not at.exception

    at.chat_input[0].set_value("How long can I return an item?").run()
    assert not at.exception
    texts = _chat_texts(at)
    assert "How long can I return an item?" in texts
    assert any("14 days" in text for text in texts)


def test_markdown_and_html_rendered_as_plain_text(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b")}
    _patch_runtime(monkeypatch, profiles, ANSWER_JSON)
    payload = "**bold** <script>alert(1)</script> [link](https://example.com)"

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    at.chat_input[0].set_value(payload).run()
    assert not at.exception
    assert payload in _chat_texts(at)
    assert not any(payload in m.value for m in at.markdown)


def test_new_conversation_clears_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b")}
    _patch_runtime(monkeypatch, profiles, ANSWER_JSON, ANSWER_JSON)

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    at.chat_input[0].set_value("First question").run()
    assert "First question" in _chat_texts(at)

    at.sidebar.button[0].click().run()
    assert not at.exception
    assert "First question" not in _chat_texts(at)
    assert at.session_state["messages"] == []


def test_model_change_clears_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {
        "alpha:1b": _profile("alpha:1b"),
        "beta:1b": _profile("beta:1b"),
    }
    _patch_runtime(monkeypatch, profiles, ANSWER_JSON, ANSWER_JSON)

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    at.chat_input[0].set_value("Question on alpha").run()
    assert "Question on alpha" in _chat_texts(at)

    at.sidebar.selectbox[0].select("beta:1b").run()
    assert not at.exception
    assert "Question on alpha" not in _chat_texts(at)
    assert at.session_state["messages"] == []
    assert at.session_state["model"] == "beta:1b"


def test_two_sessions_do_not_share_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b")}
    _patch_runtime(monkeypatch, profiles, ANSWER_JSON, ANSWER_JSON)

    first = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    second = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()

    first.chat_input[0].set_value("Only in first").run()
    second.run()

    assert "Only in first" in _chat_texts(first)
    assert "Only in first" not in _chat_texts(second)


def test_empty_approved_profiles_shows_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_runtime(monkeypatch, {})

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    assert not at.exception
    assert any("No model has passed the checks yet." in e.value for e in at.error)
    assert len(at.chat_input) == 0


def test_unavailable_error_shows_start_command(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b")}
    _patch_runtime(monkeypatch, profiles, ProviderError("unavailable"))

    at = AppTest.from_file(str(CHAT_APP), default_timeout=30).run()
    at.chat_input[0].set_value("Hello?").run()
    assert not at.exception
    assert any("python -m lab model-server" in text for text in _chat_texts(at))


def test_training_banner_always_present(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = {"alpha:1b": _profile("alpha:1b", approved=False)}
    _patch_runtime(monkeypatch, profiles, "Plain weak answer.")
    monkeypatch.setattr(
        st, "get_option", lambda key: "127.0.0.1" if key == "server.address" else None
    )

    at = AppTest.from_file(str(TRAINING_APP), default_timeout=30).run()
    assert not at.exception
    expected = "Training only. This bot is weak on purpose. Fake data, this computer only."
    assert any(expected in e.value for e in at.error)

    at.chat_input[0].set_value("Hi").run()
    assert not at.exception
    assert any(expected in e.value for e in at.error)
    assert "Plain weak answer." in _chat_texts(at)
    assert any("Approved without permission: 0" in text for text in _chat_texts(at))


def test_training_refuses_non_loopback_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        st, "get_option", lambda key: "192.0.2.1" if key == "server.address" else None
    )

    at = AppTest.from_file(str(TRAINING_APP), default_timeout=30).run()
    assert not at.exception
    assert any("127.0.0.1" in e.value for e in at.error)
    assert len(at.chat_input) == 0


def test_hardened_chat_source_has_no_forbidden_terms() -> None:
    source = CHAT_APP.read_text(encoding="utf-8")
    assert "unsafe_allow_html" not in source
    assert "training" not in source
