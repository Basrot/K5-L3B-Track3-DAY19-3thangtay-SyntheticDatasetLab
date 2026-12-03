# LAB 19 · Dataset từ environment của bạn

**Dựng một environment nhỏ có verifier, rồi dùng nó để sinh và lọc một dataset của riêng bạn.**

Đề tài, công cụ, model, ngôn ngữ, cách làm: bạn chọn. Không có starter pack, không có bước bắt buộc.
Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

![Task, environment, model, verifier, dataset; thử lừa verifier trước](assets/lab19-loop.svg)

## Hai phần

1. **Environment.** Một chỗ để model làm việc, và code biết thế nào là đúng.
   Tự hỏi: code chấm được không? Model có lúc đúng lúc sai không? Lừa được verifier không?
2. **Dataset.** Cho model chạy trong đó nhiều lần, giữ những gì verifier chấp nhận.

![Nhiều lượt chạy qua verifier; giữ một phần, phần bị loại có lý do](assets/lab19-funnel.svg)

### Vì sao chọn độ khó ở giữa

Task mà model luôn đúng hoặc luôn sai cho cùng một kết quả ở mọi lượt, nên verifier không phân biệt được gì.
Hình dưới tính tỉ lệ task có cả PASS lẫn FAIL theo pass rate *p* và số lượt *k*: `1 − pᵏ − (1 − p)ᵏ`.

![Tỉ lệ task có cả PASS lẫn FAIL theo pass rate và số lượt](assets/lab19-passrate.svg)

## Nộp ba thứ, kể cả những gì không chạy

![Ba thứ cần nộp: code, dataset, README](assets/lab19-deliverables.svg)

Miễn phí, máy chấm được, đo trung thực. Không cộng điểm cho dataset lớn. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Guide tương tác

Mở [`guide/index.html`](guide/index.html) trong trình duyệt (chạy offline): định hướng hai phần, vài trang
"hiểu thêm" có tương tác, công cụ, cách nộp, **24 tài liệu đọc thêm** và hỏi đáp.

[![Guide tương tác LAB 19](assets/guide-preview.png)](guide/index.html)

## Pipeline xếp lịch học mini

Phần Người 3 theo [PHAN_CONG.md](PHAN_CONG.md) dùng Python 3.10 trở lên và thư viện chuẩn.
Chạy từ thư mục gốc của repo.

```text
python -m src.pipeline demo --output-dir data/runs/demo
python -m src.pipeline grade --raw data/runs/demo/raw.jsonl --fixture-verifier
python -m unittest discover -s tests -v
```

Demo dùng hai lịch viết sẵn cho 4 lớp, 2 phòng và 3 khung giờ. Một lịch PASS, một lịch
FAIL vì cùng giảng viên dạy hai lớp lúc 08:00. Verifier giả tra kết quả đã biết trong
fixture. Kết quả demo xuất riêng dưới nguồn `fixture` trong `stats.json`.

Để thử model, đặt `LAB_MODEL_BASE_URL` tới URL gốc của dịch vụ hỗ trợ
`POST /chat/completions` (ví dụ `http://localhost:11434/v1`) và đặt `LAB_MODEL`
thành tên model đã cấu hình. Nếu dịch vụ cần token, đặt `LAB_MODEL_API_KEY`.

```text
python -m src.pipeline generate --sample --attempts 1 --output-dir data/runs/sample-model
```

Với Ollama chạy cục bộ, thêm `--ollama-json-schema` và dùng
`LAB_MODEL_BASE_URL=http://localhost:11434/v1`. Pipeline tạo schema theo từng đề
và lưu schema tại `settings.json_schema` trong `raw.jsonl`. Schema quy định mỗi lớp
có một mục theo thứ tự trong đề. Verifier vẫn chấm sức chứa và xung đột lịch.

```text
python -m src.pipeline generate --sample --attempts 1 --ollama-json-schema --output-dir data/runs/sample-schema
```

### Kết quả pilot

Nhóm chạy **Gemma 3 4B (`gemma3:4b`)** qua Ollama với JSON schema, temperature `0.7`
và verifier `1.0.0`. Pilot gồm 10 đề từ seed 0 đến 9, mỗi đề có 4 lớp, 2 phòng
và 3 khung giờ. Mỗi đề chạy 3 lượt.

| Tổng lượt | PASS và giữ | FAIL và loại | Lỗi gọi model | Pass rate |
| ---: | ---: | ---: | ---: | ---: |
| 30 | 7 | 23 | 0 | 23,3% |

| Lý do verifier ghi nhận | Số lượt |
| --- | ---: |
| `CAPACITY_EXCEEDED` · lớp vượt sức chứa phòng | 12 |
| `TEACHER_CONFLICT` · giảng viên dạy hai lớp cùng giờ | 11 |

Không có lượt nào bị loại vì sai định dạng. Verifier báo lý do đầu tiên phát hiện
trong mỗi lịch. Có 3 đề có ít nhất một lượt PASS, trong đó 1 đề có cả PASS lẫn FAIL.
Kết quả chỉ mô tả lần chạy này trên một model và một cấu hình.
Xem các ca thử lừa verifier trong [báo cáo kiểm thử](reports/redteam.md).

Dataset pilot giữ nguyên từng lượt, kể cả các câu trả lời giống nhau:

- [`raw.jsonl`](data/pilot/gemma3-schema-v1/raw.jsonl) lưu 30 câu trả lời gốc cùng đề, prompt và cấu hình.
- [`judged.jsonl`](data/pilot/gemma3-schema-v1/judged.jsonl) lưu kết quả của verifier theo từng lượt.
- [`accepted.jsonl`](data/pilot/gemma3-schema-v1/accepted.jsonl) lưu 7 mẫu giữ.
- [`rejected.jsonl`](data/pilot/gemma3-schema-v1/rejected.jsonl) lưu 23 mẫu bị loại kèm lý do.
- [`stats.json`](data/pilot/gemma3-schema-v1/stats.json) lưu số liệu tổng hợp.

### Chạy lại

Để tính lại số liệu từ các phản hồi đã lưu, chạy verifier trên dataset pilot:

```text
python -m src.pipeline grade --raw data/pilot/gemma3-schema-v1/raw.jsonl --output-dir data/runs/pilot-regrade --verifier src.verifier:verify
```

Để sinh một đợt mới, đặt `LAB_MODEL=gemma3:4b`, dùng Ollama cục bộ và chọn thư mục
chưa có `raw.jsonl`. Câu trả lời model có thể khác giữa các đợt chạy.

```text
python -m src.pipeline generate --task-source src.tasks --task-count 10 --start-seed 0 --n-classes 4 --attempts 3 --temperature 0.7 --timeout 150 --ollama-json-schema --output-dir data/runs/pilot
python -m src.pipeline grade --raw data/runs/pilot/raw.jsonl --verifier src.verifier:verify
```

Pass rate bằng PASS / (PASS + FAIL). Lỗi gọi model được đếm riêng. Phần verifier, pipeline
và tổng hợp kết quả được thực hiện với hỗ trợ của AI coding assistant (Antigravity, Codex).

## Tóm tắt nộp bài của nhóm

Nhóm xây bộ sinh đề xếp lịch học mini, verifier và pipeline lọc dataset.
Pilot Gemma 3 4B trên 10 đề × 3 lượt có **7 PASS, 23 FAIL, 0 lỗi gọi model**.
Verifier loại 12 lượt vì phòng không đủ chỗ và 11 lượt vì trùng giảng viên.

- [Code và kiểm thử](src/)
- [Dataset và số liệu pilot](data/pilot/gemma3-schema-v1/)
- [Báo cáo thử lừa verifier](reports/redteam.md) và [thông tin nhóm](TEAM.md)
