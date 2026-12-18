"""Pin `count_tests` boundary behaviour in `scripts/sync_readme.py` (issue #212)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "sync_readme.py"


def load_sync_readme() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_readme_count_tests_boundary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_count_tests_returns_collected_count(monkeypatch: pytest.MonkeyPatch) -> None:
    module = load_sync_readme()
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_kwargs: Any) -> Any:
        calls.append(cmd)
        return type("Result", (), {"stdout": "1524/1530 tests collected in 0.42s\n"})()

    monkeypatch.setattr(
        module.shutil, "which", lambda name: "/usr/bin/pytest" if name == "pytest" else None
    )
    monkeypatch.setattr(module.subprocess, "run", fake_run)

    assert module.count_tests() == 1524
    assert calls and calls[0][0] == "pytest"


def test_count_tests_subtracts_skipped_from_fallback_collection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_sync_readme()
    results = iter(
        [
            type("Result", (), {"stdout": "no summary here\n"})(),
            type("Result", (), {"stdout": "40 tests collected in 0.1s\n5 skipped\n"})(),
        ]
    )

    monkeypatch.setattr(
        module.shutil, "which", lambda name: "/usr/bin/pytest" if name == "pytest" else None
    )
    monkeypatch.setattr(module.subprocess, "run", lambda *_args, **_kwargs: next(results))

    assert module.count_tests() == 35


def test_count_tests_falls_back_when_pytest_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_sync_readme()
    monkeypatch.setattr(module.Path, "is_file", lambda _self: False)
    monkeypatch.setattr(module.shutil, "which", lambda _name: None)

    assert module.count_tests() == module.FALLBACK_TEST_COUNT == 828
