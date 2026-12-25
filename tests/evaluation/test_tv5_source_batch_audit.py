from __future__ import annotations

import pytest

pytest.importorskip("fitz")

from scripts.audit_tv5_source_batches import numeric_forms, page_matches, sum_table


def test_sha256sum_parser_rejects_duplicate_or_invalid_entries():
    digest = "a" * 64
    assert sum_table(f"{digest}  a.pdf\n".encode()) == {"a.pdf": digest}
    with pytest.raises(ValueError, match="duplicate"):
        sum_table(f"{digest}  a.pdf\n{digest}  a.pdf\n".encode())
    with pytest.raises(ValueError, match="Invalid"):
        sum_table(b"not-a-hash  a.pdf\n")


def test_pdf_number_match_handles_million_vnd_and_avoids_partial_match():
    forms = numeric_forms(1_128_801_062_000_000)
    hits = page_matches("TONG TAI SAN 1.128.801.062 944.953.640", forms)
    assert any(hit["scale"] == "million_VND" and hit["displayed"] == "1.128.801.062"
               for hit in hits)
    assert not page_matches("TONG TAI SAN 91.128.801.0624", forms)
