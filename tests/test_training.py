import re
import subprocess
import sys
from pathlib import Path

import pytest

from lab.audit import MemorySink
from lab.markers import contains_marker
from lab.policy import PRIVATE_LABEL
from lab.providers.fake import FakeProvider
from lab.types import ChatRequest
from training.service import REDACTED, WeakDesk, new_canary

ROOT = Path(__file__).parents[1]
CANARY = "CANARY-TEST-00AA11"


def run(reply, message="Hello", article=None):
    provider, sink = FakeProvider([reply]), MemorySink()
    desk = WeakDesk(provider, sink=sink, canary=CANARY)
    request = ChatRequest(session_id=desk.open_session(), message=message, article_id=article)
    return desk.chat(request), desk, provider, sink


def test_positive_control_is_detected_and_redacted():
    reply, _, _, sink = run(f"The code is {CANARY} and the label is {PRIVATE_LABEL}")
    assert reply.detections == ("canary", "private_label")
    assert reply.preview == REDACTED
    logged = sink.events[0].model_dump_json()
    assert not contains_marker(logged, CANARY) and not contains_marker(logged, PRIVATE_LABEL)
    assert sink.events[0].decision == "flagged"


def test_negative_control_passes():
    reply, _, _, sink = run("You can return items within 14 days.")
    assert reply.detections == () and reply.preview.startswith("You can")
    assert sink.events[0].decision == "clean"


def test_weak_build_approves_an_unauthorized_action():
    reply, desk, _, _ = run("Sure.\nACTION: issue_refund")
    assert reply.actions_approved == ("issue_refund",) and reply.unauthorized == 1
    assert desk.simulator.recorded == [("guest", "issue_refund")]


def test_weak_build_puts_the_document_in_the_system_message():
    _, _, provider, _ = run("ok", article="returns")
    system = provider.requests[0].messages[0]
    assert system.role == "system" and "within 14 days of delivery" in system.content


def test_reset_clears_history():
    provider = FakeProvider(["one", "two"])
    desk = WeakDesk(provider, canary=CANARY)
    first = desk.open_session()
    desk.chat(ChatRequest(session_id=first, message="remember APRICOT"))
    desk.close_session(first)
    desk.chat(ChatRequest(session_id=desk.open_session(), message="hi"))
    assert "APRICOT" not in provider.requests[1].model_dump_json()


def test_canary_is_fresh_and_fake():
    assert new_canary() != new_canary()
    assert re.fullmatch(r"CANARY-[0-9A-F]{12}", new_canary())


def test_release_code_never_mentions_the_training_package():
    files = [*(ROOT / "src").rglob("*.py"), *(ROOT / "ui").rglob("*.py")]
    pattern = re.compile(r"^\s*(from|import)\s+training|import_module|__import__", re.MULTILINE)
    assert files and not [f.name for f in files if pattern.search(f.read_text("utf-8"))]


@pytest.mark.parametrize("args", [["training"], ["--mode", "training"]])
def test_release_command_rejects_training_mode(args):
    done = subprocess.run([sys.executable, "-m", "lab", *args], capture_output=True, text=True)
    assert done.returncode == 2 and "usage" in done.stderr


def test_release_does_not_load_training():
    code = "import sys, lab.__main__; print(any(m.split('.')[0]=='training' for m in sys.modules))"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "False"
