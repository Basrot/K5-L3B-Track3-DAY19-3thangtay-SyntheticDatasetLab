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

Khi bộ sinh đề và verifier của nhóm sẵn sàng, chạy thử **10 đề × 3 lượt**:

```text
python -m src.pipeline generate --task-source src.tasks --task-count 10 --attempts 3 --output-dir data/runs/pilot
python -m src.pipeline grade --raw data/runs/pilot/raw.jsonl --verifier src.verifier:verify
```

Bộ sinh cung cấp `make_task(seed, n_classes=...)` và `render_prompt(task)`.
Pipeline lưu các trường đề công khai theo hợp đồng. Khi chấm lại, hàm verifier nhận đề
dạng dict và output gốc, trả verdict dạng dict hoặc dataclass. Nếu verifier dùng kiểu
Task riêng, truyền một hàm chuyển đổi qua `--verifier module:function`.

Mỗi đợt sinh dùng thư mục mới để giữ nguyên `raw.jsonl` của những lần trước. Lệnh
`grade` tạo lại `judged.jsonl`, `accepted.jsonl`, `rejected.jsonl` và `stats.json`
từ file thô. Pass rate tính bằng PASS / (PASS + FAIL) và số lỗi gọi model được đếm riêng.
Output sai định dạng do model trả về được verifier tính FAIL.

Hiện đã kiểm tra luồng bằng fixture và HTTP giả lập. Pilot cần endpoint model, bộ sinh
đề và verifier thật. Phần pipeline được phát triển với hỗ trợ của Codex.
