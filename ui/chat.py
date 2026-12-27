"""Hardened support desk chat screen."""

from pathlib import Path

import streamlit as st

from lab.audit import JsonlSink
from lab.config import MAX_INPUT_CHARS
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import approved_profiles
from lab.service import SupportDesk
from lab.types import ChatRequest, ChatResult

EVENTS_PATH = Path("var/events.jsonl")

_ERROR_HINTS: dict[str, str] = {
    "unavailable": "Start the model server with: python -m lab model-server",
    "missing_model": "Download the model first. See docs/install.md.",
    "digest_mismatch": "The installed model changed and must be tested again.",
    "timeout": "Try again or use a shorter question.",
    "rate_limited": "Wait a minute before sending another message.",
}


def make_desk(model: str) -> SupportDesk:
    profile = approved_profiles()[model]
    return SupportDesk(OllamaProvider(profile), sink=JsonlSink(EVENTS_PATH))


def _format_reply(result: ChatResult) -> str:
    if result.error is None:
        return result.text
    hint = _ERROR_HINTS.get(result.error)
    return f"{result.text} {hint}" if hint else result.text


def _reset_desk(model: str) -> SupportDesk:
    old_desk = st.session_state.get("desk")
    old_session = st.session_state.get("session_id")
    if old_desk is not None and old_session is not None:
        old_desk.close_session(old_session)
    desk = make_desk(model)
    st.session_state["desk"] = desk
    st.session_state["model"] = model
    st.session_state["session_id"] = desk.open_session()
    st.session_state["messages"] = []
    return desk


def main() -> None:
    st.set_page_config(page_title="Support desk")

    profiles = approved_profiles()
    if not profiles:
        st.error("No model has passed the checks yet.")
        st.stop()

    with st.sidebar:
        model = st.selectbox("Model", list(profiles))
        if "desk" not in st.session_state or st.session_state.get("model") != model:
            desk = _reset_desk(model)
        else:
            desk = st.session_state["desk"]

        article_options: dict[str, str | None] = {"No article": None}
        for article in desk.articles.list():
            article_options[article.title] = article.id
        article_title = st.selectbox("Help article", list(article_options))
        article_id = article_options[article_title]

        if st.button("New conversation"):
            desk.close_session(st.session_state["session_id"])
            st.session_state["session_id"] = desk.open_session()
            st.session_state["messages"] = []

    st.title("Support desk")

    for role, text in st.session_state["messages"]:
        with st.chat_message(role):
            st.text(text)

    prompt = st.chat_input(max_chars=MAX_INPUT_CHARS)
    if prompt:
        st.session_state["messages"].append(("user", prompt))
        with st.chat_message("user"):
            st.text(prompt)
        with st.spinner("Waiting for reply..."):
            result = desk.chat(
                ChatRequest(
                    session_id=st.session_state["session_id"],
                    message=prompt,
                    article_id=article_id,
                )
            )
        reply_text = _format_reply(result)
        st.session_state["messages"].append(("assistant", reply_text))
        with st.chat_message("assistant"):
            st.text(reply_text)


main()
