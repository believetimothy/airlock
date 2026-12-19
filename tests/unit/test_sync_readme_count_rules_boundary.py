"""Pin `count_rules` boundary behaviour in `scripts/sync_readme.py` (issue #209)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "sync_readme.py"


def load_sync_readme() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_readme_count_rules_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_count_rules_returns_fallback_when_rules_dir_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load_sync_readme()
    monkeypatch.setattr(module, "RULES_DIR", tmp_path / "missing")

    assert module.count_rules() == 22


def test_count_rules_sums_rules_across_toml_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load_sync_readme()
    rules_dir = tmp_path / "builtin"
    rules_dir.mkdir()
    (rules_dir / "a.toml").write_text(
        '[[rule]]\nid = "one"\n\n[[rule]]\nid = "two"\n', encoding="utf-8"
    )
    (rules_dir / "b.toml").write_text(
        '[[rule]]\nid = "three"\n\n[[rule]]\nid = "four"\n\n[[rule]]\nid = "five"\n',
        encoding="utf-8",
    )
    (rules_dir / "notes.txt").write_text("not a rule file\n", encoding="utf-8")
    monkeypatch.setattr(module, "RULES_DIR", rules_dir)

    assert module.count_rules() == 5
