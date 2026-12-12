"""Công cụ TV2 GĐ3: đóng băng B0/C và CLI bộ chạy truy vấn chẩn đoán."""

import importlib.util
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def freeze():
    return _script("freeze_tv2")


def test_freeze_is_deterministic_and_self_describing(freeze, tmp_path):
    out1, man1 = freeze.build_all()
    out2, man2 = freeze.build_all()
    assert out1 == out2 and man1 == man2
    b0, c = man1["builds"]
    assert (b0["method"], c["method"]) == ("B0", "C")
    assert b0["version"] == "b0-1.2" and c["prompt"]["sha256"] == freeze.PROMPT_SHA256
    assert c["llm"]["provider"] is None  # cấu hình LLM do nhóm chốt chung cho A/B/C, không tự điền
    for b in (b0, c):
        data = out1[Path(b["artifact"]["path"]).name]
        assert freeze._sha(data) == b["artifact"]["sha256"]
        with zipfile.ZipFile(__import__("io").BytesIO(data)) as zf:
            names = zf.namelist()
            info = json.loads(zf.read("FREEZE.json"))
            assert names == sorted(names) and all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in zf.infolist())
            assert b"\r\n" not in b"".join(zf.read(n) for n in names)
        assert info["version"] == b["version"] and set(info["files"]) == set(man1["files"][b["method"]])
        assert {"fin_assistant/b0/system.py", "fin_assistant/semantic/query.py",
                "fin_assistant/pipelines/phase3_runner.py"} <= set(info["files"])
        assert not any(n.startswith(("tests/", "benchmark/", "data/")) for n in names)
    assert "fin_assistant/method_c/executor.py" in man1["files"]["C"]
    # --check phát hiện artifact thiếu / khác
    assert freeze.main(["--out", str(tmp_path)]) == 0
    assert freeze.check(tmp_path) == []
    (tmp_path / "c-1.0.zip").write_bytes(b"khac")
    assert any("c-1.0.zip" in p for p in freeze.check(tmp_path))


def test_check_ignores_dependency_versions_but_not_content(freeze, tmp_path):
    """Artifact build ở môi trường có pandas/numpy khác vẫn qua --check; đổi nội dung thì không."""
    assert freeze.main(["--out", str(tmp_path)]) == 0
    other_pins = {"python_requires": ">=3.10", "pandas": "0.0.1-khac", "numpy": None}
    for name, method in (("b0-1.2.zip", "B0"), ("c-1.0.zip", "C")):
        data, _ = freeze.build_bundle(method, other_pins)
        assert data != (tmp_path / name).read_bytes()  # hash zip vẫn phụ thuộc phiên bản thư viện
        (tmp_path / name).write_bytes(data)
    assert freeze._recorded_pins(tmp_path / "c-1.0.zip") == other_pins
    assert freeze.check(tmp_path) == []
    # sửa một file nguồn bên trong zip (giữ nguyên built_with) thì vẫn bị phát hiện
    src = zipfile.ZipFile(tmp_path / "c-1.0.zip")
    entries = {i: src.read(i) for i in src.infolist()}
    src.close()
    with zipfile.ZipFile(tmp_path / "c-1.0.zip", "w") as zf:
        for info, content in entries.items():
            if info.filename == "fin_assistant/method_c/__init__.py":
                content += b"\n# sua\n"
            zf.writestr(info, content)
    assert any("c-1.0.zip" in p for p in freeze.check(tmp_path))


def test_official_c_prompt_file_matches_code(freeze):
    """configs/prompts/method_c_v1.txt (TV3 khóa vào config GĐ3) phải đúng từng byte với SYSTEM_PROMPT."""
    data = (ROOT / "configs/prompts/method_c_v1.txt").read_bytes()
    assert data == freeze.prompt_bytes() and freeze._sha(data) == freeze.PROMPT_SHA256
    _, man = freeze.build_all()
    assert man["builds"][1]["prompt"] == {"path": "configs/prompts/method_c_v1.txt",
                                          "sha256": freeze.PROMPT_SHA256, "version": "c-prompt-1.0"}


def test_frozen_bundle_is_importable_from_the_zip(freeze, tmp_path):
    out, man = freeze.build_all()
    zpath = tmp_path / "c.zip"
    zpath.write_bytes(out[Path(man["builds"][1]["artifact"]["path"]).name])
    code = (
        "import sys\n"
        "sys.path = [p for p in sys.path if not p.replace('\\\\', '/').rstrip('/').endswith('/src')]\n"
        f"sys.path.insert(0, {str(zpath)!r})\n"
        "sys.meta_path = [f for f in sys.meta_path if 'editable' not in repr(f).lower()]\n"
        "import fin_assistant.method_c as m, fin_assistant.b0.output as o\n"
        "print(m.__file__); print(m.PROMPT_SHA256); print(o.B0_VERSION)\n"
    )
    res = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    file_, sha, ver = res.stdout.split()
    assert "c.zip" in file_ and sha == man["builds"][1]["prompt"]["sha256"] and ver == "b0-1.2"


def _facts_csv(path):
    from fin_assistant.etl.schema import FactFinancialRecord, records_to_dataframe

    def rec(year, value):
        return FactFinancialRecord(
            ticker="FPT", entity_group="non_financial", statement_type="IS", item_code="net_revenue",
            item_name_vi="Doanh thu thuần", item_type="flow", fiscal_year=year, fiscal_quarter=4,
            period_type="YTD", period_start=f"{year}-01-01", period_end=f"{year}-12-31", value=value,
            unit="VND", consolidation_scope="consolidated", as_of_date=f"{year + 1}-01-30",
            report_version="original", is_restated=False, source_report_id=f"FPT_{year}",
            source_ref=f"FPT_{year}.pdf#p3")

    records_to_dataframe([rec(2023, 52_618e9), rec(2024, 62_849e9)]).to_csv(path, index=False)


def test_diagnostic_cli_end_to_end(tmp_path):
    cli = _script("run_diagnostic_queries")
    facts = tmp_path / "facts.csv"
    _facts_csv(facts)
    register = tmp_path / "register.json"
    register.write_text(json.dumps([
        {"id": "DX001", "split": "diagnostic", "origin_split": "test", "origin_job_id": "C.first_pass.1.T07",
         "question": "Doanh thu thuần FPT năm 2024 tăng bao nhiêu %?", "status": "annotated",
         "gold_query": {"op": "subtract", "args": [
             {"op": "divide", "args": [{"op": "input", "cell_id": "FPT_revenue24"},
                                       {"op": "input", "cell_id": "FPT_revenue23"}]},
             {"op": "constant", "value": 1}]},
         "expected_result": 999, "source_cell_ids": ["FPT_revenue24", "FPT_revenue23"]},
        {"id": "DX002", "split": "diagnostic", "status": "pending_annotation", "question": "?"},
    ]), encoding="utf-8")
    canonical = tmp_path / "canonical.json"
    canonical.write_text(json.dumps({"cases": [{"id": "DX001", "canonical_query": {
        "metric": "net_revenue_yoy", "ticker": "FPT", "period": "FY2024"}}]}), encoding="utf-8")
    session = tmp_path / "session"
    session.mkdir()
    (session / "plan.json").write_text(json.dumps({"jobs": [
        {"job_id": "C.first_pass.1.T07", "question_id": "T07"}]}), encoding="utf-8")
    (session / "questions.for-runner.json").write_text(json.dumps([
        {"question_id": "T07", "question": "...", "question_date": "2025-06-30"}]), encoding="utf-8")
    out = tmp_path / "run"
    args = ["--register", str(register), "--canonical", str(canonical), "--facts", str(facts),
            "--session-dir", str(session), "--out", str(out)]
    assert cli.main(args) == 0

    preds = [json.loads(x) for x in (out / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    recs = [json.loads(x) for x in (out / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(preds) == 1 and preds[0]["question_id"] == "DX001" and preds[0]["pipeline"] == "C-diag"
    assert preds[0]["metric"] == "net_revenue_yoy" and preds[0]["value"] == pytest.approx(62_849 / 52_618 - 1)
    assert recs[0]["question_date"] == "2025-06-30" and recs[0]["executor_vs_tree"]["agree"]
    assert recs[1] == {"id": "DX002", "skipped": "pending_annotation"}
    assert "999" not in (out / "predictions.jsonl").read_text(encoding="utf-8")  # expected_result không đi tiếp
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["conversion"] == {"ok": 1}
    with pytest.raises(SystemExit):  # không ghi đè lượt chạy cũ
        cli.main(args)
