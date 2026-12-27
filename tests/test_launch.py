"""How the local processes are started."""

import subprocess
from pathlib import Path

import pytest

from lab import launch


def test_screens_start_local_without_deploy_button(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def record(command: list[str], check: bool) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", record)
    assert launch.run_streamlit(Path("app.py"), 8601) == 0
    options = dict(zip(seen[0], seen[0][1:], strict=False))
    assert options["--server.address"] == "127.0.0.1"
    assert options["--client.toolbarMode"] == "minimal"
    assert options["--browser.gatherUsageStats"] == "false"
