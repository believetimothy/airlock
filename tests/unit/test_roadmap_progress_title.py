"""Pin `_title` boundary behaviour in `scripts/roadmap_progress.py` (issue #196)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_title_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_title_strips_a_parenthetical_boundary_suffix() -> None:
    module = load_roadmap_progress()

    assert (
        module._title("Decisions and validation (blocks everything)") == "Decisions and validation"
    )
    assert module._title("Backlog (not counted toward readiness)") == "Backlog"


def test_title_keeps_a_name_without_a_parenthetical() -> None:
    module = load_roadmap_progress()

    assert module._title("Core engine") == "Core engine"
    assert module._title("(Leading group) Core engine") == "(Leading group) Core engine"
