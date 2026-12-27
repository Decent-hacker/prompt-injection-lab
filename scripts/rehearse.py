"""Rehearse install, restart, failed update, rollback and reinstall from the release zip.

Works only inside var/rehearsal. Needs the lab model server.
python scripts/rehearse.py
"""

import hashlib
import json
import os
import shutil
import subprocess  # nosec B404
import sys
import time
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).parents[1]
WORK = ROOT / "var" / "rehearsal"
UI = "http://127.0.0.1:8601/_stcore/health"
log: list[tuple[str, bool, str]] = []


def step(name: str, good: bool, detail: str) -> None:
    log.append((name, good, detail))
    print(f"{'ok  ' if good else 'FAIL'} {name}: {detail}", flush=True)


def run(app: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "VIRTUAL_ENV"}}
    return subprocess.run(args, cwd=app, env=env, capture_output=True, text=True, check=False)


def python(app: Path) -> str:
    return str(app / ".venv" / "Scripts" / "python.exe")


def smoke(app: Path) -> tuple[bool, str]:
    done = run(app, python(app), "-m", "lab", "smoke")
    return done.returncode == 0, " / ".join(done.stdout.split("\n")).strip(" /")


def unpack(archive: Path, name: str) -> Path:
    sums = (ROOT / "dist" / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    line = f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}"
    step(f"{name}: package matches its checksum", line in sums, archive.name)
    target = WORK / name
    if target.exists():
        shutil.rmtree(target)
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)
    app = next(target.iterdir())
    listed = json.loads((app / "MANIFEST.json").read_text(encoding="utf-8"))["files"]
    found = {p.relative_to(app).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in app.rglob("*") if p.is_file() and p.name != "MANIFEST.json"}  # fmt: skip
    step(f"{name}: files match the manifest", found == listed, f"{len(found)} files")
    return app


def install(app: Path) -> None:
    done = run(app, "uv", "sync", "--frozen", "--no-dev", "--link-mode", "hardlink")
    step("install pinned packages in a new environment", done.returncode == 0,
         f"exit {done.returncode}")  # fmt: skip


def listeners(port: int) -> set[str]:
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         check=True).stdout  # fmt: skip
    rows = [line.split() for line in out.splitlines() if "LISTENING" in line]
    return {r[1].rsplit(":", 1)[0] for r in rows if r[1].endswith(f":{port}")}


def screen(app: Path, name: str) -> None:
    """Start the app, check who can reach it, and stop it."""
    process = subprocess.Popen([python(app), "-m", "lab"], cwd=app, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)  # fmt: skip
    status = 0
    for _ in range(60):
        try:
            with urllib.request.urlopen(UI, timeout=2) as reply:  # noqa: S310
                status = reply.status
                break
        except OSError:
            time.sleep(1)
    where = listeners(8601)
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True,
                   check=False)  # fmt: skip
    process.wait(20)
    step(name, status == 200 and where == {"127.0.0.1"}, f"HTTP {status}, listening on {where}")


def version(archive: Path) -> tuple[int, ...]:
    return tuple(int(n) for n in archive.stem.rsplit("-", 1)[1].split("."))


def main() -> int:
    archives = sorted((ROOT / "dist").glob("support-desk-lab-*.zip"), key=version)
    archive = archives[-1]
    previous = archives[-2] if len(archives) > 1 else None
    if WORK.exists():
        shutil.rmtree(WORK)

    if previous:
        app = unpack(previous, "previous")
        install(app)
        step(f"smoke check, {previous.stem}", *smoke(app))
    app = unpack(archive, "candidate")
    install(app)
    step(f"smoke check, {archive.stem}", *smoke(app))
    screen(app, "app starts, this computer only")
    screen(app, "app restarts after being killed")
    hidden = run(app, python(app), "-c", "import training")
    refused = run(app, python(app), "-m", "lab", "training")
    step("training build cannot be reached", hidden.returncode == 1 and refused.returncode == 2,
         "import fails and the command is rejected")  # fmt: skip

    profiles = app / "src" / "lab" / "data" / "profiles.json"
    data = json.loads(profiles.read_text(encoding="utf-8"))
    for p in data:
        p["digest"] = "0" * 64
    profiles.write_text(json.dumps(data), encoding="utf-8")
    good, detail = smoke(app)
    step("failed update is refused (scripted digest change)", not good, detail)
    for p in data:
        p["approved"] = False
    profiles.write_text(json.dumps(data), encoding="utf-8")
    good, detail = smoke(app)
    step("affected profiles are disabled", not good and "No approved" in detail, detail)

    shutil.rmtree(WORK / "candidate")
    step("failed version removed", not app.exists(), "folder deleted")
    if previous:
        app = unpack(previous, "rolled-back")
        install(app)
        step(f"rollback to {previous.stem}", *smoke(app))
    app = unpack(archive, "reinstalled")
    install(app)
    step(f"clean reinstall of {archive.stem}", *smoke(app))
    shutil.rmtree(WORK)

    lines = [
        "# Release rehearsal",
        "",
        f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC, package `{archive.name}`, sha256",
        f"`{hashlib.sha256(archive.read_bytes()).hexdigest()}`.",
        "",
        "Run in a new folder with a new Python environment on the same Windows account. The failed",
        "update is scripted: the package copy is told to expect a different model digest.",
        "",
        "| Step | Result | Detail |",
        "| --- | --- | --- |",
        *[f"| {n} | {'ok' if g else 'FAILED'} | {d} |" for n, g, d in log],
    ]
    (ROOT / "reports" / "rehearsal.md").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                                   newline="\n")  # fmt: skip
    return 0 if all(g for _, g, _ in log) else 1


if __name__ == "__main__":
    sys.exit(main())
