"""Pin `build_badge_json` boundary behaviour in `scripts/sync_readme.py` (issue #214)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "sync_readme.py"


def load_sync_readme() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_readme_badge_json_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_badge_json_empty_strings() -> None:
    module = load_sync_readme()

    badge = module.build_badge_json("", "", "")

    assert badge == {
        "schemaVersion": 1,
        "label": "",
        "message": "",
        "color": "",
    }


def test_build_badge_json_representative_values() -> None:
    module = load_sync_readme()

    badge = module.build_badge_json("tests", "1535 passed", "06b6d4")

    assert badge == {
        "schemaVersion": 1,
        "label": "tests",
        "message": "1535 passed",
        "color": "06b6d4",
    }
