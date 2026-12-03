# LAB 19 · Xếp lịch học mini và sinh dataset

Nhóm dựng bài toán xếp lịch cho 4 lớp, 2 phòng và 3 khung giờ. [Bộ sinh đề](src/tasks.py) dùng seed và tạo sẵn lịch tham chiếu hợp lệ để kiểm tra mỗi đề có lời giải. Model trả một mảng JSON. [Verifier](src/verifier.py) kiểm tra mỗi lớp xuất hiện đúng một lần, mã hợp lệ, phòng đủ chỗ, phòng không trùng giờ và giảng viên không trùng giờ. [Pipeline](src/pipeline.py) lưu câu trả lời gốc, chấm và lọc dataset.

## Kết quả pilot

Nhóm chạy `gemma3:4b` qua Ollama với JSON schema, temperature `0.7` và verifier `1.0.0`. Tổng cộng **10 đề (seed 0–9) × 3 lượt = 30 lượt**.

| PASS và giữ | FAIL và loại | Lỗi gọi model | Tỉ lệ đạt |
| ---: | ---: | ---: | ---: |
| **7** | **23** | **0** | **23,3%** |

Có 12 lượt bị loại vì phòng không đủ chỗ và 11 lượt vì trùng giảng viên. Không có lượt sai định dạng. Verifier ghi lý do đầu tiên phát hiện. Trong 10 đề, 3 đề có ít nhất một lượt PASS và 1 đề có cả PASS lẫn FAIL.

**Thử lừa verifier.** Một lịch dùng hai phòng khác nhau nhưng xếp cùng giảng viên dạy hai lớp lúc 08:00 bị chấm `TEACHER_CONFLICT`. JSON có key lặp hoặc bọc trong Markdown bị chấm `INVALID_OUTPUT`. Xem [báo cáo thử lừa](reports/redteam.md).

**Giới hạn.** Pilot chỉ đo một model với một cấu hình và đề 4 lớp. Schema kiểm soát cấu trúc JSON, còn verifier chấm các ràng buộc xếp lịch. Các câu trả lời trùng nhau được giữ theo từng lượt chạy.

## Dataset và cách chạy

Dataset gồm [30 câu trả lời gốc](data/pilot/gemma3-schema-v1/raw.jsonl), [kết quả chấm](data/pilot/gemma3-schema-v1/judged.jsonl), [7 mẫu giữ](data/pilot/gemma3-schema-v1/accepted.jsonl), [23 mẫu loại kèm lý do](data/pilot/gemma3-schema-v1/rejected.jsonl) và [số liệu tổng hợp](data/pilot/gemma3-schema-v1/stats.json). Dữ liệu gốc lưu cả đề, prompt và schema đã gửi.

Dùng Python 3.10 trở lên. Từ thư mục gốc, chạy kiểm thử và tính lại số liệu từ dataset đã lưu:

```text
python -m unittest discover -s tests -v
python -m src.pipeline grade --raw data/pilot/gemma3-schema-v1/raw.jsonl --output-dir data/runs/pilot-regrade --verifier src.verifier:verify
```

Để sinh lượt mới, chạy Ollama cục bộ với Gemma 3 4B, đặt `LAB_MODEL_BASE_URL=http://localhost:11434/v1` và `LAB_MODEL=gemma3:4b`. Chọn thư mục đầu ra mới. Model có thể trả câu khác giữa các đợt chạy.

```text
python -m src.pipeline generate --task-source src.tasks --task-count 10 --start-seed 0 --n-classes 4 --attempts 3 --temperature 0.7 --timeout 150 --ollama-json-schema --output-dir data/runs/pilot
python -m src.pipeline grade --raw data/runs/pilot/raw.jsonl --verifier src.verifier:verify
```

Phần pipeline và tổng hợp pilot có dùng Codex hỗ trợ. Xem [thông tin nhóm](TEAM.md), [phân công](PHAN_CONG.md), [rubric](RUBRIC.md) và [guide của lab](guide/index.html).
