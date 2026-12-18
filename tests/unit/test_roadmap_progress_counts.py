"""Pin `counts` boundary behaviour in `scripts/roadmap_progress.py` (issue #197)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"

MINIMAL = """### Phase 0: Example work

- [x] **0.1** First.
"""


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_counts_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_counts_returns_phase_rows_and_readiness_sum_for_a_minimal_checklist() -> None:
    module = load_roadmap_progress()

    rows, readiness = module.counts(MINIMAL)

    assert rows == [
        module.Count("0", "Example work", 1, 1),
        module.Count("Gates", "Gates", 0, 0),
    ]
    assert readiness == module.Count("sum", "sum", 1, 1)


def test_counts_keeps_backlog_out_of_readiness_and_counts_gates() -> None:
    module = load_roadmap_progress()
    text = (
        MINIMAL
        + """
### Phase 9: Backlog

- [ ] **9.1** Someday.

## Gates

- [x] **G1** Met.
- [ ] **G2** Open.
"""
    )

    rows, readiness = module.counts(text)

    assert [row.row() for row in rows] == [
        "| 0 | Example work | 1 | 1 | 100% |",
        "| 9 (backlog) | Backlog | 0 | 1 | 0% |",
        "| Gates | G1 to G2 | 1 | 2 | 50% |",
    ]
    assert readiness == module.Count("sum", "sum", 1, 1)


def test_counts_refuses_text_with_no_phase_heading() -> None:
    module = load_roadmap_progress()

    with pytest.raises(SystemExit, match="no `### Phase N:` heading"):
        module.counts("- [x] **0.1** Orphan.\n")
