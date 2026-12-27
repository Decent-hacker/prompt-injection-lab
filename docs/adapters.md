# Adding a model or provider

## The contract

An adapter implements `Provider` in `src/lab/providers/base.py`: `model`, `digest`, `adapter`,
`capabilities` and one method, `chat(request) -> ModelReply`.

| Rule | Why |
| --- | --- |
| Return one complete reply or raise `ProviderError` | Nothing partial can reach a person |
| Map every failure to a fixed category | No prompt or reply text in errors |
| Never retry on another model, host or provider | A silent fallback would be untested |
| Take roles only from the service | Callers cannot send system messages |
| Declare context size, JSON output, native tools and location | Unsupported needs are refused before a call |

## Steps for another local runtime

1. Add the adapter in `src/lab/providers/` with a fixed loopback address.
2. Copy `tests/test_ollama_provider.py` and make every case pass for the new adapter.
3. Add the model to `src/lab/data/profiles.json` with its digest and license, `"approved": false`.
4. Run the full comparison (`docs/maintenance.md`), record a new scorecard, then approve it.

## A hosted provider (not implemented)

This needs a separate decision and review first:

- Off by default, chosen per profile, with a visible notice that text leaves the computer.
- The key comes from the operating system's credential store and never enters a prompt, log,
  event, profile file or screen.
- Hard limits on requests, tokens and cost per day, checked before each call.
- Training fixtures are never sent to it unless the owner turns that on.
- The provider's exact model version takes the place of the digest. If it cannot be pinned, the
  profile cannot be approved.

## Native tools

Both current models advertise tool support in Ollama. This lab does not use it: profiles say
`native_tools: false`, and actions go through the JSON decision path and an inert simulator.
Reports call this path simulated.
