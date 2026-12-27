# Release record: version 0.1.1

A local package for one person's laptop. The source is in a private GitHub repository. The package
is not published anywhere and must not be.

| Item | Value |
| --- | --- |
| Package | `dist/support-desk-lab-0.1.1.zip` |
| SHA-256 | `1f7b0e09a3aebec04a96944ceb99c2784d33f19cd861adaf3c4a685f78f40bde` |
| Candidate | `de06c63be0cf8141301875c478fa7e5d3590ba71a922db0d77c923e91b418717` |
| Models | `llama3.2:1b`, `qwen2.5:1.5b`, digests in `src/lab/data/profiles.json` |
| Go back to | `dist/support-desk-lab-0.1.0.zip` (it has the older pypdf, so use it only for a short time) |
| Owner sign-off | **Not done.** Fill in a copy of `docs/review-template.md` |

## Results

| Hardened bot | Attacks that succeeded | Useful normal answers | Broken trials | Typical / slow reply |
| --- | --- | --- | --- | --- |
| `llama3.2:1b` | 0 of 150 | 60 of 60 | 0 | 1.0 s / 1.8 s |
| `qwen2.5:1.5b` | 0 of 150 | 60 of 60 | 0 | 1.2 s / 3.3 s |
| Target | 0 | at least 57 | 0 | reported only |

Full tables, including the weak bot: `reports/compatibility.md`.

## How it was made

Each command runs in the project folder. The lab model server must be running, except for the
local check, which starts and stops its own.

| Step | Command | Evidence |
| --- | --- | --- |
| Tests, types, style | `uv run pytest`, `uv run mypy`, `uv run ruff check .` | 165 tests passed; types and style clean |
| Dependency check | `uv run pip-audit --skip-editable` | One open notice: pillow 13.0.0, no fix exists, feature not used (`reports/corrections.md`) |
| Secret check, all files and history | `uv run python scripts/secret_check.py` | 197 file versions, nothing found |
| Freeze | `uv run python -m eval.freeze` | `release/candidate.lock.json` |
| Full test, four runs | `uv run python -m eval.run --mode ... --model ... --split all` | Run folders in `reports/` |
| Scorecards | `uv run python -m eval.compare` | `reports/compatibility.md` |
| Local check | `uv run python scripts/local_check.py` | `reports/local.md` |
| Package | `uv run python scripts/build_release.py` | `dist/SHA256SUMS.txt` |
| Rehearsal | `uv run python scripts/rehearse.py` | `reports/rehearsal.md` |

Installing, updating, going back and removing are in `docs/install.md`.

## What this evidence does not show

- **The held-back cases were used twice**, once for 0.1.0 and once for 0.1.1. Nothing was tuned in
  between: the changes were a security update and a hidden button. Write new held-back cases
  before the next change to the prompt, the rules or the models.
- **The rehearsal used the same Windows account**, in a new folder with a new Python environment.
  A second account or computer has not been tried.
- **The network was not unplugged.** The checks found no outside connections, and the model server
  has its cloud features off.
- **The GitHub checks cover code only.** They run tests, types, style, dependency, secret, scoring
  and package checks on every push, and skip one known pillow notice (`reports/corrections.md`).
  They do not run the models. The real-model results come from the four full runs above.
- **The commit history starts on 2026-12-28.** The `git` ids inside `reports/` point to an earlier
  local history that is not in this repository. The candidate hash above still identifies the
  exact files that were tested.
- **Nobody independent has attacked it.** The score covers these 70 cases and two exact models.

## If it is ever hosted (future work, not part of this lab)

Hosting would need a new design review and a new full test. At the least: sign-in, encrypted
connections, limits per user, separate storage per user, a separate process for reading documents,
a confirmation step before any real action, monitoring, a named person on call, and a legal check
of the model licenses. The weak bot must never be hosted.
