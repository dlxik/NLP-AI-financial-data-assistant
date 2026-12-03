"""Ghi xác nhận tự kiểm của Hiền cho từng câu pilot."""

import json
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile


def main(folder: Path) -> None:
    register = folder / "review_register.json"
    questions = json.loads((folder / "pilot_questions.json").read_text(encoding="utf-8"))
    print("Chỉ gõ true khi Hiền đã tự tra nguồn và tự tính hoặc kiểm tra hành động.")
    print("Nhấn Enter để bỏ qua câu, hoặc gõ q để dừng. Mỗi xác nhận được lưu ngay.")
    for question in questions:
        original = register.read_bytes()
        records = json.loads(original)
        record = next(r for r in records if r["question_id"] == question["id"])
        if record["hien_checked_source"] and record["hien_recalculated"] and record["reviewed_at"]:
            continue
        print(f'\n{question["id"]} — {question["question"]}\n{record["notes"]}')
        while True:
            answer = input("Đã kiểm cả hai mục? [true / Enter / q] ").strip().lower()
            if answer in ("true", "", "q"):
                break
        if answer == "q":
            break
        if not answer:
            continue
        if register.read_bytes() != original:
            raise SystemExit("Sổ vừa được chỉnh ở nơi khác. Mở lại để dùng bản mới nhất.")
        record.update(hien_checked_source=True, hien_recalculated=True,
                      reviewer="Hiền", reviewed_at=date.today().isoformat())
        with NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write((json.dumps(records, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        Path(tmp.name).replace(register)
        print(f'Đã lưu {question["id"]}.')


if __name__ == "__main__":
    main(Path(__file__).resolve().parent)
