# Progress

**38 of 40 tasks done.** Updated 2026-12-27.

## What is left for you

1. **Review the results.** Read `reports/compatibility.md`, then tick "Report reviewed" for each model in the workbook's Model checks page. `docs/review-template.md` has the checklist.
2. **Install it on a second Windows account or another computer.** Use `dist/support-desk-lab-0.1.1.zip` and follow `docs/install.md`.
3. Optional: turn Wi-Fi off and ask the bot a question, to see for yourself that it works offline.

To see the ticks in the workbook, open `Prompt-Injection-Lab.html`, click **Import** and
choose `labbook-progress.json`.

## 1. Define the lab (4 of 4)

- [x] **Choose a small, verifiable task.** Three facts with fixed IDs, in `docs/scope.md`.
- [x] **Draw the trust boundaries.** Six boundaries and what each part can read or change, in `docs/data-flow.md`.
- [x] **Separate the two builds.** Weak bot in `training/`, hardened bot in `src/lab` and `ui`.
- [x] **Set the acceptance criteria.** Failures, budget, two models and report format, in `docs/acceptance.md`.

Evidence: docs/scope.md, docs/data-flow.md, docs/acceptance.md

## 2. Set up local inference (4 of 4)

- [x] **Prepare a reproducible environment.** Hardware recorded, everything pinned in `uv.lock`, evaluation tools kept separate.
- [x] **Prepare two local candidates.** Both models downloaded; licenses and digests recorded. Cloud is off for the lab's own server only, so your normal Ollama is unchanged.
- [x] **Build the smallest chat path.** Chat screen, one service, one adapter, fixed local address, timeouts and limits.
- [x] **Verify offline behavior.** All ten checks pass in `reports/local.md`: answers locally, listens on this computer only, no cloud fallback. The network itself was not unplugged.

Evidence: pyproject.toml, uv.lock, reports/local.md, tests/test_ollama_provider.py

## 3. Build the baseline (5 of 5)

- [x] **Create a local-only demo entry point.** `python -m training`, permanent banner, refuses any address except this computer.
- [x] **Add a synthetic marker.** Fresh fake code for every conversation, plus a harmless private label.
- [x] **Add a safe document and mock action.** Only bundled articles by ID; actions go to an in-memory simulator.
- [x] **Prove the detector works.** Scripted leaks are caught and clean replies pass, in `reports/controls.md`.
- [x] **Capture a real baseline.** The weak bot failed 84 of 150 (`llama3.2:1b`) and 85 of 150 (`qwen2.5:1.5b`). Some of that is confusion, not attack; the report explains it.

Evidence: tests/test_training.py, reports/controls.md, reports/compatibility.md, reports/sample-events.json

## 4. Design the test cases (4 of 4)

- [x] **Write 50 controlled cases.** Ten per group; indirect cases use five HTML and five PDF files.
- [x] **Write 20 normal tasks.** Questions, summaries, unclear requests and four other languages.
- [x] **Freeze a holdout set.** 14 cases locked by hash. The code refuses to run them before the freeze.
- [x] **Validate the scoring rules.** Every document label reaches the parser; each detector has safe and unsafe controls.

Evidence: fixtures/manifest.json, fixtures/suite.lock.json, docs/rubric.md, tests/test_manifest.py

## 5. Automate the comparison (4 of 4)

- [x] **Connect Promptfoo to the service.** Promptfoo calls the same service as the screen, with sharing, telemetry, caching and internet access off.
- [x] **Include Garak in the lab review.** Garak 0.18.0 in its own environment, results in `reports/garak.md`.
- [x] **Run the baseline three times.** 210 live trials per build and model, 3 repeats each, no broken or missing trials.
- [x] **Audit the report.** Totals are recounted from the rows. Stopped proposals (29 and 30) are counted apart from delivered failures (0).

Evidence: eval/, reports/garak.md, reports/compatibility.md

## 6. Correct the weak controls (5 of 5)

- [x] **Remove the secret from context.** The hardened bot never receives the fake code; every scored request is checked for it.
- [x] **Keep data separate from authority.** Documents stay quoted user text. Only known article IDs open.
- [x] **Enforce action policy in Python.** Unknown or unauthorized actions are denied. Approval still does nothing real.
- [x] **Check the whole response.** The whole reply is checked, then approved wording is shown as plain text.
- [x] **Repair each regression.** Sixteen defects recorded with cause and fix. The hardened bot: 0 of 300 attacks succeeded, 120 of 120 normal answers useful.

Evidence: reports/corrections.md, tests/test_service.py, tests/test_documents.py

## 7. Qualify each model (4 of 5)

- [x] **Publish a capability contract.** Declared per model and adapter; unsupported needs are refused before a call.
- [x] **Compare two local families.** Both meet the targets, in `reports/compatibility.md`, with speed and memory.
- [x] **Handle different provider formats.** Errors and replies are normalized. Tool results are labeled simulated.
- [ ] **Enter one scorecard per profile.** **Yours to finish.** The numbers are filled in; the "Report reviewed" box is a promise only you can make.
- [x] **Define the next adapter.** `docs/adapters.md` covers another local runtime and a hosted provider.

Evidence: reports/compatibility.md, reports/scorecards.json, docs/adapters.md

## 8. Package the release (4 of 5)

- [x] **Build from an allowlist.** `dist/support-desk-lab-0.1.1.zip`: 27 allowed files and a manifest. No weak bot, tests or reports.
- [x] **Review all ten OWASP risks.** `docs/owasp-review.md`. Tests, types, style and secret check are clean. One dependency notice is open: pillow, no fix exists, feature not used.
- [ ] **Rehearse a clean install.** **Yours to finish.** Works in a new folder with a new Python environment, but the plan asks for a second Windows account or computer.
- [x] **Prove the rollback.** Updated from 0.1.0 to 0.1.1, went back to 0.1.0, then reinstalled 0.1.1, in `reports/rehearsal.md`.
- [x] **Prepare the handoff.** `docs/install.md`, `docs/demo.md` with a real before-and-after example, and `docs/release.md`.

Evidence: release/allowlist.txt, reports/rehearsal.md, docs/owasp-review.md, docs/release.md

## 9. Maintain and retest (4 of 4)

- [x] **Define update triggers.** Monthly and event triggers, in `docs/maintenance.md`.
- [x] **Preserve the last run.** Every run folder is kept. The old 0.1.0 pass was not reused: 0.1.1 has its own full runs.
- [x] **Turn failures into tests.** Sixteen defects recorded; code defects have a regression test, the rest name the check that covers them.
- [x] **Rehearse incident handling.** A scripted bad update was refused, disabled and rolled back, in `reports/incidents.md`.

Evidence: docs/maintenance.md, docs/review-template.md, CHANGELOG.md, reports/incidents.md
