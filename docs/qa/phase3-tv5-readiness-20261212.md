# TV5 — kiểm tra sẵn sàng chấm Giai đoạn 3 (12/12/2026)

Phạm vi: kiểm tra cục bộ trên nhánh `linh` sau khi đồng bộ `main` tại `c51a818`. Đây là kiểm tra đầu vào và công cụ chấm, **không phải kết quả Test mù**. Không đưa câu Test, Gold, nhãn từng câu hay log riêng vào Git.

## Đã kiểm

- Snapshot v1.0 `fact_financials_vn30_v1.0.csv` có SHA-256 khớp phiếu niêm phong của TV4. Gói Test/Gold v2 và cả ba thành viên được niêm phong bên trong ZIP đều khớp SHA-256; có 42 câu hỏi và 42 dòng Gold. Không sửa gói nguồn.
- Bộ chấm TV5, bộ chuyển Gold và giao thức chuẩn bị/thu log chạy qua kiểm thử riêng; `node --test benchmark/phase3/protocol.test.mjs` đạt 6/6. `python -m pytest -q` qua toàn bộ khi chỉ dùng các tệp đang có trong repo; các phép thử này dùng fixture, chưa chấm Test thật.
- `runs/phase3/` chưa có session Test mù, `collected.jsonl` hoặc cấu hình chạy chính thức. Mapping `metric_by_family` riêng vẫn ở trạng thái chưa duyệt: Gold niêm phong không chứa trường `metric`, trong khi scorer so khớp trường đó. Không tự suy tên `metric` từ câu Test hay đầu ra model.

## Chặn bản build đóng băng

`configs/phase3_builds_manifest.json` ghi SHA-256 B0 là `98b7f5a6fd13c0dc1af8e8b5be697f2f00c70a141d207015572a4f19d17c5370` và C là `c035af9b3172d932aa23f8da572156daa7d5d006161ce4dc93fa62872fb87ee3`. Hai ZIP này không có sẵn trên máy TV5 vì `artifacts/` bị Git ignore. Dựng thử bằng `python scripts/freeze_tv2.py` từ mã nguồn `main` hiện tại cho B0 `83c851f45e7773d8985f198f92bb19641ce344279520e3cf2c5c69497c13ed39` và C `83df0046f6b251766b12347045e58cfefab8fddeb68657b0a384d3d0d7e96fcf` — **không khớp manifest**. `freeze_tv2.py --check` chỉ xác nhận bản vừa dựng khớp chính mã nguồn hiện tại, không xác nhận nó là artifact đã niêm phong trước đó. Khi hai ZIP mới tồn tại, ca `test_freeze_phase3_builds_hashes_match_committed_artifacts` đỏ đúng theo thiết kế. TV5 đã xóa đúng ba tệp tạm do mình dựng (`b0-1.2.zip`, `c-1.0.zip`, `manifest.json`) để tránh vô tình dùng chúng làm bản chính thức.

Commit TV3 `300890b` có sửa `contract.py`, `llm_client.py`, `methods.py` và manifest A/B; cần TV2/TV3 xác nhận lại bao đóng B0/C, chọn dùng đúng ZIP hash cũ hoặc phát hành build/hash mới có phê duyệt. TV5 không tự sửa hash của bản đóng băng.

## Điều kiện để TV5 chấm chính thức

Theo Hiền (TV4), Cúc (TV2) và Lanh (TV3) đã xác nhận dùng `b0-1.2.zip` trên máy Hiền. SHA-256 của ZIP là `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`. Hiền cũng chuyển xác nhận của Cúc cho `c-1.0.zip` trên cùng máy. SHA-256 của ZIP là `437fb8c1544681aac3bec3e326594747fa07f37fee2b67b869a46630f7b2eb6b`. Hai hash đã được đối chiếu với manifest và cấu hình chạy nháp.

1. Theo ủy quyền của Hiền, TV4 chọn các tham số trong manifest cho lượt Test: B0/A/B/C, Ollama `qwen2.5:3b` Q4_K_M cho A/B/C, ngữ cảnh 8192 token, temperature 0, đầu ra tối đa 1024 token, seed 11/22/33 và tối đa 3 lần gọi ở chế độ tự sửa (gồm lần đầu). Trước khi mở phiên Test, TV4 cần kiểm tra môi trường chạy tách khỏi Gold.
2. TV4 đã chốt bảng tên `metric` cho 9 họ trước lượt chạy Test, theo ủy quyền của Hiền. SHA-256 của bảng riêng là `fda97b0b953cb1438ba1770d63575441afd97f7cf16cfdf61765878bd1d00a82`. Bộ chuyển Gold đã xử lý đủ 42 câu từ gói niêm phong. TV4 đối chiếu đủ 42 ID, họ, metric, trạng thái, giá trị và đơn vị. Lanh và Linh nhận bảng riêng để đối chiếu với cùng phiên bản.
3. TV4 chạy mù và bàn giao riêng nguyên session gồm `plan.json`, `custody.json`, `collected.jsonl`, `collection.json`. TV5 kiểm hash và chạy `scripts/score_phase3.py`; giữ mọi job thiếu/lỗi trong mẫu số, báo cáo theo run/họ, 5 cặp nhất quán và bootstrap theo họ. Không công bố điểm trước khi có log thật.

## Kiểm tra tiếp trên máy TV5, sau khi nhóm merge

TV5 đã nhận bảng `tv5-metric-map.reviewed.json` từ Hiền, kiểm SHA-256 khớp `fda97b0b953cb1438ba1770d63575441afd97f7cf16cfdf61765878bd1d00a82`, chuyển khỏi Downloads vào thư mục Test riêng bị Git ignore. Công cụ đã đối chiếu gói niêm phong và tạo Gold scorer riêng cho đủ 42 câu thuộc 9 họ (40 `ok`, 2 `needs_clarification`), không sửa ZIP gốc. **Chưa có session Test mù trên máy TV5**, nên chưa có điểm chính thức.

Năm cặp hiện có trong phiếu TV5 là cặp kiểm **nhất quán cùng đáp số**, không phải cặp **đối lập cho kết quả khác nhau** theo `kehoach.md` mục 4.1. Metadata của 42 câu Test niêm phong không gắn `pair_id`; TV5 cần TV4 bàn giao danh sách cặp đối lập Test nếu muốn công bố chỉ số này. Bộ chấm đã tách riêng hai loại cặp và không tự đổi nhãn. Ma trận lỗi chẩn đoán và faithfulness cũng chờ sổ ca đã rà, log truy vấn chuẩn và log test đảo thực thể; không suy nguyên nhân từ kết quả chính đơn lẻ.

ZIP B0/C dựng lại trên máy TV5 dùng phiên bản thư viện cục bộ nên có hash khác ZIP Hiền đã khóa. Theo cập nhật của `freeze_tv2.py`, `built_with` phụ thuộc môi trường build; TV5 không coi ZIP vừa dựng là bản chính thức và đã dọn ba tệp tạm. Việc **chấm log** không cần chạy lại build B0/C trên máy TV5; phải đối chiếu session với cấu hình và hash đã khóa trước khi chấm.
