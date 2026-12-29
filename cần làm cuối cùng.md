# Việc cần làm cuối cùng trước nghiệm thu

Cập nhật ngày 28/12/2026 theo `main` tại `3b88241`. Dự án đã có Snapshot VN30, 100 mẫu kiểm toán dữ liệu, bộ chỉ số và benchmark 110 câu ban đầu. Thí nghiệm chính GĐ3 đã có bảng so sánh B0/A/B/C trên 42 câu. Phần còn mở là vòng kiểm chứng C2.2, quyết định phiên mù GĐ4 và nghiệm thu demo M5. [Mục tiêu M1–M5 và kết quả GĐ3](docs/reports/tien-do-20261215/bao-cao-tien-do-gui-giang-vien.md#6-đối-chiếu-mục-tiêu-m1m5-kế-hoạch-gđ4--câu-hỏi-xin-ý-kiến-giảng-viên).

## 1. Chốt vòng Dev

- [x] **Cúc (TV2)** rà độc lập 27 kế hoạch chuẩn sau bản sửa `72c7426` và ghi kết quả cho Lanh. 27/27 đạt. Ba sửa nhỏ ở verifier đã gộp, Cúc xác nhận `f112091` ngày 29/12. [Phiếu TV2](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md) · [Checklist Dev](docs/qa/phase4-dev-gate-handoff-20261227.md#rà-ngoại-tuyến-sau-bộ-c).
- [x] **Lanh (TV3)** chạy hai lượt Dev-27 gốc và một lượt Dev-38 trên `f112091` sau xác nhận của Cúc. ZIP kết quả, runtime metadata và SHA-256 từng lượt đã có trong [gói bàn giao TV5](artifacts/phase4/tv5-log-handoff.md).
- [x] **Lanh** chạy đủ 27 câu bộ D trên cùng commit, Snapshot, cấu hình và môi trường của hai lượt Dev-27 gốc. [Gói kết quả bộ D](artifacts/phase4/tv5-log-handoff.md#c22-bộ-d-tại-f112091).
- [x] **Hiền (TV4)** xác nhận và giải thích hai hash câu hỏi trong manifest bộ D. — *`1abf89b53d2839da26c28382f00ce4fdcbd4d758cba4824f76792657efa5f7d8` (`manifest.questions_sha256`) là SHA-256 thực tế của 27 câu bản cuối bộ D trong `dev27-d-private.zip`; `9f14555960fdd21d958e537185e52e7de836a67f8722977ba30f0c6c0a0f7d3a` ở trường lồng `manifest.sha256["questions.for-runner.json"]` là hash câu hỏi của `dev27-original.zip` còn sót từ template khi đóng gói, không đóng gói lại ZIP (`a3bfab98…`).* [Biên bản đối chiếu](docs/qa/phase4-dev-gate-handoff-20261227.md#bàn-giao-b0-và-bộ-diễn-đạt-lại-vòng-tiếp-theo).
- [x] **Linh** kiểm SHA-256 và đối chiếu bảng chấm B0 của Hiền cho bộ B/C. Hiền và Linh đăng ký Gold, scorer và hash cho vòng mới. Linh chấm độc lập các lượt mới, báo song song điểm Dev-38 theo Gold lịch sử và chính sách kỳ ROE đã đăng ký. — *Đã kiểm SHA-256 5/5 gói ZIP và chấm lại bằng `scripts/score_phase4.py`: Dev-27 gốc 2 lượt đều `21/27` (`17/23` số, `0` sw, trùng byte `40a1cef8…`), Bộ D `19/27` (`15/23` số, `2` sw, giảm đúng 2 câu), Dev-38 `33/38` Gold lịch sử / `38/38` (`0` sw) theo chính sách kỳ ROE 5 ID, B0 bộ B `2/27` & bộ C `1/27` trùng byte. Đạt đủ tiêu chí cổng Dev để nhóm ký khóa.* [Phiếu chấm `f112091`](docs/qa/tv5-gd4-f112091-independent-check-20261229.md) · [Gói bàn giao TV5](artifacts/phase4/tv5-log-handoff.md) · [Quyết định nhãn ROE](docs/qa/tv5-gd4-dev-c-va-roe-period-decision-20261228.md).

Tại `f112091`, hai lượt Dev-27 gốc đều đạt 21/27 đúng hành vi, 17/23 đúng số và 0 sai âm thầm theo chấm cục bộ. Bộ D đạt 19/27 đúng hành vi, 15/23 đúng số và 2 sai âm thầm, giảm đúng 2 câu đúng hành vi. Dev-38 đạt 33/38 đúng hành vi theo Gold lịch sử. Chờ TV5 chấm độc lập và nhóm quyết định cổng. [Kế hoạch vòng 2](docs/qa/ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev).

## 2. Quyết định và thực hiện phiên mù GĐ4

- [x] **Cúc, Hiền và Lanh** xác nhận bản B0 thực sự được nạp nếu nhóm chọn B0 cho phiên mù. TV4 đề nghị bản đóng băng `b0-1.2.zip`, SHA-256 `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`. Từ `ee768bf` và `384d3cd`, runner bắt buộc `--b0-zip` cho `draft` và `live`, chạy B0 từ gói đóng băng và ghi hash gói vào hồ sơ khóa. Đã đối chiếu khớp `1c20a9fa…` trong `lock.approved.json` (`160162cf…`). [Runner](scripts/tv4_blind.py) · [Phiếu TV2, mục 4](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md#4-bản-b0-mà-runner-phiên-mù-nạp).
- [x] **Chi (TV1)** chuyển xác nhận Snapshot và hồ sơ nguồn đã chuẩn bị vào biên bản khóa của đúng phiên. Giữ ghi chú các ngoại lệ nguồn và giới hạn ETL trong hồ sơ bàn giao. — *Đã đưa vào [biên bản chốt cổng và mở phiên mù ngày 29/12](docs/qa/phase4-blind-gate-decision-20261229.md).* [Hồ sơ TV1](docs/qa/phase4-dev-gate-handoff-20261227.md#chi--tv1--dữ-liệu-và-nguồn).
- [ ] **Cả nhóm** ghi quyết định cổng và ký khi đủ điều kiện. **Hiền và Linh** khóa manifest với hash Gold, scorer và biên bản. Sau khi khóa, Hiền chạy phiên 36 câu giữ riêng, chuyển log cho Linh chấm, đối chiếu và tái lập độc lập. — *5/5 thành viên đã ký mở phiên mù tại [biên bản 29/12](docs/qa/phase4-blind-gate-decision-20261229.md) (`decision_sha256: d5354167…`, `TV4_LOCK_SHA256: 160162cf…`, `scorer_sha256: d09cf986…` toàn LF); đang chạy phiên mù 252 lượt tại `f112091`.* [Quy trình khóa, chạy và chấm](docs/qa/tv4-gd4-chay-mu.md).

## 3. Nghiệm thu demo M5 và bàn giao dự án

- [ ] **Lanh và Linh** kiểm chéo từ giao diện demo đến trang, dòng và ô PDF gốc trên một số ca có nguồn xác minh. Kiểm cả hành vi hỏi lại, thiếu dữ liệu, công thức và phiên bản báo cáo hiển thị. Việc này có thể làm song song với vòng Dev. [Demo M5](scripts/demo_m5_app.py).
- [ ] **Lanh** cập nhật README về trạng thái GĐ4, cách cài và chạy demo, đầu vào Snapshot/CSV locator và các bước tái lập kết quả. **Linh** chạy lại bảng chính trên môi trường sạch và ghi biên bản tái lập. [Script tái lập GĐ4](scripts/run_phase4_reproduce.py).
- [ ] **Cả nhóm** chốt báo cáo cuối và hồ sơ M1–M5. Tách kết quả chính GĐ3, đối chứng Dev GĐ4 và kết quả phiên mù GĐ4 theo đúng phạm vi. Ghi đủ mẫu số, bốn đại lượng, bootstrap theo họ câu, phân tích lỗi và giới hạn còn mở. [Tiêu chí nghiệm thu](kehoach.md#52-tổng-kết-cuối-giai-đoạn-4-nghiệm-thu-toàn-dự-án).

## Kiểm tra kỹ thuật đã thực hiện

Trên `3b88241`, có **974 test Python đạt**, 1 test bỏ qua vì thiếu `PyMuPDF`, **22 test Node đạt** và **4/4 ca demo mẫu** chạy qua trên máy Lanh. Lượt kiểm này xác nhận vận hành cục bộ. Kiểm tra độc lập đến ô PDF và tái lập trên môi trường sạch vẫn nằm trong checklist M5.
