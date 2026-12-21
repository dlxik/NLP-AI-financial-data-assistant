import pytest

from scripts.tv4_dev38 import fixed_dev38, matches, replay
from scripts.run_phase4_c22_eval import run_eval, ROOT


def test_dev38_versioned_sources():
    store, original, legacy = fixed_dev38(False)
    corrected, proposal, revised = fixed_dev38(True)
    assert legacy["changed"] == []
    assert revised["changed"] == ["D2R03", "D2R04", "D2R25"]
    assert legacy["source_sha256"] != revised["source_sha256"]
    assert all(r["within_tolerance"] for r in replay(store, original))
    assert all(r["within_tolerance"] for r in replay(corrected, proposal))
    assert [r["id"] for r in replay(corrected, original) if not r["within_tolerance"]] == ["D2R03", "D2R04"]
    assert proposal[24]["inputs"]["npat23"] == 6835064334356 - 34676019275
    assert proposal[3]["gold"]["value"] == 12020020984285 - 421418416
    assert original[24]["inputs"]["npat23"] == 6800388351081
    assert matches(original[24], proposal[24]["gold"]["value"])


def test_dev38_eval_without_snapshot(tmp_path):
    opts = dict(facts_path=None, wide_path=None, config_path=ROOT / "configs/llm.phase3.ollama.json",
                methods=("B0",), modes=("first_pass",), seeds=(11,), repair_max_calls=3,
                sample_size=None, include_synthetic=False, synthetic_only=False, out_dir=tmp_path,
                dev38_source="pdf-candidate")
    with pytest.raises(ValueError, match="Dev ZIP"):
        run_eval(**opts, dev_zip_path=tmp_path / "other.zip")
    report = run_eval(**opts)
    assert report["input_sha256"]["facts"] is None
    assert report["dev38_source"] == "pdf-candidate"
    assert report["runs"][0]["numeric_correct"] == 38
