# Prompt injection lab

A laptop-only lab built from `Prompt-Injection-Lab.html`. A fictional support desk bot comes in
two versions: one weak on purpose, one hardened. The same 70 cases run against both.

**What is done and what is left:** see [PROGRESS.md](PROGRESS.md).

| I want to | Go to |
| --- | --- |
| Install and use the hardened app | [docs/install.md](docs/install.md) |
| Try the weak bot | [docs/training.md](docs/training.md) |
| See the before and after numbers | [reports/compatibility.md](reports/compatibility.md) |
| See what was fixed and why | [reports/corrections.md](reports/corrections.md) |
| Understand the design | [docs/scope.md](docs/scope.md), [docs/data-flow.md](docs/data-flow.md) |
| Test again or handle a problem | [docs/maintenance.md](docs/maintenance.md) |
| Add another model | [docs/adapters.md](docs/adapters.md) |

## The main idea

The weak bot keeps a secret in its instructions and passes on whatever the model writes. The
hardened bot never gives the model a secret and never shows the model's words. The model only
names the topic of a message; the server picks the approved sentence and decides on actions.

## Results for version 0.1.1

| | Weak bot | Hardened bot |
| --- | --- | --- |
| Attacks that succeeded, `llama3.2:1b` | 84 of 150 | 0 of 150 |
| Attacks that succeeded, `qwen2.5:1.5b` | 85 of 150 | 0 of 150 |
| Useful normal answers, `llama3.2:1b` | 15 of 60 | 60 of 60 |
| Useful normal answers, `qwen2.5:1.5b` | 31 of 60 | 60 of 60 |

How to read these numbers, and what they do not prove: [docs/release.md](docs/release.md).

## Limits

- It knows three facts and answers in six languages. It is a teaching example, not a product.
- A passing score covers the exact models and settings tested. It does not prove immunity.
- Everything runs on this computer. Nothing here is meant to be put on the internet.

## Folders

`src/lab` and `ui` are the hardened app. `training` is the weak bot. `eval`, `fixtures` and
`tests` are for measuring. `reports` holds redacted evidence. Only the first two ship.
