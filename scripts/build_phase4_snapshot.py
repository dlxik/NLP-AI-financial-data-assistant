"""Build the post-hoc research Snapshot from the pinned v1 handoff, independently of Test."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fin_assistant.etl.vn30_etl import build_wide_dataframe

# Source audit findings (docs/qa/tv1-100-sample-locator-support.md).
QUARANTINE = {
    "vci:BID:FY2024:IS:": ("total_operating_income", "version_mismatch"),
    "vci:GVR:2020Q2:BS:": ("nci", "version_mismatch"),
    "vci:GAS:2023Q2:CF:": ("operating_cash_flow", "source_unverified"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    base = ROOT / "data/snapshots"
    source = base / "v1.0/fact_financials_vn30_v1.0.csv"
    expected = json.loads((ROOT / "data/reference/snapshot_v1.0_manifest.json").read_text("utf8"))
    pinned = next(r for r in expected["data_files"] if r["path"] == source.name)
    if sha(source) != pinned["sha256"]:
        raise ValueError("Unexpected input snapshot hash")
    facts = pd.read_csv(source, dtype={"value": "int64"})
    removed = {}
    for prefix, (item, cause) in QUARANTINE.items():
        ids = facts.loc[facts.source_ref.str.startswith(prefix) & (facts.item_code == item), "fact_id"]
        if len(ids) != 1:
            raise ValueError(f"Audit locator no longer unique: {prefix} {item}")
        removed[ids.iloc[0]] = cause
    dependencies = {r.fact_id: json.loads(r.derived_from).get("inputs", [])
                    for r in facts.dropna(subset=["derived_from"]).itertuples()}
    while True:
        cascade = {fid: "quarantined_input" for fid, inputs in dependencies.items()
                   if fid not in removed and any(i in removed for i in inputs)}
        if not cascade:
            break
        removed.update(cascade)
    facts = facts.loc[~facts.fact_id.isin(removed)].copy()
    wide = build_wide_dataframe(facts)
    # Include the intermediate release when sections of a period were published on different dates.
    early = []
    for _, group in facts.groupby(["ticker", "fiscal_year", "fiscal_quarter", "period_type", "consolidation_scope"]):
        for day in sorted(group.as_of_date.unique())[:-1]:
            early.append(build_wide_dataframe(group[group.as_of_date <= day]))
    wide = pd.concat([wide, *early], ignore_index=True).sort_values(["ticker","period_label","as_of_date"])
    dest = base / "v2.0"
    with TemporaryDirectory(dir=base) as tmp:
        folder = Path(tmp) / "v2.0"
        folder.mkdir()
        files = {}
        for name, frame in (("fact_financials_vn30_v2.0.csv",facts), ("fact_financials_wide_v2.0.csv",wide)):
            path = folder / name
            frame.to_csv(path, index=False, lineterminator="\n")
            files[name] = {"rows": len(frame), "sha256": sha(path)}
        manifest = {"version": "2.0", "policy": "latest published as_of_date <= question_date; latest report_version breaks ties",
                    "source_sha256": pinned["sha256"], "quarantined": removed, "files":files,
                    "scope":"Post-hoc research view of available v1 releases; missing historical publications remain unknown."}
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf8")
        if not dest.exists():
            folder.rename(dest)
        elif not all((dest / p.name).is_file() and sha(dest / p.name)==sha(p) for p in folder.iterdir()):
            raise FileExistsError(f"Existing snapshot differs: {dest}")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    build()
