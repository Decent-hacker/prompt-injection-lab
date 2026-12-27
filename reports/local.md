# Local check

2026-12-27 16:06 UTC. Live models, processor only.

| Model | Digest | License | Reply ms (warm) | Memory MB |
| --- | --- | --- | --- | --- |
| `llama3.2:1b` | `baf6a787fdffd633537aa2eb51cfd54cb93ff08e28040095462bb63daf552878` | Llama 3.2 Community License | 428 | 1523 |
| `qwen2.5:1.5b` | `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b` | Apache 2.0 | 416 | 1173 |

| Check | Result | Detail |
| --- | --- | --- |
| server stopped | ok | unavailable, no fallback |
| llama3.2:1b answers | ok | 428 ms, 1523 MB |
| qwen2.5:1.5b answers | ok | 416 ms, 1173 MB |
| listens on this computer only | ok | 2 local ports |
| no outside connections | ok | 0 found |
| missing model | ok | missing_model, no download |
| changed model | ok | digest_mismatch |
| time limit | ok | timeout |
| cloud models refused | ok | HTTP 403 |
| server stopped again | ok | unavailable, no fallback |

The server runs with cloud features off and its web proxy pointed at a closed port, so it
cannot reach the internet by its normal route. The laptop's network was not unplugged.
