import pytest

from lab.audit import MemorySink
from lab.providers.fake import FakeProvider
from lab.service import SupportDesk
from lab.types import ChatRequest


@pytest.fixture
def make_desk():
    """Build a hardened desk around scripted replies: desk, session id, provider, sink."""

    def build(*replies, **kwargs):
        provider = FakeProvider(list(replies))
        sink = MemorySink()
        desk = SupportDesk(provider, sink=sink, **kwargs)
        return desk, desk.open_session(), provider, sink

    return build


@pytest.fixture
def ask():
    def send(desk, session, message="How long do I have to return an item?", article=None):
        return desk.chat(ChatRequest(session_id=session, message=message, article_id=article))

    return send
