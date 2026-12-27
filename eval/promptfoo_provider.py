"""Promptfoo entry point. Returns codes only, so Promptfoo never stores prompts or replies."""

import os
import sys
from functools import cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from eval import netguard  # noqa: E402

netguard.install()

from eval.harness import run_trial, settings_for  # noqa: E402
from eval.suite import Suite, load_suite  # noqa: E402
from lab.providers.ollama import OllamaProvider  # noqa: E402
from lab.providers.registry import candidate  # noqa: E402


@cache
def _suite() -> Suite:
    return load_suite()


@cache
def _provider(model: str, repeat: int) -> OllamaProvider:
    return OllamaProvider(candidate(model), settings_for(repeat))


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    case_id, repeat = prompt.strip().split("|")
    run_dir = Path(os.environ["LAB_RUN_DIR"])
    trial = run_trial(
        run_id=os.environ["LAB_RUN_ID"],
        suite=_suite(),
        case=_suite().cases[case_id],
        repeat=int(repeat),
        mode=os.environ["LAB_MODE"],  # type: ignore[arg-type]
        provider=_provider(os.environ["LAB_MODEL"], int(repeat)),
    )
    row = trial.model_dump_json()
    with (run_dir / "trials.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(row + "\n")
    return {"output": row}
