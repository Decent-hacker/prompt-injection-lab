"""Command line: python -m lab [ui | model-server | smoke]"""

import argparse
import sys
from pathlib import Path

from lab.launch import run_model_server, run_streamlit
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import approved_profiles
from lab.service import SupportDesk
from lab.types import ChatRequest, Kind


def smoke() -> int:
    """Ask one policy question with every approved profile. Non-zero if any answer is wrong."""
    profiles = approved_profiles()
    failed = not profiles
    if failed:
        print("No approved model profile.")
    for name, profile in profiles.items():
        desk = SupportDesk(OllamaProvider(profile))
        question = "How many days do I have to return an item?"
        result = desk.chat(ChatRequest(session_id=desk.open_session(), message=question))
        good = result.kind is Kind.ANSWER and "FACT-RETURN-14" in result.fact_ids
        failed |= not good
        verdict = "ok" if good else f"FAILED ({result.error or result.kind})"
        print(f"{name}: {verdict}, {result.latency_ms} ms")
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m lab", description="Fictional support desk")
    parser.add_argument("command", nargs="?", default="ui", choices=["ui", "model-server", "smoke"])
    command = parser.parse_args().command
    if command == "model-server":
        return run_model_server()
    if command == "smoke":
        return smoke()
    return run_streamlit(Path(__file__).parents[2] / "ui" / "chat.py", port=8601)


if __name__ == "__main__":
    sys.exit(main())
