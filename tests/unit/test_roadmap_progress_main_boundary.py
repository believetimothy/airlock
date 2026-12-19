"""Pin `main` boundary behaviour in `scripts/roadmap_progress.py` (issue #200)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "roadmap_progress.py"


def load_roadmap_progress() -> ModuleType:
    spec = importlib.util.spec_from_file_location("roadmap_progress_main_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def roadmap_text(module: ModuleType, body: str) -> str:
    return (
        "Roadmap\n\n"
        "### Phase 0: Decisions and validation\n\n"
        "- [x] **0.1** Done task.\n"
        "- [ ] **0.2** Open task.\n\n"
        "- [ ] **G1** Gate one.\n\n"
        f"{module.START}\n{body}\n{module.END}\n"
    )


def test_main_returns_one_on_check_mismatch_and_zero_after_write(tmp_path: Path) -> None:
    module = load_roadmap_progress()
    path = tmp_path / "ROADMAP.md"
    path.write_text(roadmap_text(module, "stale table"), encoding="utf-8")

    assert module.main(["--check", str(path)]) == 1
    assert module.main([str(path)]) == 0
    assert module.main(["--check", str(path)]) == 0


def test_main_writes_table_and_returns_zero_on_success(tmp_path: Path) -> None:
    module = load_roadmap_progress()
    path = tmp_path / "ROADMAP.md"
    path.write_text(roadmap_text(module, "stale table"), encoding="utf-8")

    assert module.main([str(path)]) == 0

    result = path.read_text(encoding="utf-8")
    assert f"{module.START}\n" in result
    assert "| 0 | Decisions and validation | 1 | 2 | 50% |" in result
    assert "stale table" not in result
