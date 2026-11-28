# Default versus instructed template reuse

Arithmetic means per assigned session, default → guided. Each condition has three attempts per cell. The default observations come from the [primary study](../2026-11-28-matched/README.md).

| Agent | Pages | Verified out of 3 | Input | Fresh input | Output | Output saved | Seconds | CLI USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | 1 | 3 → 3 | 91,218 → 73,245 | 7,600 → 7,390 | 850 → 362 | 57.4% | 11.3 → 8.7 | 0.0472 → 0.0398 |
| Claude Code | 200 | 3 → 3 | 92,287 → 80,981 | 7,985 → 8,174 | 906 → 613 | 32.3% | 11.5 → 12.1 | 0.0494 → 0.0461 |
| Codex | 1 | 3 → 3 | 97,092 → 88,774 | 8,516 → 9,542 | 837 → 532 | 36.5% | 26.4 → 18.7 | — → — |
| Codex | 200 | 3 → 3 | 126,810 → 108,248 | 12,719 → 10,968 | 875 → 622 | 28.9% | 27.9 → 20.4 | — → — |

Audited successful template invocations in 12/12 guided attempts. Raw totals include cached input. The public CSV and individual events preserve the provider's counters.
