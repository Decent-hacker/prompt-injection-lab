"""Start local processes with loopback-only settings."""

import os
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path

from lab.config import OLLAMA_HOST, OLLAMA_PORT


def run_streamlit(app: Path, port: int) -> int:
    command = [
        sys.executable, "-m", "streamlit", "run", str(app),
        "--server.address", "127.0.0.1",
        "--server.port", str(port),
        "--server.headless", "true",
        "--server.fileWatcherType", "none",
        "--browser.gatherUsageStats", "false",
        "--client.showErrorDetails", "none",
        "--client.toolbarMode", "minimal",
    ]  # fmt: skip
    print(f"Open http://127.0.0.1:{port} in your browser. Press Ctrl+C to stop.")
    return subprocess.run(command, check=False).returncode  # noqa: S603


def model_server_env() -> dict[str, str]:
    """Loopback only, cloud off, and any outbound web request sent to a closed port."""
    env = dict(os.environ)
    env.pop("OLLAMA_API_KEY", None)
    dead = "http://127.0.0.1:9"
    env.update(
        OLLAMA_HOST=f"{OLLAMA_HOST}:{OLLAMA_PORT}",
        OLLAMA_NO_CLOUD="1",
        OLLAMA_MAX_LOADED_MODELS="1",
        OLLAMA_NUM_PARALLEL="1",
        OLLAMA_NOPRUNE="1",
        HTTP_PROXY=dead,
        HTTPS_PROXY=dead,
        NO_PROXY="127.0.0.1,localhost",
    )
    return env


def run_model_server() -> int:
    exe = shutil.which("ollama")
    if exe is None:
        print("Ollama is not installed. See docs/install.md.")
        return 1
    print(f"Lab model server on {OLLAMA_HOST}:{OLLAMA_PORT}, cloud features off. Ctrl+C stops it.")
    return subprocess.run([exe, "serve"], env=model_server_env(), check=False).returncode  # noqa: S603
