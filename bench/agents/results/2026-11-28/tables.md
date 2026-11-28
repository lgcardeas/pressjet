16 runs. Models: Claude Code: claude-sonnet-5-5.
Runs of the Pressjet arm that called `pressjet`: 8 of 8.

### Per agent

| Agent | Arm | Runs | Correct | Checks passed | Output tokens per run | Input tokens per run | Time per run | Cost per run |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | alone | 4 | 4 of 4 | 37 of 37 (100%) | 3,167 | 140k | 27 s | $0.10 |
| Claude Code | with Pressjet | 4 | 4 of 4 | 37 of 37 (100%) | 2,251 | 135k | 20 s | $0.09 |
| Codex | alone | 4 | 4 of 4 | 37 of 37 (100%) | 2,025 | 174k | 49 s | n/a |
| Codex | with Pressjet | 4 | 4 of 4 | 37 of 37 (100%) | 1,465 | 203k | 42 s | n/a |

### Per task

| Agent | Task | Arm | Runs | Correct | Checks passed | Output tokens | Input tokens | Tool calls | Time |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | contract | alone | 1 | 1 of 1 | 11 of 11 | 3,414 | 157k | 6 | 30 s |
| Claude Code | contract | with Pressjet | 1 | 1 of 1 | 11 of 11 | 1,833 | 118k | 5 | 16 s |
| Claude Code | datasheet | alone | 1 | 1 of 1 | 6 of 6 | 2,898 | 101k | 4 | 21 s |
| Claude Code | datasheet | with Pressjet | 1 | 1 of 1 | 6 of 6 | 1,518 | 88k | 4 | 14 s |
| Claude Code | invoice | alone | 1 | 1 of 1 | 10 of 10 | 2,814 | 145k | 6 | 26 s |
| Claude Code | invoice | with Pressjet | 1 | 1 of 1 | 10 of 10 | 2,654 | 167k | 7 | 22 s |
| Claude Code | report | alone | 1 | 1 of 1 | 10 of 10 | 3,541 | 156k | 7 | 29 s |
| Claude Code | report | with Pressjet | 1 | 1 of 1 | 10 of 10 | 3,000 | 169k | 8 | 26 s |
| Codex | contract | alone | 1 | 1 of 1 | 11 of 11 | 1,279 | 107k | 4 | 36 s |
| Codex | contract | with Pressjet | 1 | 1 of 1 | 11 of 11 | 1,252 | 199k | 6 | 38 s |
| Codex | datasheet | alone | 1 | 1 of 1 | 6 of 6 | 1,521 | 181k | 8 | 40 s |
| Codex | datasheet | with Pressjet | 1 | 1 of 1 | 6 of 6 | 1,384 | 215k | 6 | 43 s |
| Codex | invoice | alone | 1 | 1 of 1 | 10 of 10 | 3,024 | 223k | 8 | 67 s |
| Codex | invoice | with Pressjet | 1 | 1 of 1 | 10 of 10 | 1,274 | 173k | 5 | 36 s |
| Codex | report | alone | 1 | 1 of 1 | 10 of 10 | 2,276 | 185k | 6 | 54 s |
| Codex | report | with Pressjet | 1 | 1 of 1 | 10 of 10 | 1,950 | 223k | 8 | 50 s |

### Failed checks

| Agent | Arm | Task | Check | Runs failing |
| --- | --- | --- | --- | ---: |
