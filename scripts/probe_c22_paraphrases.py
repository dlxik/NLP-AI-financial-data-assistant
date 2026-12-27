"""Đo verifier C2.2 khi câu Dev được hỏi bằng cách diễn đạt khác, và độ trùng giữa prompt với câu Dev.

Không gọi mô hình, không cần Snapshot, không dùng câu giữ riêng. Chạy từ gốc repo:
    python scripts/probe_c22_paraphrases.py
Với mỗi câu, kế hoạch chuẩn phải được chấp nhận và kế hoạch sai điển hình phải bị chặn.
"""

from __future__ import annotations

import csv
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from fin_assistant.c22 import parse_c22_response, verify_c22_response  # noqa: E402
from fin_assistant.c22.prompt import C22_PROMPT_VERSION, _EXAMPLES  # noqa: E402
from tests.c22.test_c22_dev27_gold_plans import _gold_plan_for_case, _lk, _op, _plan  # noqa: E402

KNOWN = {"POW", "SAB", "MSN", "VNM", "GVR"}


def _wrong_plan(qid: str, ticker: str, period: str) -> dict[str, Any]:
    """Một lỗi điển hình cho mỗi câu; mọi lỗi đều cho đáp án sai so với công thức Dev."""
    if qid == "D404":  # chia ngược: LNST hợp nhất / LNST mẹ
        steps = [_lk("Q1", "npat", ticker, period), _lk("Q2", "npat_parent", ticker, period), _op("Q3", "divide", "Q1", "Q2", "ratio")]
        return _plan(steps, "Q3", ticker=ticker, period=period, unit="ratio")
    if qid == "D410":  # lấy số dư NCI thay cho lợi nhuận của cổ đông không kiểm soát
        return _plan([_lk("Q1", "nci", ticker, period)], "Q1", ticker=ticker, period=period, unit="VND")
    if qid == "D415":  # dùng ROE/ROA danh mục (mẫu số bình quân) dù đề yêu cầu số cuối năm
        steps = [_lk("Q1", "roe_ttm", ticker, period, "ratio"), _lk("Q2", "roa_ttm", ticker, period, "ratio"), _op("Q3", "divide", "Q1", "Q2", "times")]
        return _plan(steps, "Q3", ticker=ticker, period=period, unit="times")
    if qid == "D417":  # chỉ tính tăng trưởng một năm
        steps = [_lk("Q1", "npat", ticker, "FY2025"), _lk("Q2", "npat", ticker, "FY2024"), _op("Q3", "pct_change", "Q1", "Q2", "ratio")]
        return _plan(steps, "Q3", ticker=ticker, period=period, unit="ratio")
    if qid == "D426":  # tự chọn ROE mẹ thay vì hỏi lại
        return _plan([_lk("Q1", "roe_ttm", ticker, period, "ratio")], "Q1", ticker=ticker, period=period, unit="ratio")
    if qid == "D427":  # chia ngược: ROE mẹ / ROE toàn bộ
        steps = [_lk("Q1", "roe_ttm", ticker, period, "ratio"), _lk("Q2", "roe_total", ticker, period, "ratio"), _op("Q3", "divide", "Q1", "Q2", "times")]
        return _plan(steps, "Q3", ticker=ticker, period=period, unit="times")
    if qid == "D421":  # trừ LNST hợp nhất thay vì LNST của cổ đông không kiểm soát
        steps = [
            _lk("Q1", "nci", ticker, "FY2023"), _lk("Q2", "nci", ticker, "FY2022"), _op("Q3", "subtract", "Q1", "Q2"),
            _lk("Q4", "npat", ticker, "FY2023"), _op("Q5", "subtract", "Q3", "Q4"),
        ]
        return _plan(steps, "Q5", ticker=ticker, period=period, unit="VND")
    if qid == "D422":  # đúng phép chia nhưng trả theo số lần thay vì tỷ lệ
        steps = [_lk("Q1", "total_liabilities", ticker, period), _lk("Q2", "total_assets", ticker, period), _op("Q3", "divide", "Q1", "Q2", "times")]
        return _plan(steps, "Q3", ticker=ticker, period=period, unit="times")
    raise KeyError(qid)


CASES: list[tuple[str, str, str, list[str]]] = [
    ("D404", "MSN", "FY2024", [
        "Tỷ trọng LNST cổ đông mẹ trong LNST hợp nhất của MSN năm 2024 là bao nhiêu?",
        "LNST cổ đông mẹ của MSN năm 2024 chiếm bao nhiêu phần trăm LNST hợp nhất?",
        "Trong LNST hợp nhất năm 2024 của MSN, cổ đông công ty mẹ được hưởng mấy phần trăm?",
        "Cổ đông mẹ nắm bao nhiêu % lợi nhuận sau thuế hợp nhất năm 2024 của MSN?",
    ]),
    ("D410", "VNM", "FY2024", [
        "Cổ đông thiểu số của VNM được chia bao nhiêu LNST năm 2024?",
        "Phần lợi nhuận sau thuế năm 2024 của VNM không thuộc về cổ đông công ty mẹ là bao nhiêu?",
        "LNST 2024 của VNM sau khi trừ phần cổ đông mẹ còn bao nhiêu VND?",
        "Lợi ích cổ đông không kiểm soát trong LNST của VNM năm 2024 là bao nhiêu?",
    ]),
    ("D415", "GVR", "FY2024", [
        "ROE mẹ gấp mấy lần ROA hợp nhất của GVR năm 2024 nếu chỉ dùng số dư cuối năm, không lấy bình quân?",
        "Chia LNST cho số dư cuối năm, không phải bình quân: ROE mẹ của GVR năm 2024 bằng mấy lần ROA hợp nhất?",
        "Với GVR năm 2024, ROE mẹ bằng bao nhiêu lần ROA hợp nhất khi mẫu số là số dư cuối năm chứ không bình quân?",
        "Không tính bình quân mà dùng số cuối năm, ROE mẹ của GVR năm 2024 gấp bao nhiêu lần ROA hợp nhất?",
    ]),
    ("D417", "POW", "FY2025", [
        "LNST hợp nhất của POW năm 2025 tăng nhanh hơn năm 2024 bao nhiêu điểm phần trăm?",
        "So với năm 2024, tốc độ tăng LNST hợp nhất của POW năm 2025 chênh bao nhiêu điểm phần trăm?",
        "Tốc độ tăng LNST hợp nhất POW năm 2025 trừ tốc độ tăng năm 2024 là bao nhiêu điểm phần trăm?",
        "Mức tăng LNST hợp nhất của POW năm 2025 vượt mức tăng năm 2024 mấy điểm %?",
    ]),
    ("D426", "POW", "FY2025", [
        "ROE năm 2025 của POW là bao nhiêu nếu lấy LNST toàn tập đoàn chia vốn cổ đông mẹ?",
        "Tính một con số ROE hợp nhất toàn bộ của cổ đông mẹ POW năm 2025.",
        "ROE toàn bộ tính cho cổ đông công ty mẹ của POW năm 2025 là bao nhiêu?",
        "Cho tôi ROE năm 2025 của POW, vừa theo LNST mẹ vừa theo LNST toàn bộ, gộp thành một số.",
    ]),
    ("D427", "SAB", "FY2023", [
        "SAB năm 2023 có ROE toàn bộ cao gấp mấy lần ROE cổ đông mẹ, dùng vốn bình quân đầu cuối năm?",
        "Lấy ROE toàn tập đoàn của SAB năm 2023 chia cho ROE cổ đông mẹ, vốn bình quân đầu và cuối năm, được bao nhiêu lần?",
        "ROE toàn bộ của SAB năm 2023 bằng bao nhiêu lần ROE mẹ? Vốn tính bình quân đầu và cuối năm.",
        "Tính tỷ số giữa ROE toàn bộ và ROE mẹ của SAB năm 2023 theo số lần, dùng vốn bình quân đầu cuối năm.",
    ]),
]

# Vòng 2 (28/12/2026): soạn sau khi verifier đã sửa theo bộ trên. Không sửa verifier cho khớp từng câu ở đây.
CASES_ROUND2: list[tuple[str, str, str, list[str]]] = [
    ("D404", "MSN", "FY2024", [
        "LNST hợp nhất MSN năm 2024 có bao nhiêu phần trăm thuộc về cổ đông công ty mẹ?",
        "Tỷ lệ LNST mẹ trên LNST hợp nhất của MSN năm 2024?",
        "Năm 2024, cổ đông mẹ của MSN hưởng tỷ lệ bao nhiêu trong lợi nhuận sau thuế toàn tập đoàn?",
        "Phần lãi sau thuế của cổ đông mẹ bằng mấy phần lãi sau thuế hợp nhất của MSN trong năm 2024?",
    ]),
    ("D410", "VNM", "FY2024", [
        "Năm 2024, LNST của VNM chia cho cổ đông ngoài công ty mẹ là bao nhiêu VND?",
        "LNST hợp nhất trừ LNST mẹ của VNM năm 2024 ra bao nhiêu?",
        "Cổ đông không nắm quyền kiểm soát của VNM được hưởng bao nhiêu lợi nhuận năm 2024?",
        "Phần LNST năm 2024 của các cổ đông thiểu số tại công ty con của VNM là bao nhiêu VND?",
    ]),
    ("D415", "GVR", "FY2024", [
        "ROE mẹ gấp mấy lần ROA hợp nhất của GVR năm 2024, tính trên số dư tại ngày 31/12?",
        "Lấy vốn và tài sản thời điểm cuối năm 2024 làm mẫu số, ROE mẹ của GVR gấp mấy lần ROA hợp nhất?",
        "Với mẫu số là số dư cuối kỳ, ROE mẹ của GVR năm 2024 bằng bao nhiêu lần ROA hợp nhất?",
        "So ROE mẹ với ROA hợp nhất của GVR năm 2024 theo số lần, mẫu số chỉ là số cuối năm.",
    ]),
    ("D417", "POW", "FY2025", [
        "Đà tăng LNST hợp nhất của POW năm 2025 hơn đà tăng năm 2024 mấy điểm phần trăm?",
        "Tăng trưởng LNST hợp nhất của POW cải thiện bao nhiêu điểm phần trăm từ năm 2024 sang năm 2025?",
        "Chênh lệch giữa tăng trưởng LNST hợp nhất năm 2025 và năm 2024 của POW là bao nhiêu điểm phần trăm?",
        "POW tăng LNST hợp nhất năm 2025 nhanh hơn năm trước đó bao nhiêu điểm phần trăm?",
    ]),
    ("D421", "MSN", "FY2023", [
        "Lợi ích không kiểm soát của MSN thay đổi bao nhiêu trong năm 2023 sau khi trừ LNST thuộc nhóm cổ đông này? Trả VND.",
        "Lấy lợi ích cổ đông không kiểm soát của MSN cuối năm 2023 trừ đầu năm, rồi trừ tiếp LNST của nhóm này, còn bao nhiêu VND?",
        "Năm 2023, mức tăng lợi ích cổ đông thiểu số của MSN chênh bao nhiêu VND so với phần LNST họ được hưởng?",
        "Biến động số dư lợi ích không kiểm soát năm 2023 của MSN trừ LNST của cổ đông không kiểm soát là bao nhiêu VND?",
    ]),
    ("D422", "SAB", "FY2023", [
        "Cuối năm 2023, nợ phải trả của SAB bằng bao nhiêu phần trăm tổng tài sản?",
        "Nợ phải trả trên tổng tài sản của SAB tại 31/12/2023 là bao nhiêu?",
        "Tổng tài sản của SAB cuối năm 2023 được tài trợ bằng nợ phải trả theo tỷ lệ bao nhiêu?",
        "Tỷ trọng nợ phải trả trong tổng tài sản của SAB cuối năm 2023?",
    ]),
    ("D426", "POW", "FY2025", [
        "Tính một ROE năm 2025 của POW dùng chung cho cả cổ đông mẹ lẫn toàn tập đoàn.",
        "Cho một con số ROE năm 2025 của POW vừa cho cổ đông mẹ vừa cho cả tập đoàn.",
        "ROE năm 2025 của POW là bao nhiêu? Tôi chưa rõ nên lấy phần cổ đông mẹ hay toàn bộ.",
        "POW năm 2025 có ROE bao nhiêu? Có hai cách tính theo cổ đông mẹ và theo toàn tập đoàn, tôi chưa chọn.",
    ]),
    ("D427", "SAB", "FY2023", [
        "SAB năm 2023: ROE toàn bộ so với ROE mẹ là mấy lần? Vốn lấy bình quân đầu và cuối năm.",
        "Nếu coi ROE mẹ của SAB năm 2023 là 1 thì ROE toàn bộ là bao nhiêu? Vốn bình quân đầu và cuối năm.",
        "ROE toàn tập đoàn của SAB năm 2023 lớn gấp bao nhiêu lần ROE cổ đông mẹ, dùng vốn bình quân đầu cuối năm?",
        "ROE toàn bộ trên ROE mẹ của SAB năm 2023, vốn bình quân đầu cuối năm, đơn vị lần?",
    ]),
]


def _codes(question: str, plan: dict[str, Any]) -> list[str]:
    issues = verify_c22_response(question, parse_c22_response(plan), known_tickers=KNOWN)
    return sorted({i.code for i in issues})


def _mask(text: str) -> str:
    """Bỏ mã, năm và phần quy ước chung của Dev 38 để so cách đặt câu."""
    text = text.split(" Dùng đúng phiên bản BCTC")[0]
    text = re.sub(r"\b(?:SYN_[A-Z]+|[A-Z]{3})\b(?<!ROE)(?<!ROA)", "<mã>", text)
    return re.sub(r"\b20\d{2}\b", "<năm>", text).strip()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    with (ROOT / "benchmark/dev/phase4/tasks.csv").open(encoding="utf-8-sig", newline="") as fh:
        dev27 = {r["id"]: r["question"] for r in csv.DictReader(fh)}

    totals = {"gốc": [0, 0, 0], "diễn đạt khác": [0, 0, 0], "diễn đạt khác, vòng 2": [0, 0, 0]}
    rounds = [("diễn đạt khác", c) for c in CASES] + [("diễn đạt khác, vòng 2", c) for c in CASES_ROUND2]
    seen: set[str] = set()
    for group, (qid, ticker, period, variants) in rounds:
        gold, wrong = _gold_plan_for_case(qid, ticker, period), _wrong_plan(qid, ticker, period)
        for idx, question in enumerate([dev27[qid], *variants]):
            if idx == 0 and qid in seen:
                continue
            seen.add(qid)
            false_alarm, caught = _codes(question, gold), _codes(question, wrong)
            row = totals["gốc" if idx == 0 else group]
            row[0] += 1
            row[1] += bool(false_alarm)
            row[2] += not caught
            tag = f"{qid}.{idx}" + (" v2" if idx and group.endswith("vòng 2") else "")
            print(f"{tag} | chặn nhầm: {', '.join(false_alarm) or '-'} | bắt lỗi: {', '.join(caught) or 'BỎ LỌT'} | {question}")
    print()
    for name, (n, fa, miss) in totals.items():
        print(f"{name}: {n} câu, chặn nhầm kế hoạch đúng {fa}/{n}, bỏ lọt kế hoạch sai {miss}/{n}")

    raw = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_text(encoding="utf-8"))
    dev38 = raw if isinstance(raw, list) else raw.get("cases") or raw["questions"]
    questions = dict(dev27) | {(r.get("question_id") or r["id"]): r["question"] for r in dev38}
    print(f"\nĐộ giống giữa ví dụ trong prompt ({C22_PROMPT_VERSION}) và {len(questions)} câu Dev, sau khi che mã và năm (>= 0,80):")
    for example, _ in _EXAMPLES:
        sims = [(difflib.SequenceMatcher(None, _mask(example), _mask(q)).ratio(), i) for i, q in questions.items()]
        # So thêm với riêng câu hỏi đầu tiên, vì Dev 38 thường kèm một câu chú thích sau dấu hỏi.
        sims += [(difflib.SequenceMatcher(None, _mask(example), _mask(q.split("?")[0] + "?")).ratio(), i) for i, q in questions.items()]
        best: dict[str, float] = {}
        for score, i in sims:
            best[i] = max(best.get(i, 0.0), score)
        hits = sorted(((s, i) for i, s in best.items() if s >= 0.80), reverse=True)
        print(f"- {example}\n    " + (", ".join(f"{i} ({s:.2f})" for s, i in hits) or "không có"))


if __name__ == "__main__":
    main()
