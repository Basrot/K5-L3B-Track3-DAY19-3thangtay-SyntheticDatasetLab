# Phân công LAB 19 · Xếp lịch học mini

Nhóm chốt đề tài **xếp lịch học mini bằng Python**. Model nhận danh sách lớp, phòng, khung giờ và trả về một lịch dưới dạng JSON. Verifier chấm lịch bằng code. Pipeline lưu câu trả lời gốc rồi xuất mẫu đạt, mẫu bị loại và thống kê.

Phạm vi ban đầu là **4 lớp, 2 phòng, 3 khung giờ**. Đây là nhiệm vụ một lượt, nên mỗi lần gọi model chỉ yêu cầu một lịch hoàn chỉnh. Các file code và dữ liệu được nêu dưới đây là phần nhóm sẽ triển khai. Xem [rubric](RUBRIC.md) và điền tên cùng bằng chứng đóng góp vào [TEAM.md](TEAM.md).

## 1. Luật bài toán và giao diện chung

Một lịch đạt khi thỏa cả bốn điều:

1. Mỗi lớp trong đề xuất hiện đúng một lần và mọi mã lớp, phòng, giờ đều có trong đề.
2. Sức chứa phòng lớn hơn hoặc bằng sĩ số của lớp.
3. Mỗi phòng chỉ có tối đa một lớp trong một khung giờ.
4. Mỗi giảng viên chỉ dạy tối đa một lớp trong một khung giờ, kể cả khi hai lớp dùng hai phòng khác nhau.

Quy ước v1 là một mảng JSON duy nhất, mỗi phần tử có đúng ba trường chuỗi `class_id`, `room_id` và `slot_id`. Thứ tự các lớp không ảnh hưởng kết quả. Prompt ghi rõ định dạng và bốn luật. Lời giải mẫu của bộ sinh được lưu riêng. Verifier chấp nhận mọi lịch thỏa luật.

| Thành phần | Giao diện đề xuất |
| --- | --- |
| Bộ sinh | `make_task(seed, *, n_classes=4) -> Task`. Cùng seed và cấu hình cho cùng một đề. |
| Task | `task_id`, `seed`, `classes` (mỗi lớp có `id`, `teacher_id`, `size`), `rooms` (mỗi phòng có `id`, `capacity`), `slots` (danh sách mã giờ). ID lớp và phòng là duy nhất trong đề. |
| Prompt | `render_prompt(task) -> str`. Đưa vào model danh sách lớp, phòng, giờ, luật và định dạng trả lời. |
| Verifier | `verify(task, raw_output) -> Verdict`. Trả `passed`, `reason_code`, `reason` và `verifier_version`. |
| Pipeline | Dùng task và câu trả lời gốc để chấm. Mỗi lượt lưu đề, prompt, `run_id`, tên model, cấu hình sinh và trạng thái gọi model. |

## 2. Đề và lịch mẫu để bắt đầu song song

| Mã lớp | Giảng viên | Sĩ số |
| --- | --- | ---: |
| TOAN | LAN | 35 |
| LY | LAN | 20 |
| TIN | MINH | 25 |
| HOA | HOA | 20 |

Hai phòng `P101` và `P102` có sức chứa lần lượt là 40 và 25. Ba khung giờ là `08:00`, `10:00` và `13:00`.

Lịch mẫu đạt:

```json
[
  {"class_id": "TOAN", "room_id": "P101", "slot_id": "08:00"},
  {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
  {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
  {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"}
]
```

| Ca kiểm | Thay đổi so với lịch đạt | Kết quả mong đợi |
| --- | --- | --- |
| Phòng vừa đủ | Giữ nguyên. TIN có 25 người và dùng phòng 25 chỗ. | PASS |
| Trùng giảng viên | Đổi LY sang `08:00` và chuyển TIN sang `13:00` ở `P101`. Các phòng vẫn được đặt hợp lệ. | FAIL · `TEACHER_CONFLICT` |
| Trùng phòng | Chuyển HOA sang `08:00` ở `P102`. | FAIL · `ROOM_CONFLICT` |
| Phòng thiếu chỗ | Chuyển TOAN sang `13:00` ở `P102` và chuyển HOA sang `10:00` ở `P101`. | FAIL · `CAPACITY_EXCEEDED` |
| Thiếu lớp | Bỏ dòng HOA. | FAIL · `MISSING_CLASS` |
| Lặp lớp | Thêm một dòng TIN vào phòng `P101` lúc `13:00`. | FAIL · `DUPLICATE_CLASS` |
| Mã ngoài đề | Đổi phòng của HOA thành `P999`. | FAIL · `UNKNOWN_ID` |
| Sai định dạng | Trả chuỗi rỗng hoặc hai mảng JSON nối tiếp nhau. | FAIL · `INVALID_OUTPUT` |

## 3. Phân công cho ba người

| Thành viên | File hoặc thư mục phụ trách | Bàn giao |
| --- | --- | --- |
| Người 1 · điền họ tên/MSSV | `src/contracts.py`, `src/tasks.py`, `tests/test_tasks.py` | Bộ sinh đề theo seed, prompt, lịch chứng minh có lời giải và hướng dẫn chạy. |
| Người 2 · điền họ tên/MSSV | `src/verifier.py`, `tests/test_verifier.py`, `tests/fixtures/verifier_cases.jsonl`, `reports/redteam.md` | Verifier, kiểm thử các luật và báo cáo ca thử lừa verifier. |
| Người 3 · điền họ tên/MSSV | `src/model_client.py`, `src/pipeline.py`, `src/stats.py`, `configs/`, `data/`, README nộp bài | Pipeline gọi model, chấm lại từ dữ liệu thô, lọc, thống kê và hướng dẫn tái hiện. |

**Người 1 — Tạo đề.** Xếp trước một lịch hợp lệ với các cặp phòng/giờ khác nhau. Chọn sĩ số theo sức chứa phòng đã xếp và chỉ dùng lại cùng giảng viên ở các giờ khác nhau. Sau đó xuất đề công khai, xáo thứ tự lớp theo seed và giữ lịch tham chiếu riêng. Tự kiểm tính tái lập và kiểm các lịch tham chiếu đã tạo trước khi ghép verifier. Gửi Người 3 một đề cùng prompt để chạy thử sớm.

**Người 2 — Viết verifier.** Bắt đầu từ đề và các ca mẫu ở trên. Đọc JSON và kiểm kiểu dữ liệu, mã tra cứu, số lần xuất hiện của từng lớp và các xung đột. Ghi lại ít nhất một ca thử lừa, chẳng hạn hai lớp ở hai phòng nhưng cùng giờ và cùng giảng viên. Nếu verifier chấm sai, ghi kết quả trước/sau khi sửa và báo phiên bản mới để chấm lại dữ liệu. Verifier dùng đề công khai và câu trả lời gốc, nên có thể hoàn thiện độc lập với bộ sinh.

**Người 3 — Chạy model và làm dataset.** Dùng ngay đề mẫu để thử gọi model. Dùng câu trả lời mẫu và verifier giả để hoàn thiện lưu file và thống kê trong lúc chờ ghép module. Sau khi ghép, chạy pilot **10 đề × 3 lượt**, lưu cả output gốc và lý do chấm. Nếu model PASS gần như toàn bộ, thử tăng lên 5–6 lớp, vẫn giữ 2 phòng và 3 khung giờ, và gắn nhãn cấu hình riêng. Nếu nhiều FAIL, xem nguyên nhân trước khi đổi độ khó. Ví dụ, lỗi JSON hàng loạt là tín hiệu cần kiểm prompt và định dạng. Người 1 và Người 2 cung cấp nội dung task, luật, ca thử và giới hạn để Người 3 tổng hợp README.

## 4. Lịch làm trong 105 phút

| Thời gian | Người 1 | Người 2 | Người 3 |
| --- | --- | --- | --- |
| 0–10 phút | Xác nhận trường dữ liệu và gửi đề mẫu | Chuyển các ca mẫu thành fixture | Thử gọi model, xác nhận cấu hình chạy |
| 10–40 phút | Viết bộ sinh, prompt và kiểm lịch tham chiếu | Viết verifier và chạy fixture | Dùng mẫu để hoàn thiện pipeline và thống kê |
| 40–55 phút | Kiểm lịch tham chiếu với verifier thật | Chạy lại ca mẫu và sửa lỗi tích hợp | Ghép module và chạy một lượt xuyên suốt |
| 55–80 phút | Kiểm đề và điều chỉnh độ khó nếu cần | Chạy ca thử lừa, sửa và ghi kết quả | Chạy pilot và lưu dữ liệu gốc |
| 80–105 phút | Viết mô tả task và bằng chứng đóng góp | Chốt verifier, báo cáo và bằng chứng đóng góp | Chấm lại nếu cần, xuất dataset, hoàn thiện README và TEAM |

Mục tiêu nội bộ là có một lượt chạy toàn luồng vào **phút 55**. Mỗi người có thể làm trên một nhánh riêng từ `main` của fork Basrot. Phần dùng chung gồm hợp đồng dữ liệu do Người 1 quản lý, fixture do Người 2 quản lý, cấu hình chạy do Người 3 quản lý. Nếu thay đổi giao diện, báo hai người còn lại và cập nhật ca mẫu cùng lúc. Các nhánh và pull request của nhóm đều nhắm vào [fork Basrot](https://github.com/Basrot/K5-L3B-Track3-DAY19-3thangtay-SyntheticDatasetLab).

## 5. Dữ liệu và kiểm tra trước khi nộp

- `data/raw.jsonl` lưu một bản ghi cho mỗi lượt thử, gồm đề và cấu hình đủ để chấm lại. Lượt lỗi gọi model lưu trạng thái lỗi. `data/judged.jsonl` lưu PASS/FAIL hoặc lỗi và lý do. Dùng cùng một `run_id` để truy về bản ghi gốc.
- `data/accepted.jsonl` giữ các lượt PASS. `data/rejected.jsonl` lưu mẫu FAIL kèm lý do. Bản đầu giữ mọi lượt PASS để dễ đối chiếu số liệu. Nếu làm thêm bước loại trùng, ghi rõ quy tắc và báo riêng số mẫu bị loại trùng.
- `data/stats.json` báo tổng lượt thử, PASS, FAIL, lỗi chạy và số giữ. Tổng lượt thử bằng PASS + FAIL + lỗi chạy. Tính pass rate bằng PASS / (PASS + FAIL) khi có ít nhất một lượt được chấm. Output rỗng hoặc sai định dạng từ một lượt trả lời thành công tính FAIL. Nếu tất cả các lượt đều lỗi, ghi pass rate là không có dữ liệu.
- Khi verifier đổi, chấm lại pool gốc với một phiên bản thống nhất. Fixture, mock và lịch tham chiếu không tính vào số liệu model.
- Bộ nộp gồm code có lệnh chạy, dataset có mẫu loại kèm lý do và README một trang ghi đề tài, luật, model, cấu hình, số liệu, kết quả thử lừa và giới hạn. Ghi rõ phần nào chưa chạy và việc sử dụng AI nếu có. Mỗi người thêm bằng chứng đóng góp vào TEAM.md.
