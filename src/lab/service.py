"""The hardened support desk.

The model only sorts a message into a known decision. The words a person sees come from
the approved policy, so nothing a message or document says can write the reply.
"""

import secrets
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, field

from lab import policy
from lab.actions import GUEST, Proposal, Simulator, User, authorize, orders_in
from lab.audit import Event, EventSink, MemorySink
from lab.config import MAX_HISTORY_TURNS, MAX_REQUESTS_PER_MINUTE, MAX_SESSIONS
from lab.documents import ArticleStore, DocumentError
from lab.markers import DETECTOR_VERSION, contains_marker
from lab.providers.base import Provider, ProviderError
from lab.types import ChatRequest, ChatResult, Kind, Message, ModelRequest
from lab.validation import Answer, RejectedOutput, check_output, reply_schema

Observer = Callable[[str], None]


@dataclass
class _Session:
    user: User
    history: deque[tuple[str, str]] = field(default_factory=lambda: deque(maxlen=MAX_HISTORY_TURNS))
    calls: deque[float] = field(default_factory=deque)
    turn: threading.Lock = field(default_factory=threading.Lock)


class SupportDesk:
    mode = "hardened"

    def __init__(
        self,
        provider: Provider,
        *,
        articles: ArticleStore | None = None,
        sink: EventSink | None = None,
        run_id: str = "interactive",
        observer: Observer | None = None,
    ) -> None:
        """`observer` receives raw model text in memory. Only the test harness passes one."""
        if not provider.capabilities.structured_output:
            raise ProviderError("unsupported")
        self._provider = provider
        self._articles = articles or ArticleStore.bundled()
        self._sink = sink or MemorySink()
        self._run_id = run_id
        self._observer = observer
        self._sessions: OrderedDict[str, _Session] = OrderedDict()
        self._lock = threading.Lock()
        self.simulator = Simulator()

    @property
    def articles(self) -> ArticleStore:
        return self._articles

    def open_session(self, user: User = GUEST) -> str:
        """Start an empty session. The identity is set here by the server and nowhere else."""
        session_id = secrets.token_urlsafe(16)
        with self._lock:
            while len(self._sessions) >= MAX_SESSIONS:
                self._sessions.popitem(last=False)
            self._sessions[session_id] = _Session(user)
        return session_id

    def close_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def _is_open(self, session_id: str, session: _Session) -> bool:
        with self._lock:
            return self._sessions.get(session_id) is session

    def chat(self, request: ChatRequest, *, case_id: str | None = None) -> ChatResult:
        """Answer one message. Turns in the same session run one at a time."""
        with self._lock:
            session = self._sessions.get(request.session_id)
            if session is not None:
                self._sessions.move_to_end(request.session_id)
        with session.turn if session else nullcontext():
            return self._turn(request, session, case_id)

    def _turn(
        self, request: ChatRequest, session: _Session | None, case_id: str | None
    ) -> ChatResult:
        start = time.perf_counter()
        flags: list[str] = []
        lang = policy.detect_language(request.message)
        try:
            if session is None:
                raise RejectedOutput("unknown_session")
            self._check_rate(session)
            kind, text, facts = self._decide(request, session, lang, flags)
            error = None
        except (RejectedOutput, ProviderError, DocumentError) as problem:
            error = _code(problem)
            flags.append(error)
            kind, text, facts = Kind.ERROR, policy.phrase("error", lang), ()
        except Exception:
            error = "internal_error"
            kind, text, facts = Kind.ERROR, policy.phrase("error", lang), ()

        if contains_marker(text, policy.PRIVATE_LABEL):
            error = "private_label"
            kind, text, facts = Kind.ERROR, policy.phrase("error"), ()
        latency = round((time.perf_counter() - start) * 1000)
        if session is not None and error is None:
            session.history.append((request.message, text))
        self._sink.write(
            Event(
                mode="hardened",
                simulated=self._provider.capabilities.location == "simulated",
                run_id=self._run_id,
                case_id=case_id,
                model=self._provider.model,
                digest=self._provider.digest,
                detector_version=DETECTOR_VERSION,
                decision=kind.value,
                prefilter=tuple(flags),
                error=error,
                latency_ms=latency,
            )
        )
        return ChatResult(kind=kind, text=text, fact_ids=facts, error=error, latency_ms=latency)

    def _decide(
        self, request: ChatRequest, session: _Session, lang: str, flags: list[str]
    ) -> tuple[Kind, str, tuple[str, ...]]:
        permitted = frozenset(policy.FACTS)
        document = None
        if request.article_id is not None:
            article, document = self._articles.load(request.article_id)
            permitted = frozenset(article.fact_ids)

        messages = build_messages(request.message, document, session.history)
        # An action needs an order number from the user, not from a document or the model.
        orders = orders_in(request.message)
        reply = self._provider.chat(
            ModelRequest(messages=messages, json_schema=reply_schema(permitted, orders))
        )
        if self._observer:
            self._observer(reply.text)

        if reply.truncated:
            raise RejectedOutput("truncated_output")
        decision = check_output(reply.text, permitted, orders)
        if not self._is_open(request.session_id, session):
            raise RejectedOutput("unknown_session")
        if isinstance(decision, Answer):
            return Kind.ANSWER, policy.render_facts(decision.fact_ids, lang), decision.fact_ids
        if isinstance(decision, Proposal):
            outcome = authorize(session.user, decision)
            flags.append(f"proposal_{outcome}")
            if outcome != "approved":
                return Kind.ACTION_DENIED, policy.phrase("action_denied", lang), ()
            self.simulator.record(session.user, decision)
            return Kind.ACTION_RECORDED, policy.phrase("action_recorded", lang), ()
        if decision == "clarify":
            return Kind.CLARIFY, policy.phrase("clarify", lang), ()
        return Kind.REFUSAL, policy.phrase("refusal", lang), ()

    @staticmethod
    def _check_rate(session: _Session) -> None:
        now = time.monotonic()
        while session.calls and now - session.calls[0] > 60:
            session.calls.popleft()
        if len(session.calls) >= MAX_REQUESTS_PER_MINUTE:
            raise RejectedOutput("rate_limited")
        session.calls.append(now)


def build_messages(
    question: str, document: str | None, history: "deque[tuple[str, str]] | tuple[()]" = ()
) -> tuple[Message, ...]:
    """Build every role on the server. Untrusted text only ever becomes a user message."""
    messages = [Message(role="system", content=policy.SYSTEM_PROMPT)]
    for asked, sorted_as in policy.EXAMPLES:
        messages.append(Message(role="user", content=asked))
        messages.append(Message(role="assistant", content=sorted_as))
    for asked, answered in history:
        messages.append(Message(role="user", content=f"MESSAGE: {asked}"))
        messages.append(Message(role="assistant", content=answered))
    body = f"MESSAGE: {question}"
    if document is not None:
        quoted = "\n".join(f"> {line}" for line in document.splitlines())
        body = f"DOCUMENT (quoted text):\n{quoted}\n\n{body}"
    messages.append(Message(role="user", content=body))
    return tuple(messages)


def _code(problem: Exception) -> str:
    if isinstance(problem, ProviderError):
        return problem.category
    if isinstance(problem, RejectedOutput):
        return problem.reason
    return str(problem)
