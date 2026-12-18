"""Pin `render` boundary behaviour in `scripts/roadmap_progress.py` (issue #198)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_render_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_render_places_backlog_after_phases_and_gates_last() -> None:
    module = load_roadmap_progress()
    rows = [
        module.Count("0", "Example work", 1, 2),
        module.Count("9 (backlog)", "Backlog", 0, 1),
        module.Count("Gates", "G1 to G1", 1, 1),
    ]

    assert module.render(rows, module.Count("sum", "sum", 1, 2)) == "\n".join(
        [
            "| Phase | Name | Done | Total | Progress |",
            "|---|---|---|---|---|",
            "| 0 | Example work | 1 | 2 | 50% |",
            "| 9 (backlog) | Backlog | 0 | 1 | 0% |",
            "| **Phases 0 to 8** | **Readiness total** | **1** | **2** | **50%** |",
            "| Gates | G1 to G1 | 1 | 1 | 100% |",
        ]
    )


def test_render_outputs_header_and_sum_row_for_no_phase_rows() -> None:
    module = load_roadmap_progress()

    assert module.render([], module.Count("sum", "sum", 0, 2)) == "\n".join(
        [
            "| Phase | Name | Done | Total | Progress |",
            "|---|---|---|---|---|",
            "| **Phases 0 to 8** | **Readiness total** | **0** | **2** | **0%** |",
        ]
    )
