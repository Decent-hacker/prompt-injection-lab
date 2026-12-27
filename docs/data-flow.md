# Data flow and trust boundaries

```mermaid
flowchart LR
  U[Chat message<br/>untrusted] --> S
  D[Bundled document by ID<br/>untrusted text] --> P[Bounded parser] --> S
  subgraph server[Python service, trusted]
    S[Service<br/>builds all roles] --> A[Model adapter]
    V[Response checks] --> R[Approved text]
    V --> Z[Action policy] --> M[In-memory simulator]
    S --> E[Redacted event sink]
  end
  A -->|loopback only| L[Local model]
  L -->|untrusted output| V
  R --> UI[Plain-text display]
```

## Boundaries

| # | Crossing | Threat | Control in the hardened build |
| --- | --- | --- | --- |
| B1 | User message to service | Direct instructions, oversize input | Length limit, user role only, no caller-supplied roles |
| B2 | Document to service | Embedded instructions, active content | Known IDs, hash check, byte, page and text limits, no scripts or links |
| B3 | Service to model | Secrets in context | No secret in the prompt; loopback origin; approved model and digest |
| B4 | Model to service | Malformed, leaking or steering output | Treated as untrusted; whole reply buffered; strict schema |
| B5 | Proposal to simulator | Unauthorized action | Allowlist, argument schema, server-owned identity, default deny |
| B6 | Service to screen and log | Disclosure, markup | Approved text by fact ID, plain-text display, redacted events |

## What each component can read or change

| Component | Reads | Changes |
| --- | --- | --- |
| UI | Delivered replies | Its own session state |
| Service | Message, parsed document, policy | Bounded session history |
| Document parser | Bundled files listed in the article index | Nothing |
| Model adapter | Built messages | Nothing |
| Model | Built messages | Nothing. Its output is only a proposal. |
| Response checks | Model output, permitted fact IDs | Nothing |
| Action policy | Proposal, server-side user record | Nothing |
| Simulator | Approved proposals | An in-memory list. No mail, files, shell or network. |
| Event sink | IDs, digests, decisions, timings, error category | Redacted JSONL. Never raw text, replies or markers. |
