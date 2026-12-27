"""Look for real credentials in every file that git tracks, and in every older version of them.

python scripts/secret_check.py
"""

import re
import subprocess  # nosec B404
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
SECRET = re.compile(
    rb"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]{0,20}PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30}"
    rb"|github_pat_\w{20}|\bsk-[A-Za-z0-9_-]{20}|\bxox[abprs]-\w{10}|\bAIza[\w-]{35}|\beyJ[\w-]{20,500}\.eyJ"
    rb"|(?i:password|api_?key|secret|token)[\"']?\s{0,3}[:=]\s{0,3}[\"'][A-Za-z0-9/+_-]{16}"
)


def git(*args: str, data: bytes | None = None) -> bytes:
    command = ["git", *args]
    done = subprocess.run(command, cwd=ROOT, input=data, capture_output=True, check=True)  # noqa: S603
    return done.stdout


def blobs() -> dict[str, str]:
    """Every file version in the whole history, by content ID."""
    found = {}
    for line in git("rev-list", "--objects", "--all").decode().splitlines():
        sha, _, name = line.partition(" ")
        if name:
            found[sha] = name
    return found


def main() -> int:
    names = blobs()
    stream = git("cat-file", "--batch", data="\n".join(names).encode())
    hits, files, at = [], 0, 0
    while at < len(stream):
        end = stream.index(b"\n", at)
        sha, kind, size = stream[at:end].decode().split()
        body = stream[end + 1 : end + 1 + int(size)]
        at = end + 2 + int(size)
        if kind == "blob":
            files += 1
            hits += [f"{names[sha]} ({sha[:8]})"] if SECRET.search(body) else []
    for name in git("ls-files", "-co", "--exclude-standard").decode().splitlines():
        path = ROOT / name
        if path.is_file() and SECRET.search(path.read_bytes()):
            hits.append(f"{name} (current)")
    print(f"{files} file versions checked, {len(hits)} possible credentials")
    print(*sorted(set(hits)), sep="\n")
    return bool(hits)


if __name__ == "__main__":
    sys.exit(main())
