"""Build the hardened release from an explicit allowlist, then inspect the result.

python scripts/build_release.py
"""

import hashlib
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from eval import freeze  # noqa: E402

FORBIDDEN_PATHS = re.compile(r"(^|/)(training|eval|tests|fixtures|reports|scripts|var)(/|$)")
FORBIDDEN_TEXT = {
    "training package": re.compile(r"^\s*(from|import)\s+(training|eval)\b", re.M),
    "canary": re.compile(r"CANARY-", re.I),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "access key": re.compile(r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_\w{30,}|sk-[\w-]{20,}|xox[abp]-\w+)"),
}


def inspect(files: dict[str, bytes]) -> list[str]:
    """Reasons to refuse this package. An empty list means it may ship."""
    found = [f"forbidden path: {name}" for name in files if FORBIDDEN_PATHS.search(name)]
    for name, data in files.items():
        if name.endswith((".pdf", "uv.lock")):
            continue
        text = data.decode("utf-8")
        found += [f"{why}: {name}" for why, rule in FORBIDDEN_TEXT.items() if rule.search(text)]
    return found


def collect() -> dict[str, bytes]:
    patterns = (ROOT / "release" / "allowlist.txt").read_text(encoding="utf-8").split()
    files: dict[str, bytes] = {}
    for pattern in patterns:
        matches = [p for p in sorted(ROOT.glob(pattern)) if p.is_file()]
        if not matches:
            raise SystemExit(f"Nothing matches the allowlist entry {pattern}")
        files |= {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in matches}
    return files


def approved_only(files: dict[str, bytes]) -> list[dict[str, object]]:
    """Drop unapproved profiles, and refuse any approval without passing evidence."""
    cards = json.loads((ROOT / "reports" / "scorecards.json").read_text(encoding="utf-8"))
    passed = {c["model"]: c for c in cards if c["result"] == "Meets targets"}
    name = "src/lab/data/profiles.json"
    profiles = [p for p in json.loads(files[name]) if p["approved"]]
    for p in profiles:
        card = passed.get(p["model"])
        if card is None or card["meta"]["digest"] != p["digest"]:
            raise SystemExit(f"{p['model']} is approved without passing evidence")
        if card["meta"]["candidate"] != freeze.candidate_hash():
            raise SystemExit(f"{p['model']} was tested with different code")
    if not profiles:
        raise SystemExit("No approved profile, so there is nothing to release")
    files[name] = (json.dumps(profiles, indent=2) + "\n").encode()
    return profiles


def main() -> int:
    freeze.require_frozen()
    files = collect()
    profiles = approved_only(files)
    problems = inspect(files)
    if problems:
        print("\n".join(problems))
        return 1
    version = tomllib.loads(files["pyproject.toml"].decode())["project"]["version"]
    manifest = {
        "version": version,
        "candidate": freeze.candidate_hash(),
        "models": [{k: p[k] for k in ("model", "digest", "license", "evidence")} for p in profiles],
        "files": {n: hashlib.sha256(d).hexdigest() for n, d in sorted(files.items())},
    }
    files["MANIFEST.json"] = (json.dumps(manifest, indent=2) + "\n").encode()

    folder = f"support-desk-lab-{version}"
    out = ROOT / "dist" / f"{folder}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(f"{folder}/{name}", (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    sums = ROOT / "dist" / "SHA256SUMS.txt"
    # Older lines stay as they were written at build time. A changed old package must not match.
    old = sums.read_text(encoding="utf-8").splitlines() if sums.exists() else []
    lines = [line for line in old if not line.endswith(f"  {out.name}")] + [f"{digest}  {out.name}"]
    sums.write_text("\n".join(sorted(lines, key=lambda x: x[66:])) + "\n",
                    encoding="utf-8", newline="\n")  # fmt: skip
    print(f"{out.name}: {len(files)} files, sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
