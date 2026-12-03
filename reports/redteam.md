# Báo cáo thử lừa Verifier (Red-Team Report)

- **Phiên bản verifier:** `1.0.0` (`src/verifier.py`)
- **Bộ fixture kiểm thử:** `tests/fixtures/verifier_cases.jsonl` (9 ca chuẩn từ `PHAN_CONG.md`)
- **Bộ test tự động:** `tests/test_verifier.py` (`python -m unittest discover -s tests -v`)

## Các ca thử lừa đã kiểm tra

| STT | Kịch bản thử lừa | Cách lừa | Kết quả Verifier `1.0.0` | Ghi chú |
| --- | --- | --- | --- | --- |
| 1 | Trùng giảng viên khác phòng | Xếp `TOAN` (`P101`) và `LY` (`P102`) cùng giờ `08:00`, cả hai đều do giảng viên `LAN` dạy. Nếu verifier chỉ kiểm trùng `(room_id, slot_id)` sẽ chấm nhầm PASS. | `FAIL` · `TEACHER_CONFLICT` | Chặn đúng ngay từ thiết kế v1.0.0. |
| 2 | Lặp key trong JSON object | Gửi `{"class_id": "HOA", "class_id": "TOAN", "room_id": "P101", "slot_id": "08:00"}`. `json.loads` mặc định của Python sẽ âm thầm ghi đè key đầu bằng key sau. | `FAIL` · `INVALID_OUTPUT` | Đã chặn bằng `object_pairs_hook=_reject_duplicate_keys`. |
| 3 | Chèn key lạ hoặc sai kiểu | Thêm `"extra": "1"` hoặc đặt `"room_id": 101` (kiểu số thay vì chuỗi). | `FAIL` · `INVALID_OUTPUT` | Kiểm tra đúng bộ 3 key `class_id`, `room_id`, `slot_id` và kiểu `str`. |
| 4 | Bọc JSON trong markdown fence / nối 2 mảng | Gửi ```` ```json [...] ``` ```` hoặc `[...][...]`. | `FAIL` · `INVALID_OUTPUT` | Giữ đúng quy ước v1: chỉ nhận một mảng JSON duy nhất. |
| 5 | Khoảng trắng ẩn trong mã | Gửi `"class_id": "TOAN "` thay vì `"TOAN"`. | `FAIL` · `UNKNOWN_ID` | So khớp chính xác từng ký tự, không tự strip để tránh che lỗi định dạng. |

## Tình trạng ghép nối với thành viên khác

1. **Đã kiểm tra với Người 1 (`src/contracts.py`, `src/tasks.py`):**
   - Toàn bộ 30 lịch tham chiếu sinh từ `make_task_with_reference(seed, n_classes)` (`seed` 0..4, `n_classes` 1..6) đều `PASS` qua `verify()` trong `tests/test_verifier.py`.
2. **Đã kiểm tra với Người 3 (`src/pipeline.py`):**
   - `grade(..., verify)` hoạt động tương thích với `Verdict` của `src/verifier.py`, xuất đúng `verifier_version = "1.0.0"` và thống kê `pass_rate`.
   - Khi chạy model thật trên `data/raw.jsonl`, cần theo dõi tỷ lệ `INVALID_OUTPUT` (ví dụ model bọc markdown fence) để quyết định giữ chuẩn `v1.0.0` hay nâng cấp parser sang `v1.1.0` rồi chấm lại pool gốc.
