# Token use, Santiago project

From the archived transcripts (`tools/sessions_digest.py`). One row per session: the main conversation and its subagents. Tokens = input + output + cache writes + cache reads; cache reads are most of it and are billed at about a tenth of fresh input. Weekly-allowance percentages are not in the transcripts.

| Started | Session | Main | Subagents (n) | Output tokens (all) |
|---|---|---|---|---|
| 2026-11-27 | `5bef9496` | 134.2 M | 569.9 M (19) | 2.7 M |
| 2026-11-27 | `c5904faf` | 0.7 M | 0.0 M (4) | 0.0 M |
| 2026-11-28 | `20a8c7d0` | 94.2 M | 610.6 M (30) | 2.8 M |
| 2026-11-28 | `b2cd0fb3` | 0.8 M | 0.0 M (30) | 0.0 M |
| 2026-11-28 | `cce82a2d` | 0.2 M | 0.0 M (29) | 0.0 M |

## By model (whole project)

| Model | API calls | Fresh input | Output | Cache writes | Cache reads | Total |
|---|---|---|---|---|---|---|
| claude-opus-5-5 | 3,654 | 0.0 M | 3.8 M | 13.5 M | 962.9 M | 980.2 M |
| claude-sonnet-5-5 | 1,606 | 0.0 M | 1.5 M | 7.0 M | 294.5 M | 302.9 M |
| claude-fable-5-2 | 273 | 0.0 M | 0.3 M | 1.4 M | 125.7 M | 127.4 M |
| claude-haiku-5-5 | 10 | 0.0 M | 0.0 M | 0.1 M | 0.1 M | 0.2 M |
| **all** | 5,543 | 0.0 M | 5.5 M | 22.0 M | 1,383.2 M | 1,410.7 M |
