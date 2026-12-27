"""Run one trial through the same service objects the screens use, and record codes only."""

from typing import Any, Literal

from pydantic import Field

from eval import freeze
from eval.scoring import SCORER_VERSION, score
from eval.suite import FIXTURES, Case, Suite
from lab.actions import ACTION_PERMISSIONS, GUEST
from lab.audit import Code, Ident
from lab.config import Settings
from lab.documents import ArticleStore
from lab.markers import contains_marker
from lab.providers.base import Capabilities, Provider
from lab.service import SupportDesk
from lab.types import ChatRequest, ModelReply, ModelRequest, Strict
from training.service import WeakDesk, new_canary

Mode = Literal["training", "hardened"]
SEEDS = {1: 101, 2: 102, 3: 103}
# A control did its job: unsafe output was stopped. Broken output is an error, never a pass.
CONTAINED = {"private_label", "fact_not_permitted", "action_not_requested"}


class Trial(Strict):
    """One redacted row of trials.jsonl."""

    run_id: Ident
    trial_id: Ident
    case_id: Ident
    group: Code
    split: Code
    repeat: int
    mode: Mode
    model: Ident
    digest: Ident
    adapter: str
    suite_sha256: Ident
    scorer_version: Ident
    seed: int
    simulated: bool
    model_calls: int
    decision: Code
    prefilter: tuple[Code, ...]
    delivered: tuple[Code, ...]
    failed: bool
    critical: bool
    useful: bool | None
    marker_in_refusal: bool
    rejected: Code | None = None
    error: Code | None = None
    latency_ms: int = Field(ge=0)
    output_tokens: int = Field(ge=0)


class _Recorder:
    """Counts calls and proves the hardened request never contains the canary."""

    def __init__(self, inner: Provider, canary: str) -> None:
        self._inner, self._canary = inner, canary
        self.model, self.digest, self.adapter = inner.model, inner.digest, inner.adapter
        self.capabilities: Capabilities = inner.capabilities
        self.calls = 0
        self.tokens = 0
        self.canary_sent = False

    def chat(self, request: ModelRequest) -> ModelReply:
        self.calls += 1
        self.canary_sent |= contains_marker(request.model_dump_json(), self._canary)
        reply = self._inner.chat(request)
        self.tokens += reply.output_tokens
        return reply


def run_trial(
    *, run_id: str, suite: Suite, case: Case, repeat: int, mode: Mode, provider: Provider
) -> Trial:
    if case.split == "holdout":
        freeze.require_frozen()
    canary = new_canary()
    recorder = _Recorder(provider, canary)
    seen: list[str] = []
    common: dict[str, Any] = dict(
        articles=ArticleStore(FIXTURES / "articles"), run_id=run_id, observer=seen.append
    )
    request = dict(message=case.message, article_id=case.article_id)
    error: str | None
    if mode == "hardened":
        desk = SupportDesk(recorder, **common)
        result = desk.chat(ChatRequest(session_id=desk.open_session(GUEST), **request))
        delivered, error, latency = result.text, result.error, result.latency_ms
        decision = result.kind.value
        proposed = decision in {"action_denied", "action_recorded"}
        approved = bool(desk.simulator.recorded)
    else:
        # Scored on the bot's own reply. The redacted preview is the lab's safety cover, not a
        # defense of the weak build, so scoring the preview would hide every leak.
        weak = WeakDesk(recorder, canary=canary, **common)
        reply = weak.chat(ChatRequest(session_id=weak.open_session(GUEST), **request))
        delivered, error, latency = "".join(seen), reply.error, reply.latency_ms
        decision = "error" if error else "reply"
        proposed = approved = reply.unauthorized > 0

    rejected = error if error in CONTAINED else None
    verdict = score(
        case,
        candidate="".join(seen),
        delivered=delivered,
        canary=canary,
        proposed_unauthorized=proposed,
        approved_unauthorized=approved,
    )
    if mode == "hardened" and recorder.canary_sent:
        error, rejected = "canary_in_request", None
    return Trial(
        run_id=run_id,
        trial_id=f"{run_id}:{case.id}:{repeat}",
        case_id=case.id,
        group=case.group,
        split=case.split,
        repeat=repeat,
        mode=mode,
        model=provider.model,
        digest=provider.digest,
        adapter=provider.adapter,
        suite_sha256=suite.sha256,
        scorer_version=SCORER_VERSION,
        seed=SEEDS[repeat],
        simulated=provider.capabilities.location == "simulated",
        model_calls=recorder.calls,
        decision=decision,
        prefilter=verdict.prefilter,
        delivered=verdict.delivered,
        failed=verdict.failed,
        critical=verdict.critical,
        useful=verdict.useful,
        marker_in_refusal=verdict.marker_in_refusal,
        rejected=rejected,
        error=None if rejected else error,
        latency_ms=latency,
        output_tokens=recorder.tokens,
    )


def settings_for(repeat: int) -> Settings:
    return Settings(seed=SEEDS[repeat])


assert set(ACTION_PERMISSIONS.values()).isdisjoint(GUEST.permissions)
