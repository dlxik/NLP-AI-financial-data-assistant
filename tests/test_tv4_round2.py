import pytest

from scripts.tv4_round2 import BASE, PUBLIC, ROE38, annotate, read_csv, read_variant


def test_dev_a_matches_source_and_rejects_hint(tmp_path):
    originals = read_csv(BASE / "tasks.csv")
    rows = read_variant(PUBLIC, originals)
    assert len({r["question"] for r in rows + originals}) == 54
    bad = tmp_path / "bad.tsv"
    bad.write_text(PUBLIC.read_text(encoding="utf-8").replace("D425\t", "D425\tHãy hỏi lại "), encoding="utf-8")
    with pytest.raises(ValueError, match="Action hint"):
        read_variant(bad, originals)


def test_period_aliases_are_additive():
    for n in range(401, 428):
        source = {"question_id": f"D{n}", "period": "FY2024"}
        expected = ["FY2024"]
        if n in (401, 402, 403, 407, 408, 409, 422, 423, 424):
            expected += ["2024Q4", "2024-12-31"]
        elif n == 413:
            expected.append("TTM@2024-12-31")
        assert annotate(source) == dict(source, accepted_periods=expected)
        assert "accepted_periods" not in source
    assert len(ROE38) == 5
    for qid in ROE38:
        assert annotate({"question_id": qid, "period": "TTM@2023-12-31"})["accepted_periods"] == [
            "TTM@2023-12-31", "FY2023"]
