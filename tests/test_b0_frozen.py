"""B0 đóng băng phải chạy từ gói đã chốt, không phải từ ``src/``."""
import pytest

from fin_assistant.pipelines.contract import validate_output_contract
from scripts import b0_frozen

FACTS = b0_frozen.ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
needs_files = pytest.mark.skipif(not (b0_frozen.DEFAULT_ZIP.is_file() and FACTS.is_file()),
                                 reason="Cần gói b0-1.2.zip và Snapshot v2.0 trên máy")


def test_other_zip_is_rejected(tmp_path):
    fake = tmp_path / "b0-1.2.zip"
    fake.write_bytes(b"khac ban da chot")
    with pytest.raises(ValueError, match="không phải bản đóng băng"):
        b0_frozen.run_frozen([], FACTS, zip_path=fake)


@needs_files
def test_frozen_build_is_loaded_and_only_sees_the_question(tmp_path, monkeypatch):
    # PYTHONPATH của máy chạy không được lọt vào tiến trình B0.
    (tmp_path / "pandas.py").write_text("raise RuntimeError('PYTHONPATH')", encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    # Bản main giữ mã và kỳ khi hỏi lại, bản đóng băng thì không: dấu hiệu nạp đúng gói.
    questions = [
        dict(question_id="A", question="Biên lợi nhuận của FPT năm 2024 là bao nhiêu?", question_date="2026-12-18", gold=1),
        dict(question_id="B", question="Vốn chủ sở hữu cổ đông mẹ của VNM cuối năm 2023 là bao nhiêu?",
             question_date="2026-12-18"),
    ]
    rows = b0_frozen.run_frozen(questions, FACTS)
    assert [r["question_id"] for r in rows] == ["A", "B"]
    assert all(not validate_output_contract(r["output"]) for r in rows)
    ask, answer = (r["output"] for r in rows)
    assert ask["status"] == "needs_clarification" and ask.get("ticker") is None
    assert answer["status"] == "ok" and answer["ticker"] == "VNM"
