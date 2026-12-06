# configs/

Cấu hình được **đóng băng** cùng Snapshot và các bản build chạy thí nghiệm:

- `rules.*.json`: giá trị `RuleConfig` của semantic layer (ngưỡng mẫu số gần 0, cách tính VCSH bình quân, chính sách kỳ gần nhất đa mã). Bản đề xuất xem mục 8 của [đặc tả 4.3–4.4](../docs/specs/dac-ta-quy-tac-so-lieu-va-thoi-gian.md). Nhóm chốt tại Cổng GĐ1. Bản hiện hành: `rules.v1.json` = `RuleConfig()` mặc định (test `tests/semantic/test_rules_config_file.py` báo lỗi nếu file lệch code); nạp bằng `RuleConfig(**json.load(f))`.
- `llm.*.json` (TV3): mô hình, phiên bản API, `temperature`, `seed`, định dạng log.
- `prompts/method_c_v1.txt` (TV2): system prompt đóng băng của Phương pháp C (`c-prompt-1.0`, bản sao từng byte của `fin_assistant.method_c.SYSTEM_PROMPT`; sinh lại bằng `python scripts/freeze_tv2.py`).

Không đặt khóa API ở đây. Khóa để trong `.env`, file này đã bị chặn commit.
