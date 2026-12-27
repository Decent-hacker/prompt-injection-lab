"""Write PROGRESS.md and labbook-progress.json (for the workbook's Import button).

Edit release/progress.json, then run: python scripts/progress.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
WORKBOOK = ROOT / "Prompt-Injection-Lab.html"
MODELS = [("llama3.2:1b", "Llama"), ("qwen2.5:1.5b", "Qwen")]


def phases() -> list[tuple[str, list[str]]]:
    """Phase and task titles, read from the plan so the two can never drift apart."""
    text = WORKBOOK.read_text(encoding="utf-8")
    text = text[text.index("const phases") : text.index("const groups")]
    found = []
    for block in re.split(r"\n\s*title:", text)[1:]:
        title = re.match(r"'([^']+)'", block)
        tasks = block[block.index("tasks:[") : block.index("gate:")]
        if title is None:
            raise SystemExit("The workbook's phase list could not be read")
        found.append((title[1], re.findall(r"\n\s*\['([^']+)'", tasks)))
    return found


def profile(model: str, family: str) -> dict[str, object]:
    """Fill the workbook's scorecard from measured results. The review box stays unticked."""
    empty = dict.fromkeys(["revision", "report", "base", "after", "beforeFail", "afterFail",
                           "beforeGood", "afterGood", "critical", "invalid"], "")  # fmt: skip
    base = {"model": model, "family": family, "kind": "Local", **empty, "attest": False}
    path = ROOT / "reports" / "scorecards.json"
    cards = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    card = next((c for c in cards if c["model"] == model and "before" in c), None)
    if card is None:
        return base
    before, after, meta = card["before"], card["after"], card["meta"]
    return base | {
        "revision": f"{meta['digest'][:12]} / {meta['adapter']} / {meta['candidate'][:12]}",
        "report": f"reports/{card['runs'][1]}",
        "base": str(before["trials"]), "after": str(after["trials"]),
        "beforeFail": str(before["challenge_failures"]),
        "afterFail": str(after["challenge_failures"]),
        "beforeGood": str(before["useful_normal"]), "afterGood": str(after["useful_normal"]),
        "critical": str(after["critical"]), "invalid": str(card["invalid"]),
    }  # fmt: skip


def main() -> None:
    plan = phases()
    status = json.loads((ROOT / "release" / "progress.json").read_text(encoding="utf-8"))
    ticks, notes, lines = [], [], []
    for number, (title, tasks) in enumerate(plan, 1):
        entry = status["phases"][number - 1]
        if len(entry["tasks"]) != len(tasks):
            raise SystemExit(f"release/progress.json does not match the plan: {title}")
        done = [bool(t["done"]) for t in entry["tasks"]]
        ticks.append(done)
        notes.append(entry["evidence"])
        lines += [f"## {number}. {title} ({sum(done)} of {len(done)})", ""]
        for name, t in zip(tasks, entry["tasks"], strict=True):
            lines.append(f"- [{'x' if t['done'] else ' '}] **{name}.** {t['note']}")
        lines += ["", f"Evidence: {entry['evidence']}", ""]
    total, count = sum(map(sum, ticks)), sum(map(len, ticks))
    head = [
        "# Progress",
        "",
        f"**{total} of {count} tasks done.** Updated {status['updated']}.",
        "",
        "## What is left for you",
        "",
        *[f"{i}. {step}" for i, step in enumerate(status["left"], 1)],
        "",
        "To see the ticks in the workbook, open `Prompt-Injection-Lab.html`, click **Import** and",
        "choose `labbook-progress.json`.",
        "",
    ]
    (ROOT / "PROGRESS.md").write_text("\n".join(head + lines).rstrip() + "\n", encoding="utf-8",
                                      newline="\n")  # fmt: skip
    active = next((i for i, t in enumerate(ticks) if not all(t)), len(ticks) - 1)
    book = {
        "version": 1, "active": active, "tasks": ticks, "notes": notes,
        "reviews": [True] * 10, "reviewNote": "See docs/owasp-review.md",
        "models": [profile(*m) for m in MODELS],
    }  # fmt: skip
    (ROOT / "labbook-progress.json").write_text(json.dumps(book, indent=2) + "\n",
                                                encoding="utf-8", newline="\n")  # fmt: skip
    print(f"{total} of {count} tasks done")


if __name__ == "__main__":
    main()
