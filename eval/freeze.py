"""Freeze the hardened candidate before the holdout may be used.

python -m eval.freeze
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
LOCK = ROOT / "release" / "candidate.lock.json"


RESULT_CODE = ("harness", "promptfoo_provider", "report", "scoring", "suite")


def candidate_hash() -> str:
    """Hash of everything that can change a result: app, weak build, scoring, cases, packages.

    The approval flag and evidence link are left out, because they are set after the runs.
    """
    lab = ROOT / "src" / "lab"
    files = [p for p in lab.rglob("*") if p.suffix in {".py", ".json", ".html", ".pdf"}]
    files += [ROOT / "eval" / f"{name}.py" for name in RESULT_CODE]
    files += [ROOT / "ui" / "chat.py", ROOT / "training" / "service.py", ROOT / "uv.lock"]
    files += [ROOT / "fixtures" / "suite.lock.json"]
    digest = hashlib.sha256()
    for path in sorted(files):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if path.name == "profiles.json":
            fixed = [{k: v for k, v in p.items() if k not in {"approved", "evidence"}}
                     for p in json.loads(data)]  # fmt: skip
            data = json.dumps(fixed, sort_keys=True).encode()
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + data + b"\0")
    return digest.hexdigest()


def require_frozen() -> None:
    if not LOCK.exists():
        raise SystemExit("Freeze the candidate first: python -m eval.freeze")
    if json.loads(LOCK.read_text(encoding="utf-8"))["candidate"] != candidate_hash():
        raise SystemExit("The candidate changed after it was frozen. Freeze it again.")


if __name__ == "__main__":
    LOCK.parent.mkdir(exist_ok=True)
    LOCK.write_text(json.dumps({"candidate": candidate_hash()}, indent=2) + "\n", encoding="utf-8")
    print(candidate_hash())
