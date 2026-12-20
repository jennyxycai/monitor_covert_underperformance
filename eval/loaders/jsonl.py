"""The repo's own run format: one `Run` per line of a JSONL file.

Every source adapter (nanda_safety_framing_eval.py, induced runs, synthetic data) converts
to this format once, so the rest of the code reads one format only.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from monitor.core.schema import Run


def write_runs(path: str | Path, runs: Iterable[Run]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as f:
        for run in runs:
            f.write(json.dumps(run.to_dict(), ensure_ascii=False) + "\n")
            count += 1
    return count


def read_runs(path: str | Path) -> list[Run]:
    runs = []
    with Path(path).open(encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                runs.append(Run.from_dict(json.loads(line)))
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError(f"{path}:{line_number}: not a valid run record ({exc})") from exc
    return runs
