"""Pin `replace_block` boundary behaviour in `scripts/roadmap_progress.py` (issue #199)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_replace_block_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_replace_block_handles_adjacent_empty_markers() -> None:
    module = load_roadmap_progress()
    text = f"head{module.START}{module.END}tail"
    body = "| Phase | Name | Done | Total | Progress |"

    result = module.replace_block(text, body)

    assert result == f"head{module.START}\n{body}\n{module.END}tail"


def test_replace_block_replaces_existing_body_and_keeps_surrounding_text() -> None:
    module = load_roadmap_progress()
    text = f"before\n{module.START}\nold table\n{module.END}\nafter\n"
    body = "new table\nsecond line"

    result = module.replace_block(text, body)

    assert result == f"before\n{module.START}\n{body}\n{module.END}\nafter\n"
