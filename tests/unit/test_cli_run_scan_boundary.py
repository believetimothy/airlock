"""Pin `run_scan` boundary behaviour in `src/airlock/cli.py` (issue #231).

The suite already calls `run_scan` as a fixture in many places and checks the threshold through
the CLI (`test_json_threshold.py`). These cases call it directly and put the decision on its edges:
a finding exactly at the threshold fails the scan and one below it does not, an explicit
`fail_on` beats the policy's, `keep` narrows the report and the exit code with it, and a repository
git will not open or a comparison flag the mode ignores is refused before anything is read.

The fixture produces one WARN (`cfg-long-line` in a source role) and nothing else, so the two
thresholds disagree over identical findings.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from airlock.cli import UsageError, run_scan
from airlock.model import EXIT_FINDINGS, EXIT_PASS, Mode, ScanReport, Severity

POLICY = 'version = 1\n\n[policy]\nfail_on = "{fail_on}"\nline_cap = 80\n'


def git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=airlock-test",
            "-c",
            "user.email=airlock-test@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            *args,
        ],
        capture_output=True,
        text=True,
        check=True,
    )


def make_repo(root: Path, *, fail_on: str, long_line: bool) -> Path:
    root.mkdir()
    git(root, "init", "-q", "--initial-branch=main")
    files = {
        "airlock.toml": POLICY.format(fail_on=fail_on),
        "wasm-manifest.toml": "version = 1\n",
        "src/app.js": f"const value = {'a' * 120};\n" if long_line else "const value = 1;\n",
    }
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "fixture")
    return root


def warn_rules(report: ScanReport) -> set[str]:
    """The rules that fired at WARN: the fixture's one finding, apart from the INFO state rows."""
    return {item.rule_id for item in report.findings if item.severity is Severity.WARN}


@pytest.fixture
def warn_repo(tmp_path: Path) -> Path:
    return make_repo(tmp_path / "repo", fail_on="high", long_line=True)


def test_a_clean_tree_passes_and_reports_the_policy_threshold(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "repo", fail_on="warn", long_line=False)

    report = run_scan(repo, Mode.FULL)

    # Full mode reads the policy from the working tree and says so, at INFO, once per file.
    assert {item.rule_id for item in report.findings} == {"untrusted-policy-source"}
    assert {item.severity for item in report.findings} == {Severity.INFO}
    assert report.exit_code == EXIT_PASS
    assert report.fail_on is Severity.WARN
    assert report.mode is Mode.FULL
    assert report.files_indexed == 3
    assert report.files_scanned == 3
    assert report.files_skipped == {}


def test_a_finding_below_the_threshold_passes(warn_repo: Path) -> None:
    report = run_scan(warn_repo, Mode.FULL)

    assert warn_rules(report) == {"cfg-long-line"}
    assert report.fail_on is Severity.HIGH
    assert report.exit_code == EXIT_PASS


def test_a_finding_exactly_at_the_threshold_fails(warn_repo: Path) -> None:
    report = run_scan(warn_repo, Mode.FULL, fail_on=Severity.WARN)

    assert warn_rules(report) == {"cfg-long-line"}
    assert report.fail_on is Severity.WARN
    assert report.exit_code == EXIT_FINDINGS


def test_the_lowest_severity_is_a_valid_threshold(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "repo", fail_on="warn", long_line=False)

    report = run_scan(repo, Mode.FULL, fail_on=Severity.INFO)

    assert {item.severity for item in report.findings} == {Severity.INFO}
    assert report.exit_code == EXIT_FINDINGS


def test_the_policy_threshold_applies_when_no_override_is_given(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "repo", fail_on="warn", long_line=True)

    assert run_scan(repo, Mode.FULL).exit_code == EXIT_FINDINGS


def test_an_explicit_threshold_beats_the_policys(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "repo", fail_on="warn", long_line=True)

    report = run_scan(repo, Mode.FULL, fail_on=Severity.HIGH)

    assert report.findings
    assert report.fail_on is Severity.HIGH
    assert report.exit_code == EXIT_PASS


def test_keep_narrows_the_report_and_the_exit_code_with_it(warn_repo: Path) -> None:
    everything = run_scan(warn_repo, Mode.FULL, fail_on=Severity.WARN)
    narrowed = run_scan(warn_repo, Mode.FULL, fail_on=Severity.WARN, keep=lambda _item: False)

    assert everything.exit_code == EXIT_FINDINGS
    assert narrowed.findings == ()
    assert narrowed.exit_code == EXIT_PASS
    assert narrowed.fail_on is Severity.WARN


def test_keep_leaves_a_kept_finding_identical_to_the_full_scan(warn_repo: Path) -> None:
    everything = run_scan(warn_repo, Mode.FULL, fail_on=Severity.WARN)
    kept = run_scan(
        warn_repo,
        Mode.FULL,
        fail_on=Severity.WARN,
        keep=lambda item: item.rule_id == "cfg-long-line",
    )

    assert kept.findings == tuple(
        item for item in everything.findings if item.rule_id == "cfg-long-line"
    )
    assert kept.exit_code == EXIT_FINDINGS


def test_a_repository_with_no_commit_is_refused(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "-q", "--initial-branch=main")

    with pytest.raises(ValueError, match="cannot read the repository"):
        run_scan(empty, Mode.FULL)


@pytest.mark.parametrize(
    ("mode", "flags", "message"),
    [
        (Mode.FULL, {"base": "main"}, "--base is only read in pr mode, not full"),
        (Mode.PR, {"before": "main"}, "--before is only read in push mode, not pr"),
    ],
)
def test_an_unusable_flag_is_refused_before_the_repository_is_opened(
    tmp_path: Path, mode: Mode, flags: dict[str, str], message: str
) -> None:
    # The path does not exist: reaching git would raise the repository error instead.
    with pytest.raises(UsageError, match=message):
        run_scan(tmp_path / "missing", mode, **flags)
