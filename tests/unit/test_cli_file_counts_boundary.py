"""Pin `_file_counts` boundary behaviour in `src/airlock/cli.py` (issue #230).

`tests/unit/test_report_accounting.py` reaches this function only through a whole scan: a four
entry tree for the counts and one entry that is in neither bucket for the refusal. These cases
call it directly with hand-built entries, so each boundary is a single input: nothing indexed,
a hashed-but-skipped entry that must not count as read, and a skip total that is off by one in
either direction.
"""

from __future__ import annotations

import pytest

from airlock.cli import _file_counts
from airlock.model import FileEntry

DIGEST = "a" * 64


def read(path: str) -> FileEntry:
    return FileEntry(path=path, sha256=DIGEST, roles=(), text="x\n")


def hashed(path: str) -> FileEntry:
    """Hashed but never decoded, such as a Wasm artifact: the collector counts it as read."""
    return FileEntry(path=path, sha256=DIGEST, roles=())


def skipped(path: str, reason: str) -> FileEntry:
    return FileEntry(path=path, sha256=None, roles=(), skip_reason=reason)


def raw(path: str, *, sha256: str | None, skip_reason: str | None) -> FileEntry:
    """An entry `FileEntry.__post_init__` would refuse, built the way `test_report_accounting.py`
    builds one.

    `_file_counts` is the guard behind the constructor, so its two states the constructor rules
    out (a skip that kept its digest, and an entry in neither bucket) can only be reached by
    bypassing it.
    """
    entry = object.__new__(FileEntry)
    object.__setattr__(entry, "path", path)
    object.__setattr__(entry, "sha256", sha256)
    object.__setattr__(entry, "roles", ())
    object.__setattr__(entry, "text", None)
    object.__setattr__(entry, "skip_reason", skip_reason)
    return entry


def test_nothing_indexed_is_zero_and_zero() -> None:
    assert _file_counts((), {}) == (0, 0)


def test_a_hashed_entry_with_no_text_counts_as_read() -> None:
    assert _file_counts((hashed("artifact.wasm"),), {}) == (1, 1)


def test_one_read_file_is_one_indexed_and_one_scanned() -> None:
    assert _file_counts((read("a.txt"),), {}) == (1, 1)


def test_a_mixed_tree_returns_indexed_then_scanned() -> None:
    entries = (
        read("a.txt"),
        read("b.txt"),
        skipped("big.py", "oversize"),
        skipped("link.py", "symlink"),
        hashed("artifact.wasm"),
        raw("blob.dat", sha256=DIGEST, skip_reason="encoding"),
    )

    assert _file_counts(entries, {"oversize": 1, "symlink": 1, "encoding": 1}) == (6, 3)


def test_a_skipped_entry_that_kept_its_digest_is_not_counted_as_read() -> None:
    entry = raw("blob.dat", sha256=DIGEST, skip_reason="encoding")

    assert _file_counts((entry,), {"encoding": 1}) == (1, 0)


def test_an_entry_in_neither_bucket_is_refused_with_the_three_numbers() -> None:
    entries = (read("a.txt"), raw("lost.txt", sha256=None, skip_reason=None))

    with pytest.raises(ValueError) as caught:
        _file_counts(entries, {})

    assert str(caught.value) == (
        "report does not account for every indexed file: 2 indexed, 1 scanned, 0 skipped"
    )


def test_a_skip_total_below_the_unread_entries_is_refused() -> None:
    entries = (read("a.txt"), skipped("big.py", "oversize"), skipped("link.py", "symlink"))

    with pytest.raises(ValueError, match="3 indexed, 1 scanned, 1 skipped"):
        _file_counts(entries, {"oversize": 1})


def test_a_skip_total_above_the_unread_entries_is_refused() -> None:
    entries = (read("a.txt"), skipped("big.py", "oversize"))

    with pytest.raises(ValueError, match="2 indexed, 1 scanned, 2 skipped"):
        _file_counts(entries, {"oversize": 2})


def test_skip_reasons_are_summed_across_keys() -> None:
    entries = (skipped("a.py", "oversize"), skipped("b.py", "symlink"))

    assert _file_counts(entries, {"oversize": 1, "symlink": 1}) == (2, 0)
