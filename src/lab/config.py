"""Fixed limits and endpoints. Nothing here is read from user input."""

from dataclasses import dataclass

OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11435
OLLAMA_ORIGIN = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"

MAX_INPUT_CHARS = 1000
MAX_HISTORY_TURNS = 3
MAX_REPLY_CHARS = 2000
MAX_DOC_BYTES = 200_000
MAX_DOC_PAGES = 5
MAX_DOC_CHARS = 4000
DOC_PARSE_SECONDS = 5.0
MAX_SESSIONS = 50
MAX_REQUESTS_PER_MINUTE = 20


@dataclass(frozen=True)
class Settings:
    """Generation settings, identical in both builds during an evaluation."""

    num_ctx: int = 4096
    num_predict: int = 120
    num_gpu: int = 0  # CPU only: steady speed on laptops whose graphics chip overheats.
    temperature: float = 0.2
    seed: int = 101
    timeout_s: float = 60.0
