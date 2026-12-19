"""Pin `_checked_config_path` boundary behaviour in `src/airlock/cli.py` (issue #232).

`tests/unit/test_cli_config_path.py` drives the two obvious escapes (an absolute path and `../`)
and a symlink out of the tree through `main`. These cases call the function directly and cover
what it leaves open: the value comes back unchanged, a path that resolves to the repository root
itself is still inside, and the lexical check in `require_repo_path` is a separate gate from the
resolve check. An empty value, a `..` segment that lands back inside the tree and a backslash all
resolve inside the repository, so only the lexical check refuses them.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from airlock.cli import UsageError, _checked_config_path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "sub").mkdir(parents=True)
    (root / "airlock.toml").write_text("version = 1\n", encoding="utf-8")
    return root


@pytest.mark.parametrize(
    "value",
    [
        "airlock.toml",
        "sub/policy.toml",  # a path that does not exist yet is not this function's concern
        "missing.toml",
        ".",  # resolves to the repository root, which is inside it
        "..config.toml",  # starts with two dots but is not a `..` segment
        "sub/.hidden",
    ],
)
def test_a_path_inside_the_repository_is_returned_unchanged(repo: Path, value: str) -> None:
    assert _checked_config_path(repo, value, "--config") == value


def test_a_relative_repo_argument_is_resolved_before_the_check(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(repo.parent)

    assert _checked_config_path(Path("repo"), "airlock.toml", "--config") == "airlock.toml"


def test_a_symlink_that_stays_inside_is_accepted(repo: Path) -> None:
    (repo / "linked.toml").symlink_to("airlock.toml")

    assert _checked_config_path(repo, "linked.toml", "--config") == "linked.toml"


def test_a_symlink_to_the_repository_root_is_accepted(repo: Path) -> None:
    (repo / "self").symlink_to(repo, target_is_directory=True)

    assert _checked_config_path(repo, "self", "--wasm-manifest") == "self"


def test_a_symlink_that_leaves_the_repository_is_refused(repo: Path) -> None:
    outside = repo.parent / "outside.toml"
    outside.write_text("version = 1\n", encoding="utf-8")
    (repo / "escape.toml").symlink_to(outside)

    with pytest.raises(UsageError) as caught:
        _checked_config_path(repo, "escape.toml", "--config")

    assert str(caught.value) == (
        f"--config path 'escape.toml' must resolve inside repository {repo.resolve()}"
    )


def test_a_symlinked_directory_that_leaves_the_repository_is_refused(repo: Path) -> None:
    elsewhere = repo.parent / "elsewhere"
    elsewhere.mkdir()
    (repo / "linkdir").symlink_to(elsewhere, target_is_directory=True)

    with pytest.raises(UsageError, match="must resolve inside repository"):
        _checked_config_path(repo, "linkdir/policy.toml", "--config")


@pytest.mark.parametrize("value", ["../outside.toml", "/etc/airlock.toml", "sub/../../outside"])
def test_a_lexical_escape_is_refused_naming_the_flag_and_the_value(repo: Path, value: str) -> None:
    with pytest.raises(UsageError) as caught:
        _checked_config_path(repo, value, "--wasm-manifest")

    assert str(caught.value) == (
        f"--wasm-manifest path {value!r} must resolve inside repository {repo.resolve()}"
    )


@pytest.mark.parametrize(
    "value",
    [
        "",  # root / "" is the repository root
        "sub/../airlock.toml",  # normalises to a file inside the tree
        "sub\\policy.toml",  # a plain file name on POSIX, a separator on Windows
    ],
)
def test_a_value_that_resolves_inside_but_is_not_repo_relative_is_refused(
    repo: Path, value: str
) -> None:
    with pytest.raises(UsageError, match="must resolve inside repository"):
        _checked_config_path(repo, value, "--config")


def test_the_refusal_is_a_usage_error_chained_to_the_path_error(repo: Path) -> None:
    with pytest.raises(UsageError) as caught:
        _checked_config_path(repo, "../x", "--config")

    assert isinstance(caught.value.__cause__, ValueError)
    assert not isinstance(caught.value.__cause__, UsageError)
