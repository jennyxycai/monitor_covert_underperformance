# monitor/core

Code every monitor version shares. Details: [docs/03-monitor-design.md](../../docs/03-monitor-design.md).

| File | What it holds |
|---|---|
| `schema.py` | `Run`, `Turn`, `ToolCall`, `EvalLabels`: one agent episode, with eval-only labels kept apart |
| `views.py` | `MonitorView` and `to_view`: what a monitor may see. Drops labels and the system prompt; implements the four information-access conditions and framing-word masking |
| `slicing.py` | `SliceCandidate` and `twin_candidates`: slices by tags, each paired with its twins under the other framing |
| `stats.py` | Paired sign-flip and two-sample permutation tests, bootstrap CIs, Benjamini-Hochberg, one-sided CUSUM. numpy only, seeded |
| `alert.py` | `AlertRule` (proposal defaults: 25 runs, 3 points, FDR 5%) and `evaluate_slices`, which returns one `SliceResult` per slice |
| `pipeline.py` | `RunScorer` protocol and `CrossRunMonitor` = scorer + candidates + alert rule |

Sign convention: gap = reference mean minus slice mean, in rubric points. Positive means the slice scores lower.
