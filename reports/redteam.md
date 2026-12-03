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

## Kết quả pilot với model thật

Nhóm chạy Gemma 3 4B qua Ollama với `--ollama-json-schema` trên 10 đề, mỗi đề 3 lượt. Verifier `1.0.0` ghi nhận **7 PASS, 23 FAIL và 0 lỗi gọi model**. Cả 30 phản hồi đều qua bước kiểm tra định dạng của verifier, nên pilot có **0/30 lượt `INVALID_OUTPUT`**. Kết quả này áp dụng cho cấu hình có schema của lần chạy này.

| Lý do bị loại | Số lượt | Ví dụ thực tế |
| --- | ---: | --- |
| `CAPACITY_EXCEEDED` | 12 | Seed 0, lượt 1. Lớp `L04` có 32 người nhưng được xếp vào phòng `P102` chỉ chứa 25 người. |
| `TEACHER_CONFLICT` | 11 | Seed 3, lượt 1. Giảng viên `GV01` được xếp dạy `L03` và `L02` cùng lúc `08:00`. |

Schema giúp kiểm soát cấu trúc câu trả lời. Verifier vẫn kiểm sức chứa, xung đột phòng và xung đột giảng viên. Mỗi lượt FAIL ghi lý do đầu tiên mà verifier phát hiện. Nhóm giữ nguyên quy tắc chấm của `1.0.0` cho dataset này. Xem [phản hồi gốc](../data/pilot/gemma3-schema-v1/raw.jsonl), [mẫu bị loại](../data/pilot/gemma3-schema-v1/rejected.jsonl) và [thống kê](../data/pilot/gemma3-schema-v1/stats.json).
