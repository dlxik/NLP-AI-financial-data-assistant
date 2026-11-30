# data/ (TV1)

| Thư mục / tệp | Nội dung | Commit? |
|---|---|---|
| `raw/` | BCTC gốc (PDF), dữ liệu tải từ nguồn cấu trúc. Bản pilot nằm ở `raw/pdfs/<TICKER>/`. | ❌ (bản quyền, dung lượng) |
| `pilot/` | Snapshot pilot 5 mã (GĐ1), tạo bởi `python -m fin_assistant.etl.pilot_snapshot`. | ❌ |
| `snapshots/` | Snapshot v1.0 đã khóa: `fact_financials` (long) + bảng wide + metadata + hash | ❌ chỉ commit **manifest/hash** nếu cần |
| `reference/pilot_fact_financials_v0.1.csv` | **27 dòng pilot đã commit** — nạp được vào `FactStore` TV2 | ✅ |
| `reference/pilot_pdf_manifest_2021_2026.csv` | Checklist 115 báo cáo; 5 PDF pilot có URL + SHA-256, trạng thái `VERIFIED` | ✅ |
| `reference/pilot_pdf_verification.json` | Biên bản đối chiếu 5/5 hash PDF nguồn | ✅ |

- Schema ETL pilot TV1: [đặc tả `fact_financials`](../docs/data/tv1_fact_financials_schema.md).
- Hợp đồng đầu vào TV2: [đặc tả số liệu và thời gian](../docs/specs/dac-ta-quy-tac-so-lieu-va-thoi-gian.md), mục 2.
- Bàn giao pilot, ánh xạ schema và PDF nguồn: [tv1_pilot_handoff.md](../docs/data/tv1_pilot_handoff.md).
- Schema TV1/TV2 đã khớp qua `fin_assistant.etl.semantic_adapter.build_fact_store(...)`; không đưa thẳng `fact_financials` vào `FactStore` khi chưa qua adapter.
