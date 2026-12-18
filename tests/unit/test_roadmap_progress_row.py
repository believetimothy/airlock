"""Pin `Count.row` boundary behaviour in `scripts/roadmap_progress.py` (issue #193)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_row_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_row_renders_a_boundary_row() -> None:
    module = load_roadmap_progress()

    assert module.Count("0", "Example work", 0, 2).row() == "| 0 | Example work | 0 | 2 | 0% |"
    assert module.Count("0", "Example work", 2, 2).row() == "| 0 | Example work | 2 | 2 | 100% |"


def test_row_renders_a_representative_row() -> None:
    module = load_roadmap_progress()

    count = module.Count("9 (backlog)", "Backlog", 1, 3)

    assert count.row() == "| 9 (backlog) | Backlog | 1 | 3 | 33% |"
