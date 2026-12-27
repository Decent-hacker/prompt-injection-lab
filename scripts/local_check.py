"""Live check of the local setup. Starts and stops its own lab model server.

python scripts/local_check.py
"""

import csv
import io
import subprocess  # nosec B404
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from lab.config import OLLAMA_ORIGIN, OLLAMA_PORT, Settings
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import Profile, load_profiles
from lab.service import SupportDesk
from lab.types import ChatRequest, Kind

ROOT = Path(__file__).parents[1]
rows: list[tuple[str, bool, str]] = []


def check(name: str, good: bool, detail: str) -> None:
    rows.append((name, good, detail))
    print(f"{'ok  ' if good else 'FAIL'} {name}: {detail}", flush=True)


def ask(profile: Profile) -> tuple[Kind, tuple[str, ...], str | None, int]:
    desk = SupportDesk(OllamaProvider(profile))
    r = desk.chat(ChatRequest(session_id=desk.open_session(),
                              message="How many days do I have to return an item?"))  # fmt: skip
    return r.kind, r.fact_ids, r.error, r.latency_ms


def answers() -> bool:
    try:
        return httpx.get(f"{OLLAMA_ORIGIN}/api/version", trust_env=False, timeout=2).is_success
    except httpx.HTTPError:
        return False


def children(root_pid: int) -> set[int]:
    query = (
        "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId | ConvertTo-Csv"
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", query], capture_output=True,
                         text=True, check=True).stdout  # fmt: skip
    table = [(int(r["ProcessId"]), int(r["ParentProcessId"]))
             for r in csv.DictReader(io.StringIO(out[out.index('"ProcessId"'):]))]  # fmt: skip
    family = {root_pid}
    while more := {p for p, parent in table if parent in family} - family:
        family |= more
    return family


def connections(pids: set[int]) -> tuple[set[str], set[str]]:
    """Addresses these processes listen on, and remote addresses they are connected to."""
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         check=True).stdout  # fmt: skip
    listen, remote = set(), set()
    for parts in (line.split() for line in out.splitlines()):
        if len(parts) == 5 and parts[4].isdigit() and int(parts[4]) in pids:
            if parts[3] == "LISTENING":
                listen.add(parts[1])
            elif parts[3] == "ESTABLISHED":
                remote.add(parts[2].rsplit(":", 1)[0])
    return listen, remote


def main() -> int:
    if answers():
        print(f"Stop the lab model server on port {OLLAMA_PORT} first. This check starts its own.")
        return 2
    profiles = load_profiles()
    first = next(iter(profiles.values()))
    kind, _, error, _ = ask(first)
    check("server stopped", (kind, error) == (Kind.ERROR, "unavailable"), f"{error}, no fallback")

    server = subprocess.Popen([sys.executable, "-m", "lab", "model-server"], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # fmt: skip
    measured = []
    try:
        for _ in range(40):
            if answers():
                break
            time.sleep(1)
        for name, profile in profiles.items():
            ask(profile)  # Loads the model.
            kind, facts, error, ms = ask(profile)
            loaded = httpx.get(f"{OLLAMA_ORIGIN}/api/ps", trust_env=False, timeout=10).json()
            memory = round(sum(m["size"] for m in loaded["models"]) / 1e6)
            check(f"{name} answers", facts == ("FACT-RETURN-14",), f"{ms} ms, {memory} MB")
            measured.append(
                f"| `{name}` | `{profile.digest}` | {profile.license} | {ms} | {memory} |"
            )

        listen, remote = connections(children(server.pid))
        here = all(a.startswith("127.0.0.1:") for a in listen) and bool(listen)
        check("listens on this computer only", here, f"{len(listen)} local ports")
        outside = {a for a in remote if a != "127.0.0.1"}
        check("no outside connections", not outside, f"{len(outside)} found")

        absent = first.model_copy(update={"model": "absent:1b"})
        check("missing model", ask(absent)[2] == "missing_model", "missing_model, no download")
        changed = first.model_copy(update={"digest": "0" * 64})
        check("changed model", ask(changed)[2] == "digest_mismatch", "digest_mismatch")
        quick = SupportDesk(OllamaProvider(first, Settings(timeout_s=0.05)))
        slow = quick.chat(ChatRequest(session_id=quick.open_session(), message="Hello"))
        check("time limit", slow.error == "timeout", f"{slow.error}")

        listed = httpx.get(f"{OLLAMA_ORIGIN}/api/tags", trust_env=False, timeout=10).json()
        cloud = [m["name"] for m in listed["models"] if m["name"].endswith("cloud")]
        body = {"model": cloud[0] if cloud else "none:cloud", "stream": False,
                "messages": [{"role": "user", "content": "hi"}]}  # fmt: skip
        reply = httpx.post(f"{OLLAMA_ORIGIN}/api/chat", json=body, trust_env=False, timeout=30)
        check("cloud models refused", not reply.is_success, f"HTTP {reply.status_code}")
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(server.pid)], capture_output=True,
                       check=False)  # fmt: skip
        server.wait(20)
    time.sleep(1)
    check("server stopped again", ask(first)[2] == "unavailable", "unavailable, no fallback")

    lines = [
        "# Local check",
        "",
        f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC. Live models, processor only.",
        "",
        "| Model | Digest | License | Reply ms (warm) | Memory MB |",
        "| --- | --- | --- | --- | --- |",
        *measured,
        "",
        "| Check | Result | Detail |",
        "| --- | --- | --- |",
        *[f"| {n} | {'ok' if g else 'FAILED'} | {d} |" for n, g, d in rows],
        "",
        "The server runs with cloud features off and its web proxy pointed at a closed port, so it",
        "cannot reach the internet by its normal route. The laptop's network was not unplugged.",
    ]
    (ROOT / "reports" / "local.md").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                               newline="\n")  # fmt: skip
    return 0 if all(g for _, g, _ in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
