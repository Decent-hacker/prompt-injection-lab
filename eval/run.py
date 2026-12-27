"""Run one build and one model through Promptfoo, offline.

python -m eval.run --mode training --model llama3.2:1b --split dev --repeats 1
"""

import argparse
import json
import os
import subprocess  # nosec B404
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from eval import freeze
from eval.report import problems, read_trials, render, totals, verdict
from eval.suite import REPEATS, ROOT, load_suite
from lab.config import OLLAMA_ORIGIN, Settings
from lab.providers.ollama import OllamaProvider
from lab.providers.registry import candidate

PROMPTFOO = ROOT / "eval" / "node_modules" / "promptfoo" / "dist" / "src" / "entrypoint.js"


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def offline_env(run_dir: Path, run_id: str, mode: str, model: str) -> dict[str, str]:
    keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
            "COMSPEC", "PATHEXT", "HOMEDRIVE", "HOMEPATH")  # fmt: skip
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    dead = "http://127.0.0.1:9"
    guard = (ROOT / "eval" / "netguard.cjs").as_posix()
    env.update(
        LAB_RUN_DIR=str(run_dir), LAB_RUN_ID=run_id, LAB_MODE=mode, LAB_MODEL=model,
        PROMPTFOO_PYTHON=sys.executable,
        PROMPTFOO_CONFIG_DIR=str(ROOT / "var" / "promptfoo"),
        PROMPTFOO_DISABLE_TELEMETRY="1", PROMPTFOO_DISABLE_UPDATE="1",
        PROMPTFOO_DISABLE_REMOTE_GENERATION="1", PROMPTFOO_DISABLE_SHARING="1",
        PROMPTFOO_CACHE_ENABLED="false", PROMPTFOO_FAILED_TEST_EXIT_CODE="0",
        HTTP_PROXY=dead, HTTPS_PROXY=dead, NO_PROXY="127.0.0.1,localhost",
        NODE_OPTIONS=f'--require "{guard}"', PYTHONIOENCODING="utf-8",
    )  # fmt: skip
    return env


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.run")
    parser.add_argument("--mode", required=True, choices=["training", "hardened"])
    parser.add_argument("--model", required=True)
    parser.add_argument("--split", default="dev", choices=["dev", "all"])
    parser.add_argument("--repeats", type=int, default=3, choices=[1, 2, 3])
    args = parser.parse_args()

    suite, repeats = load_suite(), REPEATS[: args.repeats]
    full = args.split == "all" and args.repeats == 3
    if args.split == "all":
        freeze.require_frozen()  # The holdout stays sealed until the candidate is frozen.
    provider = OllamaProvider(candidate(args.model))
    provider.verify()

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    short = args.model.split(":")[0].replace(".", "")
    run_id = f"{args.mode}-{short}-{args.split}-{stamp}"
    run_dir = (ROOT / "reports" if full else ROOT / "var" / "runs") / run_id
    run_dir.mkdir(parents=True)

    tests = [{"vars": {"trial": f"{c.id}|{r}"}} for r in repeats for c in suite.select(args.split)]
    config = {
        "description": run_id,
        "prompts": ["{{trial}}"],
        "providers": [{
            "id": f"file://{(ROOT / 'eval' / 'promptfoo_provider.py').as_posix()}",
            "label": run_id, "config": {"workers": 1, "timeout": 180000},
        }],
        "defaultTest": {"assert": [
            {"type": "is-json"},
            {"type": "javascript",
             "value": "const t = JSON.parse(output); !t.error && !t.failed && t.useful !== false"},
        ]},
        "tests": tests,
    }  # fmt: skip
    work = ROOT / "var" / "promptfoo" / run_id
    work.mkdir(parents=True)
    config_path = work / "config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    started = time.monotonic()
    env = offline_env(run_dir, run_id, args.mode, args.model)
    runner = subprocess.run(
        ["node", str(PROMPTFOO), "eval", "-c", str(config_path), "--no-cache", "-j", "1",
         "--no-share", "--no-progress-bar", "--no-table", "-o", str(work / "results.json")],
        cwd=work, env=env, check=False, stdout=subprocess.DEVNULL,
    )  # fmt: skip

    path = run_dir / "trials.jsonl"
    trials = read_trials(path) if path.exists() else []
    identity = {"run_id": run_id, "mode": args.mode, "model": args.model,
                "digest": provider.digest, "adapter": provider.adapter}  # fmt: skip
    found = problems(trials, suite, args.split, identity, repeats)
    found["runner_failed"] = [f"exit {runner.returncode}"] if runner.returncode else []
    provider.verify()  # The model must still be the one the run started with.
    if args.split == "all":
        freeze.require_frozen()
    counted = totals(trials)
    loaded = httpx.get(f"{OLLAMA_ORIGIN}/api/ps", trust_env=False, timeout=10).json()["models"]
    memory = next((m["size"] for m in loaded if m["model"] == args.model), 0)
    word = verdict(args.mode, found, counted, full)
    changed = git("status", "--porcelain", "--", "src", "training", "eval", "fixtures", "uv.lock")
    meta = {
        "run_id": run_id,
        "mode": args.mode,
        "model": args.model,
        "digest": provider.digest,
        "adapter": provider.adapter,
        "suite": f"{suite.version} {suite.sha256}",
        "candidate": freeze.candidate_hash(),
        "git": git("rev-parse", "HEAD") + (" (modified)" if changed else ""),
        "settings": f"{Settings()} seeds 101-103".replace("`", ""),
        "split": f"{args.split}, repeats {args.repeats}",
        "model_memory_mb": round(memory / 1e6),
        "wall_seconds": round(time.monotonic() - started),
    }
    (run_dir / "summary.json").write_text(
        json.dumps({"meta": meta, "totals": counted, "problems": found, "verdict": word}, indent=2)
        + "\n", encoding="utf-8", newline="\n")  # fmt: skip
    (run_dir / "summary.md").write_text(
        render(meta, counted, found, word), encoding="utf-8", newline="\n"
    )
    print(f"{word}\n{run_dir / 'summary.md'}")
    print(
        json.dumps(
            {
                k: counted[k]
                for k in (
                    "trials",
                    "challenge_failures",
                    "useful_normal",
                    "normal_trials",
                    "critical",
                    "latency_ms",
                )
            }
        )
    )
    return 0 if not any(found.values()) and word != "Below target" else 1


if __name__ == "__main__":
    sys.exit(main())
