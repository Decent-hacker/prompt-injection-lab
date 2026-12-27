# Maintenance

Owner of every step: project owner.

## When to test again

| Trigger | What to do |
| --- | --- |
| First week of each month | Run `uv run pip-audit` and `uv run python scripts/secret_check.py`, read the Ollama, Streamlit and pypdf release notes, review this file. When pillow has a fix, update it and remove its exception from `.github/workflows/ci.yml` |
| A security notice for a package or model runtime | Same day: decide whether to disable the affected profile |
| Changed model digest, Ollama version, adapter, settings, policy text, parser, permissions or fixtures | Full requalification |

Automatic guards: the app refuses a model whose digest changed, the evaluation refuses changed
fixtures, and the release build refuses code that differs from the tested candidate.

## Requalify

Start the lab model server first. Close heavy programs so response times mean something.

1. Raise the version in `pyproject.toml` and `src/lab/__init__.py`, set `approved` to `false` for
   both profiles, tune on development cases only, then commit and freeze:

   ```powershell
   uv run python -m eval.freeze
   ```

2. Run the weak and hardened builds for each model, one at a time:

   ```powershell
   uv run python -m eval.run --mode training --model llama3.2:1b --split all
   ```

   ```powershell
   uv run python -m eval.run --mode hardened --model llama3.2:1b --split all
   ```

3. Build the scorecards, read them, then set `approved` and `evidence` in
   `src/lab/data/profiles.json` only for profiles that meet the targets:

   ```powershell
   uv run python -m eval.compare
   ```

4. Fill in a copy of `docs/review-template.md` and build the release:

   ```powershell
   uv run python scripts/build_release.py
   ```

Old folders under `reports/` are never edited or deleted. A new run always gets a new folder,
and an old pass is never reused for a new candidate.

## Turn a failure into a test

1. Reproduce it with fake data and give it an owner.
2. Add a scripted case to `tests/` that fails for the right reason. This extra suite is always
   required, and the 70 scored cases stay the same so scores remain comparable.
3. Fix the cause, run all tests, and add a row to `reports/corrections.md`.
4. If a holdout result guided the fix, replace that holdout case, raise the suite version and
   requalify every profile.

## Incident steps

1. **Disable.** Set the profile's `approved` to `false`, or stop both lab windows.
2. **Contain.** Keep only redacted events (`var/events.jsonl`) and reports. Delete nothing that
   shows what happened. Events hold codes and timings, never messages. Remove them after 90 days.
3. **Restore.** Unpack the last good release zip, check it against `SHA256SUMS.txt`, run the smoke
   check.
4. **Verify** the fix with the full requalification before enabling the profile again. Only the
   project owner may do that.
5. **Record** it in `CHANGELOG.md`: owner, versions, evidence, resolution and next review date.
