"""TV2 — chạy B0, C lý tưởng (truy vấn chuẩn) và C (LLM) trên tập Dev GĐ2; chấm bằng Bộ chấm TV5.

Chỉ dùng tập **Dev** (công khai cho TV2/TV3). Dự đoán được sinh xong trước khi đọc Gold; Gold chỉ để chấm.

    node benchmark/phase2/export-dev.mjs                       # tạo runs/phase2-dev/
    python scripts/run_tv2_dev.py                              # B0 + C lý tưởng
    python scripts/run_tv2_dev.py --c-config configs/llm.x.json --seed 11   # thêm C với LLM thật

Đầu ra (``--out-dir``, mặc định ``runs/tv2-dev``): ``predictions_<hệ>.jsonl``, ``scores_<hệ>.json``,
``expressibility.json`` (từng câu: truy vấn chuẩn biểu đạt được không, bộ thực thi trả gì, cây công thức
Gold trên cùng dữ liệu cho gì). ``--report`` ghi bản tóm tắt công khai (không có số liệu từng câu).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.b0.output import answer_contract  # noqa: E402
from fin_assistant.b0.system import B0System  # noqa: E402
from fin_assistant.devset import DevStores, load_dev_questions  # noqa: E402
from fin_assistant.evaluation import score_batch_by_family  # noqa: E402
from fin_assistant.evaluation.io import load_gold  # noqa: E402
from fin_assistant.method_c.diagnostics import run_case, table_cell_resolver  # noqa: E402

_TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<name>[a-z_][a-z0-9_]*)|(?P<op>[-+*/()]))")


def formula_tree(formula: str, ticker: str) -> dict[str, Any]:
    """Công thức Gold TV4 (``a / ((b - c + d - e) / 2)``) → cây ``gold_query`` (ô ``<TICKER>_<tên>``).

    Bộ phân tích đệ quy nhỏ chỉ nhận số, tên ô, + − × ÷ và ngoặc; không ``eval``.
    """
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(formula):
        m = _TOKEN.match(formula, pos)
        if not m or m.end() == pos:
            if formula[pos:].strip() == "":
                break
            raise ValueError(f"không đọc được công thức tại: {formula[pos:]!r}")
        kind = m.lastgroup
        tokens.append((kind, m.group(kind)))  # type: ignore[arg-type]
        pos = m.end()
    i = 0

    def peek() -> tuple[str, str] | None:
        return tokens[i] if i < len(tokens) else None

    def eat() -> tuple[str, str]:
        nonlocal i
        i += 1
        return tokens[i - 1]

    def atom() -> dict[str, Any]:
        kind, val = eat()
        if kind == "num":
            return {"op": "constant", "value": float(val)}
        if kind == "name":
            return {"op": "input", "cell_id": f"{ticker}_{val}"}
        if val == "(":
            node = expr()
            assert eat() == ("op", ")"), "thiếu ')'"
            return node
        raise ValueError(f"ký hiệu không mong đợi: {val!r}")

    def term() -> dict[str, Any]:
        node = atom()
        while (t := peek()) and t[1] in "*/":
            eat()
            node = {"op": "multiply" if t[1] == "*" else "divide", "args": [node, atom()]}
        return node

    def expr() -> dict[str, Any]:
        node = term()
        while (t := peek()) and t[1] in "+-":
            eat()
            node = {"op": "add" if t[1] == "+" else "subtract", "args": [node, term()]}
        return node

    tree = expr()
    if i != len(tokens):
        raise ValueError(f"thừa ký hiệu trong công thức {formula!r}")
    return tree


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dev-dir", type=Path, default=ROOT / "runs/phase2-dev")
    ap.add_argument("--canonical", type=Path, default=ROOT / "docs/reports/method_c_dev/canonical_queries.json")
    ap.add_argument("--real-cases", type=Path, default=ROOT / "benchmark/dev/phase2/real-cases.json",
                    help="để lấy công thức Gold làm cây số học (chỉ tập Dev)")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "runs/tv2-dev")
    ap.add_argument("--c-config", type=Path, help="cấu hình LLM (không phải mock) để chạy C thật")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--repair", type=int, default=0, help="ngân sách lượt tự sửa của C (0 = lượt đầu)")
    ap.add_argument("--report", type=Path, help="ghi bản tóm tắt công khai (JSON)")
    args = ap.parse_args()

    questions = load_dev_questions(args.dev_dir)
    stores = DevStores.from_dir(args.dev_dir)
    cells = json.loads((args.dev_dir / "source-table.json").read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    systems: dict[str, list[dict[str, Any]]] = {}

    # --- B0 ---------------------------------------------------------------------------------------
    b0_preds = []
    for q in questions:
        out = answer_contract(B0System(stores.store_for(q)), q["question"], question_id=q["id"],
                              question_date=q.get("question_date"))
        b0_preds.append(out.to_dict())
    systems["B0"] = b0_preds

    # --- C lý tưởng = bộ chạy chẩn đoán trên truy vấn chuẩn -----------------------------------------
    canon = {c["id"]: c for c in json.loads(args.canonical.read_text(encoding="utf-8"))["cases"]}
    trees = {}
    if args.real_cases.exists():
        for r in json.loads(args.real_cases.read_text(encoding="utf-8")):
            trees[r["id"]] = formula_tree(r["gold"]["formula"], r["tickers"][0])
    resolver = table_cell_resolver(cells)
    oracle_preds, expressibility = [], []
    for q in questions:
        case = dict(canon[q["id"]])
        if q["id"] in trees:
            case["gold_query"] = trees[q["id"]]
        run = run_case(case, stores.store_for(q), cell_resolver=None)
        if q["id"] in trees:  # cùng cây trên bảng ô chép tay của TV4 (đối chiếu dữ liệu nạp ↔ PDF)
            table_run = run_case({"id": q["id"], "gold_query": trees[q["id"]], "question_date": q["question_date"]},
                                 stores.store_for(q), cell_resolver=resolver)
            run.record["tree_on_source_table"] = table_run.record["tree_on_data"]
        if run.prediction is not None:
            oracle_preds.append(run.prediction)
        run.record["note"] = canon[q["id"]].get("note")
        expressibility.append(run.record)
    systems["C_oracle"] = oracle_preds

    # --- C với LLM thật (tùy chọn) ----------------------------------------------------------------
    if args.c_config:
        from fin_assistant.method_c.pipeline import MethodC
        from fin_assistant.pipelines.config import load_llm_config
        from fin_assistant.pipelines.llm_client import create_llm_client
        from fin_assistant.pipelines.logging import RunLogger

        cfg = load_llm_config(args.c_config)
        method = MethodC(cfg, create_llm_client(cfg), stores.real,
                         logger=RunLogger(args.out_dir / "c_llm_runs.jsonl"))
        c_preds = []
        for q in questions:
            res = method.run_question(q["id"], q["question"], question_date=q.get("question_date"),
                                      seed_override=args.seed, max_repair_calls_override=args.repair,
                                      store=stores.store_for(q))
            c_preds.append(res.to_scorer_record())
        systems["C"] = c_preds

    # --- chấm (Gold Dev chỉ đọc ở bước này) ----------------------------------------------------------
    gold = load_gold(args.dev_dir / "scorer-gold.json")
    summary: dict[str, Any] = {"dev_questions": len(questions), "systems": {}}
    for name, preds in systems.items():
        _write_jsonl(args.out_dir / f"predictions_{name}.jsonl", preds)
        report = score_batch_by_family(gold, preds)
        (args.out_dir / f"scores_{name}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                          encoding="utf-8")
        ov = report["overall"]
        summary["systems"][name] = {k: ov[k] for k in ("N", "A", "W", "correct_answers", "silent_wrong_count",
                                                       "behavior_correct_count", "unnecessary_clarification_count")}
        summary["systems"][name]["failed_ids"] = [c["question_id"] for c in ov["cases"] if not c["behavior_correct"]]

    by_id = {c["question_id"]: c for c in score_batch_by_family(gold, oracle_preds)["overall"]["cases"]}
    for rec in expressibility:
        case = by_id.get(rec["id"])
        rec["oracle_behavior_correct"] = case["behavior_correct"] if case else None
        rec["oracle_errors"] = list(case["errors"]) if case else []
    (args.out_dir / "expressibility.json").write_text(json.dumps(expressibility, ensure_ascii=False, indent=1) + "\n",
                                                      encoding="utf-8")
    conv = {}
    for rec in expressibility:
        key = rec["conversion"]["status"] if rec["conversion"]["status"] != "ok" else rec["conversion"]["c_outcome"]
        conv[key] = conv.get(key, 0) + 1
    summary["canonical_outcomes"] = dict(sorted(conv.items()))
    summary["executor_vs_gold_formula_tree"] = {
        "compared": sum(1 for r in expressibility if r["executor_vs_tree"].get("comparable")),
        "agree": sum(1 for r in expressibility if r["executor_vs_tree"].get("agree")),
    }
    summary["loaded_data_vs_source_table"] = {
        "compared": sum(1 for r in expressibility if "tree_on_source_table" in r),
        "equal": sum(1 for r in expressibility if "tree_on_source_table" in r
                     and r["tree_on_source_table"].get("value") == r["tree_on_data"].get("value")),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.report:
        args.report.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
