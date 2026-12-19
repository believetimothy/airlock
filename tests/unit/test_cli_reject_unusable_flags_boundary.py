"""Pin `_reject_unusable_flags` boundary behaviour in `src/airlock/cli.py` (issue #229).

`tests/unit/test_cli_flag_conflicts.py` already drives the four refused mode and flag pairs through
`main`. What it leaves open, and what these cases add, is the function's own contract: nothing is
refused when no flag is given, an empty string still counts as a flag the operator passed (the
test is `is not None`, not truthiness), and when both flags are given in the same call the check
order decides which one the message names.
"""

from __future__ import annotations

import pytest

from airlock.cli import UsageError, _reject_unusable_flags
from airlock.model import Mode

SHA = "0" * 40


@pytest.mark.parametrize("mode", list(Mode))
def test_no_flag_is_accepted_in_every_mode(mode: Mode) -> None:
    assert _reject_unusable_flags(mode, base=None, before=None) is None


def test_the_flag_the_mode_reads_is_accepted() -> None:
    assert _reject_unusable_flags(Mode.PR, base=SHA, before=None) is None
    assert _reject_unusable_flags(Mode.PUSH, base=None, before=SHA) is None


@pytest.mark.parametrize(
    ("mode", "base", "before", "message"),
    [
        (Mode.FULL, SHA, None, "--base is only read in pr mode, not full"),
        (Mode.PUSH, SHA, None, "--base is only read in pr mode, not push"),
        (Mode.FULL, None, SHA, "--before is only read in push mode, not full"),
        (Mode.PR, None, SHA, "--before is only read in push mode, not pr"),
    ],
)
def test_a_flag_the_mode_does_not_read_is_refused_by_name(
    mode: Mode, base: str | None, before: str | None, message: str
) -> None:
    with pytest.raises(UsageError) as caught:
        _reject_unusable_flags(mode, base=base, before=before)

    assert str(caught.value) == message


def test_an_empty_base_is_still_a_flag_the_operator_passed() -> None:
    with pytest.raises(UsageError, match="--base is only read in pr mode, not full"):
        _reject_unusable_flags(Mode.FULL, base="", before=None)


def test_an_empty_before_is_still_a_flag_the_operator_passed() -> None:
    with pytest.raises(UsageError, match="--before is only read in push mode, not pr"):
        _reject_unusable_flags(Mode.PR, base=None, before="")


def test_an_empty_flag_the_mode_reads_is_not_refused_here() -> None:
    # Whether an empty ref resolves is the policy resolver's question, not this check's.
    assert _reject_unusable_flags(Mode.PR, base="", before=None) is None
    assert _reject_unusable_flags(Mode.PUSH, base=None, before="") is None


def test_both_flags_in_pr_mode_name_before() -> None:
    with pytest.raises(UsageError, match="--before is only read in push mode, not pr"):
        _reject_unusable_flags(Mode.PR, base=SHA, before=SHA)


def test_both_flags_in_push_mode_name_base() -> None:
    with pytest.raises(UsageError, match="--base is only read in pr mode, not push"):
        _reject_unusable_flags(Mode.PUSH, base=SHA, before=SHA)


def test_both_flags_in_full_mode_name_base_first() -> None:
    with pytest.raises(UsageError, match="--base is only read in pr mode, not full"):
        _reject_unusable_flags(Mode.FULL, base=SHA, before=SHA)
