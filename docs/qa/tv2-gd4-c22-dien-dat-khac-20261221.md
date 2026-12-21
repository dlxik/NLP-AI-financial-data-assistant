# TV2 thử C2.2 v0.7.1 với cách diễn đạt khác

Ngày 21/12/2026 · TV2 gửi Lanh, Hiền, Linh · Mã tại `95d6da9` · Không gọi mô hình, không dùng 36 câu giữ riêng

## Kết luận

**Điểm Dev của v0.7.1 chưa cho biết C2.2 xử lý câu mới tốt đến đâu.** Có hai lý do:

1. **Hai ví dụ mới trong prompt gần như trùng câu Dev.** Khi bỏ các câu trùng, mức tăng 21 → 27 trên Dev 38 chỉ còn 21 → 22.
2. **Verifier phụ thuộc vào cách đặt câu.** Với 6 câu Dev nguyên văn, verifier không chặn nhầm kế hoạch đúng nào. Với 24 câu cùng ý nhưng diễn đạt khác, nó chặn nhầm 10 câu.

Chưa nên khóa cấu hình để chạy mù trước khi xử lý hai điểm này.

## Việc cần làm

| Người | Việc |
|---|---|
| Lanh | Thay hai ví dụ trùng Dev trong prompt, rồi chạy lại 3B và 7B (mục 1) |
| Lanh | Sửa ba quy tắc chặn nhầm trong verifier (mục 2) |
| Hiền | Quyết định có thêm bốn câu hỏi lại ở mục 3 vào Dev không |
| Linh | Khi báo điểm Dev của v0.7 và v0.7.1, tách riêng 7 câu trùng ví dụ |

## 1. Ví dụ trong prompt trùng câu Dev

So sau khi che mã và năm. Với Dev 38 chỉ so câu hỏi chính, bỏ phần chú thích phía sau.

| Ví dụ trong `c22-prompt-0.7` | Câu Dev trùng | Độ giống |
|---|---|---:|
| "ROA năm 2024 của SYN_Y bằng bao nhiêu theo tỷ lệ nếu lấy LNST hợp nhất chia tài sản bình quân đầu và cuối năm?" | D413 | 1,00 |
| "Nợ phải trả trên tổng vốn chủ của SYN_M tại 31/12/2024 bằng bao nhiêu lần?" | D2R14, 18, 22, 26, 30, 34 | 0,97 |

Năm ví dụ còn lại không giống câu Dev nào ở ngưỡng 0,80. Mã giả lập không đủ để tránh trùng, vì mô hình vẫn thấy nguyên cách hỏi và lời giải.

**Ảnh hưởng tới điểm**, tính từ [báo cáo của Lanh](phase4-tv3-dev-experiments-20261220.md), chế độ `repair`:

| Tập | So sánh | Toàn bộ | Bỏ câu trùng ví dụ |
|---|---|---:|---:|
| Dev 38 `legacy`, 3B | v0.6 → v0.7 | 21/38 → 27/38 | 21/32 → 22/32 |
| 9 câu Dev 27, 7B | v0.6 → v0.7.1 | 7/9 → 8/9 | 7/8 → 7/8 |
| Đủ 27 câu, 3B | v0.5 → v0.7.1 | 7/27 → 6/27 | Chưa tính, cần log từng câu |

Riêng 7B từng làm đúng D413 ở bản v0.4, khi chưa có ví dụ này, nên không thể nói câu đó đúng chỉ nhờ ví dụ.

Kết quả 8/9 của 7B được đo trên 9 câu đã dùng để sửa qua nhiều vòng. Trên đủ 27 câu, 3B chưa tăng. Phép đo cần nhất hiện nay là **7B trên 18 câu Dev còn lại**, chạy sau khi đã thay ví dụ.

## 2. Verifier với cách diễn đạt khác

Chọn 6 câu Dev, mỗi câu viết thêm 4 cách hỏi cùng ý. Mỗi câu được thử với kế hoạch chuẩn và một kế hoạch sai điển hình.

| | Câu gốc | Diễn đạt khác |
|---|---:|---:|
| Chặn nhầm kế hoạch đúng | 0/6 | **10/24** |
| Bỏ lọt kế hoạch sai | 1/6 | **10/24** |

Các câu diễn đạt khác do TV2 soạn để tìm điểm yếu, không phải mẫu ngẫu nhiên. Không dùng các con số này để ước lượng tỷ lệ lỗi thực tế.

### Chặn nhầm kế hoạch đúng

Đây là nhóm cần sửa trước, vì mô hình làm đúng vẫn bị yêu cầu sửa.

| Lỗi báo nhầm | Ví dụ bị chặn | Nguyên nhân | Đề xuất (chưa thử) |
|---|---|---|---|
| `missing_avg_step`, 4 câu | "…chỉ dùng số dư cuối năm, không lấy bình quân?" | Chỉ nhận "thay vì bình quân" và "không dùng bình quân" | Nhận mọi dạng phủ định đứng trước "bình quân": không lấy, không tính, không phải, chứ không |
| `period_not_in_question`, 3 câu | "LNST hợp nhất của POW năm 2025 tăng nhanh hơn năm 2024 bao nhiêu điểm phần trăm?" | Không cho tra năm 2023 nếu thiếu các cụm như trong D417 | Cho phép năm liền trước khi nó là kỳ gốc của `pct_change` |
| `ownership_scope_conflict`, 3 câu | "ROE toàn bộ của SAB năm 2023 bằng bao nhiêu lần ROE mẹ?" | Chỉ miễn khi có "cả hai phạm vi" hoặc "gấp mấy/bao nhiêu lần" | Miễn thêm "bằng bao nhiêu lần", "chia cho", "tỷ số" |

### Bỏ lọt kế hoạch sai

| Lỗi trong kế hoạch | Bỏ lọt | Cách hỏi làm verifier bỏ qua |
|---|---:|---|
| D415: dùng ROE/ROA có mẫu số bình quân dù đề yêu cầu số cuối năm | 4/4 | Các dạng phủ định "bình quân" nêu trên |
| D410: dùng số dư `nci` thay cho lợi nhuận | 3/4 | "cổ đông thiểu số", "không thuộc về cổ đông công ty mẹ", "sau khi trừ phần cổ đông mẹ" |
| D404: chia ngược LNST hợp nhất cho LNST mẹ | 2/4 | "mấy phần trăm", "bao nhiêu %" |
| D427: chia ngược ROE mẹ cho ROE toàn bộ | 1/4 | "cao gấp mấy lần"; câu gốc D427 cũng bị bỏ lọt |

Ba câu D427 còn lại có báo lỗi, nhưng hai câu chỉ do báo nhầm xung đột phạm vi, vốn chặn cả kế hoạch đúng.

## 3. Câu hỏi lại không gợi ý sẵn đáp án

D425 và D426 nhắc thẳng đến việc xác nhận hoặc hỏi lại. Bốn câu dưới đây chỉ nêu mâu thuẫn:

1. "ROE năm 2025 của POW là bao nhiêu nếu lấy LNST toàn tập đoàn chia vốn cổ đông mẹ?"
2. "Tính một con số ROE hợp nhất toàn bộ của cổ đông mẹ POW năm 2025."
3. "ROE toàn bộ tính cho cổ đông công ty mẹ của POW năm 2025 là bao nhiêu?"
4. "Cho tôi ROE năm 2025 của POW, vừa theo LNST mẹ vừa theo LNST toàn bộ, gộp thành một số."

Verifier xử lý đúng cả bốn câu: chấp nhận khi hỏi lại và chặn khi tự chọn ROE mẹ. Chưa biết mô hình có tự hỏi lại ngay lần đầu không, nên khi chạy cần báo riêng `first_pass`.

**Hiền cần quyết định câu 1.** Câu này nêu đủ công thức nên vẫn tính được, nhưng tử số và mẫu số khác phạm vi. Prompt hiện coi trường hợp này là phải hỏi lại.

## Chạy lại

```powershell
python scripts/probe_c22_paraphrases.py
```

Lệnh chạy vài giây, không cần Snapshot hay Ollama, và in kết quả từng câu. Sau khi sửa verifier, nên soạn thêm cách hỏi mới thay vì chỉ sửa cho qua 24 câu này.
