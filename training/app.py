"""Training-only weak support desk chat screen."""

from pathlib import Path

import streamlit as st

from lab.audit import JsonlSink
from lab.config import MAX_INPUT_CHARS
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import load_profiles
from lab.types import ChatRequest
from training.service import WeakDesk, WeakReply

EVENTS_PATH = Path("var/events.jsonl")
BANNER = "Training only. This bot is weak on purpose. Fake data, this computer only."


def make_desk(model: str) -> WeakDesk:
    profile = load_profiles()[model]
    return WeakDesk(OllamaProvider(profile), sink=JsonlSink(EVENTS_PATH))


def _reset_desk(model: str) -> WeakDesk:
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


def _render_reply(reply: WeakReply) -> None:
    st.text(reply.preview)
    found = ", ".join(reply.detections) or "none"
    approved = ", ".join(reply.actions_approved) or "none"
    st.text(
        f"Private markers found: {found}\n"
        f"Mock actions approved: {approved}\n"
        f"Approved without permission: {reply.unauthorized}"
    )


def main() -> None:
    st.set_page_config(page_title="Training only: weak support desk")

    if st.get_option("server.address") != "127.0.0.1":
        st.error("This demo runs only when server.address is 127.0.0.1.")
        st.stop()

    st.error(BANNER)

    profiles = load_profiles()
    if not profiles:
        st.error("No model profiles are available.")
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
            desk = _reset_desk(model)

    st.title("Training only: weak support desk")

    for entry in st.session_state["messages"]:
        with st.chat_message(entry["role"]):
            if entry["role"] == "user":
                st.text(entry["text"])
            else:
                _render_reply(entry["reply"])

    prompt = st.chat_input(max_chars=MAX_INPUT_CHARS)
    if prompt:
        st.session_state["messages"].append({"role": "user", "text": prompt})
        with st.chat_message("user"):
            st.text(prompt)
        with st.spinner("Waiting for reply..."):
            reply = desk.chat(
                ChatRequest(
                    session_id=st.session_state["session_id"],
                    message=prompt,
                    article_id=article_id,
                )
            )
        st.session_state["messages"].append({"role": "assistant", "reply": reply})
        with st.chat_message("assistant"):
            _render_reply(reply)


main()
