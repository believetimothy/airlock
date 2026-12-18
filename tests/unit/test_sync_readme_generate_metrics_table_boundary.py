"""Pin `generate_metrics_table` boundary behaviour in `scripts/sync_readme.py` (issue #213)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "sync_readme.py"


def load_sync_readme() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_readme_metrics_table_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generate_metrics_table_zero_counts() -> None:
    module = load_sync_readme()

    table = module.generate_metrics_table(0, 0, 0)

    assert table.startswith(module.METRICS_START + "\n")
    assert table.endswith(module.METRICS_END)
    assert "| Indicator | Value | Source |" in table
    assert "| Test Suite | **0 passing** | `python -m pytest` |" in table
    assert "| Builtin Rules | **0 verified** across 0 families | `rules/builtin` |" in table


def test_generate_metrics_table_representative_counts() -> None:
    module = load_sync_readme()

    table = module.generate_metrics_table(1535, 30, 9)

    assert "| Test Suite | **1535 passing** | `python -m pytest` |" in table
    assert "| Builtin Rules | **30 verified** across 9 families | `rules/builtin` |" in table
    assert "| Runtime Dependencies | **0 external dependencies** | `pyproject.toml` |" in table
    assert "| Scanning Modes | **`full` / `pr` / `diff`** | CLI specification |" in table
