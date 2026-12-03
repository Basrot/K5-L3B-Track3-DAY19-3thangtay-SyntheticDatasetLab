# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm: `3thangtay`
- Lớp: `L3B`
- Nơi nộp: [Fork Basrot/K5-L3B-Track3-DAY19-3thangtay-SyntheticDatasetLab](https://github.com/Basrot/K5-L3B-Track3-DAY19-3thangtay-SyntheticDatasetLab)
- Task nhóm chọn: Xếp lịch học mini theo sức chứa phòng, lịch giảng viên và khung giờ.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Thiều Thế Ngọc | 2A202603788 | Environment và bộ sinh đề |
|   2 | Trần Trọng Đức Tài | 2A202603732 | Verifier và thử lừa verifier |
|   3 | Nguyễn Gia Nam | 2A202603761 | Pipeline sinh, chấm, lọc dataset và README |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## ThieuTheNgoc-2A202603788

### Phần việc phụ trách

Phần environment của bài toán xếp lịch học mini, gồm [hợp đồng dữ liệu](src/contracts.py), [bộ sinh đề và prompt](src/tasks.py) và [kiểm thử bộ sinh](tests/test_tasks.py).

### Đóng góp cụ thể

- Viết `make_task` để sinh đề tái lập theo seed, mặc định 4 lớp, 2 phòng và 3 khung giờ. Có thể tăng lên 5–6 lớp để thử đề khó hơn.
- Tạo lịch tham chiếu trước để bảo đảm mỗi đề có lời giải. Lịch xếp đủ mỗi lớp đúng một lần, đúng mã trong đề, đủ sức chứa, không trùng phòng và không trùng giờ dạy của giảng viên. Bộ sinh xáo thứ tự lớp trước khi xuất đề.
- Viết `render_prompt` để đưa danh sách lớp, phòng, khung giờ, bốn luật và định dạng mảng JSON cho model. Lịch tham chiếu được giữ riêng để kiểm tra.
- Dùng Codex hỗ trợ triển khai bộ sinh, viết kiểm thử và kiểm tra tích hợp.

### Bằng chứng

- Commit `b0db632` triển khai environment. Verifier thật của nhóm (`1.0.0`) chấm PASS cả 600 lịch tham chiếu từ 100 seed cho mỗi cấu hình từ 1 đến 6 lớp.
- Khi thử qua pipeline bằng dữ liệu mẫu, 10 lịch hợp lệ được chấm PASS và 10 lịch thiếu lớp được chấm FAIL với lý do `MISSING_CLASS`.
- Chạy lại kiểm thử bộ sinh từ thư mục gốc của repo.

```text
python -m unittest discover -s tests -p test_tasks.py -v
```

## NguyenGiaNam-2A202603761

### Phần việc phụ trách

Phần 2 của lab gồm gọi model, lưu câu trả lời gốc, chấm lại bằng verifier, lọc mẫu và thống kê. Các file chính là [model client](src/model_client.py), [pipeline](src/pipeline.py), [thống kê](src/stats.py) và [kiểm thử pipeline](tests/test_pipeline.py).

### Đóng góp cụ thể

- Dùng đề và lịch mẫu để phát triển pipeline song song với bộ sinh đề và verifier. Tích hợp tùy chọn `--ollama-json-schema` để yêu cầu Ollama trả mảng JSON và lưu schema cùng câu trả lời gốc.
- Ghép bộ sinh đề và verifier của nhóm, chạy Gemma 3 4B trên 10 đề từ seed 0 đến 9, mỗi đề 3 lượt. Verifier `1.0.0` giữ 7/30 lượt PASS, loại 23 lượt và ghi nhận 0 lỗi gọi model. Trong 23 lượt bị loại, 12 lượt vượt sức chứa phòng và 11 lượt trùng giảng viên.
- Xuất dataset cùng lý do bị loại và cập nhật README với kết quả pilot và lệnh chấm lại. Đã dùng Codex hỗ trợ viết pipeline, kiểm thử và tổng hợp kết quả.

### Bằng chứng

- Commit pipeline `a7538f3` và commit schema cùng dataset pilot `bd6a47e`.
- [Dữ liệu gốc](data/pilot/gemma3-schema-v1/raw.jsonl), [mẫu giữ](data/pilot/gemma3-schema-v1/accepted.jsonl), [mẫu bị loại](data/pilot/gemma3-schema-v1/rejected.jsonl) và [thống kê](data/pilot/gemma3-schema-v1/stats.json).
- Chấm lại từ dữ liệu đã lưu bằng lệnh dưới đây. Kết quả tính lại được là 30 lượt, 7 PASS, 23 FAIL và 0 lỗi gọi model.

```text
python -m src.pipeline grade --raw data/pilot/gemma3-schema-v1/raw.jsonl --output-dir data/runs/pilot-regrade --verifier src.verifier:verify
```

## TranTrongDucTai-2A202603732

### Phần việc phụ trách

Phần 1 (Verifier và thử lừa verifier). Các file phụ trách: [verifier](src/verifier.py), [fixture kiểm thử](tests/fixtures/verifier_cases.jsonl), [kiểm thử verifier](tests/test_verifier.py) và [báo cáo thử lừa](reports/redteam.md).

### Đóng góp cụ thể

- Triển khai `verify(task, raw_output) -> Verdict` (`VERIFIER_VERSION = "1.0.0"`) kiểm tra chặt định dạng JSON v1 (mảng JSON duy nhất, đúng 3 trường chuỗi `class_id`, `room_id`, `slot_id`, không lặp key JSON) và 4 luật bài toán (`INVALID_OUTPUT`, `UNKNOWN_ID`, `DUPLICATE_CLASS`, `MISSING_CLASS`, `CAPACITY_EXCEEDED`, `ROOM_CONFLICT`, `TEACHER_CONFLICT`, `OK`).
- Chuyển 8 ca mẫu thành 9 ca fixture chuẩn, viết kiểm thử tự động (bao gồm kiểm chứng 30 lịch tham chiếu từ `make_task_with_reference` của Người 1 và tích hợp `grade()` với Người 3).
- Thực hiện 5 kịch bản thử lừa verifier (trùng giảng viên khác phòng cùng giờ, lặp key trong cùng JSON object gây ghi đè ngầm ở `json.loads`, chèn key lạ/sai kiểu, bọc markdown fence, khoảng trắng ẩn trong ID); tất cả đều bị verifier `1.0.0` chặn đúng.
- Có sử dụng AI coding assistant (Antigravity) hỗ trợ cài đặt verifier, viết kiểm thử và tổng hợp báo cáo.

### Bằng chứng

- Commit `ac716b0` (PR #2 `9ade590`) và commit `ba5c7ba` (PR #5 `e955928`).
- Chạy toàn bộ bộ kiểm thử (23/23 tests PASS) và chấm lại dữ liệu pilot (30 lượt: 7 PASS, 23 FAIL, 0 lỗi):

```text
python -m unittest discover -s tests -v
python -m src.pipeline grade --raw data/pilot/gemma3-schema-v1/raw.jsonl --output-dir data/runs/pilot-regrade --verifier src.verifier:verify
```

## HoVaTen-MSSV

### Phần việc phụ trách

Phần 1 (environment, verifier) hay phần 2 (sinh, chấm, lọc), và file nào.

### Đóng góp cụ thể

Task làm gì và verifier kiểm điều kiện nào. Ca đã thử lừa: verifier chấm gì, vá thế nào nếu lách được. Nếu phụ trách dataset: sinh bao nhiêu, giữ bao nhiêu, vì sao loại. Nếu dùng AI coding assistant, ghi một dòng ở đây và trong README.

### Bằng chứng

Đường dẫn file hoặc mã commit. Một lệnh hoặc một lần chạy người khác tính lại được (số sinh, số giữ, số loại). Phần chưa chạy: ghi đúng tình trạng trong mục này và trong README.
