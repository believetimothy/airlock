"""Pin `sync` boundary behaviour in `scripts/sync_readme.py` (issue #216)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "sync_readme.py"


def load_sync_readme() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_readme_sync_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_readme(module: ModuleType, tmp_path: Path) -> Path:
    readme = tmp_path / "README.md"
    table = module.generate_metrics_table(10, 2, 1)
    readme.write_text(
        f"intro {table} mid {module.PROSE_START}10 tests in CI{module.PROSE_END} end\n",
        encoding="utf-8",
    )
    return readme


def point_module_at(module: ModuleType, tmp_path: Path) -> None:
    module.DATA_DIR = tmp_path / "data"
    module.README_PATH = prepare_readme(module, tmp_path)
    module.count_tests = lambda: 10
    module.count_rules = lambda: 2
    module.count_families = lambda: 1


def test_sync_check_passes_on_current_files(tmp_path: Path) -> None:
    module = load_sync_readme()
    point_module_at(module, tmp_path)
    assert module.sync(check=False) is True

    assert module.sync(check=True) is True


def test_sync_check_fails_on_stale_readme(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = load_sync_readme()
    point_module_at(module, tmp_path)
    module.README_PATH.write_text(
        f"{module.METRICS_START}\nstale\n{module.METRICS_END}\n",
        encoding="utf-8",
    )

    assert module.sync(check=True) is False
    captured = capsys.readouterr()
    assert "README.md: metrics table is stale" in captured.err
