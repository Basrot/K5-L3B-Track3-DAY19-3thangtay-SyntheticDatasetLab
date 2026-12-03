# Phân công LAB 19 cho nhóm 3 người

## Mục tiêu và hiện trạng

Repo hiện có đề bài, rubric, mẫu TEAM và guide tương tác; chưa có code environment, verifier hay dataset của nhóm. Các file Python trong phương án dưới đây là đề xuất tạo mới. Nhóm chưa chốt đề tài, model và tên thành viên; Người 1–3 là nhãn vai trò để điền tên sau.

Mục tiêu: tạo một environment nhỏ mà model có lúc làm đúng, có lúc làm sai; dùng verifier bằng code để sinh, chấm và lọc dataset. Nộp code, dataset và README một trang. Không bắt buộc train model, làm giao diện hay đạt số lượng mẫu tối thiểu.

Ưu tiên theo [RUBRIC.md](RUBRIC.md): verifier chấm đúng, có thử lừa, số liệu tính lại được, mô tả ý tưởng và giới hạn trung thực. Mỗi người ghi đóng góp và bằng chứng vào [TEAM.md](TEAM.md).

## 1. Bảng phân công

| Thành viên | Vai trò | Phạm vi sở hữu | Sản phẩm phải bàn giao |
| --- | --- | --- | --- |
| Người 1 — điền họ tên/MSSV | Environment, task và lời giải tham chiếu | `src/contracts.py`, `src/tasks.py`, `src/environment.py`, `src/reference.py`, `tests/test_environment.py` | Task tái lập theo seed; reset/step; xử lý action sai, giới hạn bước; lời giải tham chiếu; kiểm thử environment |
| Người 2 — điền họ tên/MSSV | Verifier và thử lừa | `src/verifier.py`, `tests/test_verifier.py`, `tests/fixtures/verifier_cases.jsonl`, `reports/redteam.md` | PASS/FAIL kèm lý do; ca đúng/sai/biên; kết quả thử lừa, cách vá và giới hạn verifier |
| Người 3 — điền họ tên/MSSV | Pipeline model, dataset và tích hợp | `src/model_client.py`, `src/pipeline.py`, `src/stats.py`, `tests/test_pipeline.py`, `configs/`, `data/`, dependency dùng chung, README nộp bài | Gọi model; lưu output/trajectory; chấm và lọc; thống kê; lệnh chạy lại; đóng gói bài nộp |

Mỗi người tự kiểm phần mình. Người 3 điều phối tích hợp nhưng lỗi thuộc module nào thì chủ module đó sửa. Người 1 và 2 cung cấp sẵn nội dung phần mình để người 3 tổng hợp README.

## 2. Chốt chung trong 10 phút đầu

Cả nhóm cùng chốt những điểm dưới đây trước khi tách ra làm song song:

- Một task cụ thể, điều kiện đúng và mức độ khó ban đầu.
- Model được nhìn thấy gì, action nào được phép và định dạng output.
- Chỉ chấm kết quả cuối hay kiểm cả các bước; không tuyên bố kiểm lập luận nếu chỉ kiểm đáp số.
- Seed tạo task, giới hạn bước, timeout và quy tắc xử lý lỗi.
- Model/nơi chạy miễn phí phù hợp; Người 3 thử kết nối ngay để phát hiện trở ngại sớm.
- Giao diện v1 và 5–8 fixture nhỏ có kết quả mong đợi.

Người 1 ghi giao diện vào `src/contracts.py`. Đây là file dùng chung có một người quản lý; sau phút 10, đổi giao diện phải báo cả nhóm và cập nhật fixture trước khi ghép code.

### Giao diện Python đề xuất

Đây là hợp đồng để triển khai, chưa phải API đã tồn tại trong repo:

```python
make_task(seed: int) -> Task
reset(task: Task) -> State
step(task: Task, state: State, action: Action) -> StepResult
verify(task: Task, candidate: Candidate) -> Verdict
```

| Đối tượng | Nội dung cần thống nhất |
| --- | --- |
| Task | task_id, seed, prompt/observation công khai, cấu hình và dữ liệu riêng dùng để chấm |
| State/Action | Trường dữ liệu theo đề tài; action hợp lệ và quy tắc chuyển trạng thái |
| StepResult | State mới, observation công khai, done, mã lỗi nếu có |
| Candidate | Output gốc, action/trajectory nếu có, trạng thái chạy và lỗi nếu có |
| Verdict | passed (bool), reason_code, reason, verifier_version |

Nếu chọn task một lượt, reset/step có thể rất đơn giản; không xây hệ thống nhiều bước chỉ để đủ hình thức.

### Quy tắc dữ liệu và chấm

- Tách prompt công khai khỏi đáp án, lời giải tham chiếu hoặc dữ liệu riêng của verifier.
- Không tin state cuối do model tự khai. Với task nhiều bước, verifier phát lại action trên state sạch và kiểm các ràng buộc đã chốt.
- Module environment không import verifier hoặc pipeline; verifier chỉ dùng contracts và environment khi cần phát lại; pipeline điều phối các module.
- Output sai format/action sai không được làm hỏng cả batch.
- Lỗi API, timeout hoặc exception phải được ghi riêng, không được mặc định PASS.
- Mỗi lượt có run_id và task_id; lưu seed task, model, cấu hình sinh, output gốc, trajectory nếu có và phiên bản verifier. Seed task không bảo đảm model sinh lại giống hệt.

### Fixture chung

Cùng thống nhất ít nhất: một ca đúng, sai đáp án, sai format, output rỗng và một ca vi phạm ràng buộc. Nếu là task nhiều bước, thêm action sai và vượt giới hạn bước.

Người 2 quản lý file fixture; Người 1 xác nhận tính hợp lệ theo luật task; Người 3 dùng để thử pipeline. Fixture và mock phải được đánh dấu rõ, tách khỏi dữ liệu model thật.

## 3. Công việc chi tiết và tiêu chí bàn giao

### Người 1 — Environment và task

1. Viết bộ tạo task theo seed, có task_id và prompt rõ ràng.
2. Viết reset/step; không để trạng thái của lượt trước rò sang lượt sau.
3. Kiểm action, cập nhật state, điều kiện dừng và giới hạn bước.
4. Viết solver/lời giải tham chiếu phù hợp đề tài để kiểm task có giải được.
5. Kiểm cùng seed tạo cùng task, action đúng/sai và reset độc lập.
6. Bàn giao ví dụ chạy, hướng dẫn sử dụng API, mô tả task và giới hạn cho README.

**Làm ngay khi chưa có module khác:** dùng action viết tay và solver tham chiếu để chạy environment; không cần model hoặc verifier hoàn chỉnh.

**Đạt khi:** chạy được ca hợp lệ; phát hiện action sai; tái lập task theo seed; phân biệt task vô nghiệm với model giải sai. Nếu chưa kiểm được tính giải được, phải ghi giới hạn đó.

### Người 2 — Verifier và thử lừa

1. Viết verify theo luật đã chốt, trả kết quả và lý do có cấu trúc.
2. Dùng fixture để kiểm ca đúng phải PASS, ca sai phải FAIL.
3. Thử output rỗng/sai format, liệt kê nhiều đáp án, hằng số, lặp trường nếu dùng JSON và các ca biên phù hợp đề tài.
4. Với trajectory: thử giả state cuối, action cấm, vượt số bước hoặc đạt đích nhưng vi phạm ràng buộc giữa chừng.
5. Ghi ca thử, kết quả, lỗi lọt qua, cách vá và kết quả sau vá vào reports/redteam.md.
6. Tăng verifier_version khi thay đổi luật chấm và báo Người 3 chấm lại pool đã lưu.

**Làm ngay khi environment chưa xong:** kiểm format và luật trên fixture; dùng stub cho phần phát lại. Khi environment sẵn sàng, thay stub và chạy lại các ca trên module thật.

**Đạt khi:** có bằng chứng kiểm ca đúng/sai và ít nhất một lần thử lừa được ghi rõ. Không tuyên bố “không có exploit” hoặc “chính xác 100%” khi chưa có căn cứ.

### Người 3 — Pipeline, dataset và tích hợp

1. Kiểm tra khả năng gọi model; lưu tên model và cấu hình chạy.
2. Viết pipeline nhận task và gọi model, lưu output gốc ngay sau mỗi lượt.
3. Gắn verifier, lưu cả mẫu PASS và FAIL kèm lý do; không làm mất pool thô.
4. Hoàn thiện lọc và loại trùng nếu nhóm chọn; định nghĩa rõ khóa loại trùng.
5. Viết thống kê đọc từ file thực tế; kiểm tổng lượt và các nhóm kết quả khớp nhau.
6. Tạo lệnh chạy và lệnh chấm lại/tính lại thống kê; ghi đúng lệnh đã kiểm vào README.
7. Tổng hợp nội dung từ Người 1, 2 và đóng gói bộ nộp.

**Làm ngay khi module khác chưa xong:** dùng task mẫu, model giả và verifier giả để kiểm lưu file, phân loại kết quả và thống kê; đồng thời thử kết nối model thật.

**Đạt khi:** có một lượt chạy hoàn chỉnh dùng module thật; dữ liệu có nguồn gốc rõ; thống kê tính lại được; README chỉ báo những gì đã chạy. Nếu model chưa chạy được, nộp phần có thật và ghi rõ tình trạng.

## 4. Lịch 105 phút

| Thời gian | Người 1 | Người 2 | Người 3 |
| --- | --- | --- | --- |
| 0–10 phút | Cùng chốt task, luật, contracts và fixture | Cùng chốt; nhận quản lý fixture | Cùng chốt; thử kết nối model |
| 10–40 phút | Environment tối thiểu, solver, kiểm thử | Verifier trên fixture, ca biên và thử lừa | Pipeline bằng mock, lưu file, thống kê |
| 40–55 phút | Bàn giao environment, sửa lỗi ghép nối | Thay stub bằng environment thật, chạy lại ca chấm | Ghép module, chạy một lượt xuyên suốt |
| 55–80 phút | Kiểm task vô nghiệm, hỗ trợ điều chỉnh độ khó | Thử lừa bản thật, vá và báo phiên bản | Chạy pilot khoảng 10 task × vài lượt; chạy thêm nếu đủ thời gian |
| 80–95 phút | Viết phần task và giới hạn | Chốt verifier, báo cáo exploit và giới hạn | Chấm lại pool nếu cần, xuất dataset và thống kê |
| 95–105 phút | Kiểm hướng dẫn chạy, ghi đóng góp | Kiểm bằng chứng thử lừa, ghi đóng góp | Chốt README, TEAM và bộ nộp |

**Mốc bắt buộc theo kế hoạch nhóm:** phút 55 có một lượt chạy xuyên suốt, dù số mẫu nhỏ. Đây là mốc nội bộ đề xuất, không phải yêu cầu bắt buộc của đề bài.

Nếu pilot toàn PASS/toàn FAIL, kiểm task bằng solver trước, rồi cân nhắc độ khó/model. Mỗi cấu hình cần nhãn riêng; không gộp số liệu khác cấu hình mà không giải thích.

## 5. Giảm phụ thuộc và xung đột

- Mỗi người làm một nhánh riêng từ main của fork, ví dụ `codex/environment`, `codex/verifier`, `codex/dataset`.
- Không sửa file của người khác khi chưa trao đổi; lỗi module nào gửi chủ module sửa.
- Người 1 quản lý contracts; Người 2 quản lý fixture; Người 3 quản lý dependencies và cấu hình chung.
- Các nhánh đều dùng contracts v1 và fixture chung; không chờ module hoàn thiện để bắt đầu.
- Ghép bản tối thiểu sớm, sau đó cập nhật từng phần; không để cuối buổi mới tích hợp.
- Khi verifier đổi, chấm lại toàn bộ output thô đã lưu bằng cùng phiên bản; không bắt buộc gọi lại model.
- Thống nhất trạng thái đơn giản: đang làm, có bản tối thiểu, đã ghép, đã kiểm.
- Mỗi người viết phần đóng góp riêng; Người 3 tổng hợp vào TEAM.md để tránh sửa cùng file.
- Không cần sửa guide. Nếu phải sửa, sửa guide/_src rồi build lại index.html.

### Phạm vi Git

Repo làm việc và nhận bài của nhóm: **Basrot/K5-L3B-Track3-DAY19-3thangtay-SyntheticDatasetLab**.

- Push/PR phục vụ nhóm phải nhắm vào fork trên.
- Không push vào upstream hoặc mở PR sang repo chương trình khi chưa có yêu cầu riêng.
- Trước mỗi push, kiểm `git remote -v` và nhánh đích; không force-push main.

## 6. Dữ liệu, số liệu và bộ nộp

Cấu trúc đầu ra đề xuất:

```text
data/
  raw.jsonl            # Output gốc và metadata của từng lượt
  judged.jsonl         # Kết quả chấm, lý do, phiên bản verifier
  accepted.jsonl       # Mẫu giữ sau quy tắc lọc đã công bố
  rejected.jsonl       # Mẫu bị loại kèm lý do
  stats.json           # Số liệu tính từ các file trên
reports/
  redteam.md           # Đã thử lừa gì, kết quả và cách vá
```

Tách rõ: tổng lượt thử, lượt gọi model thành công, lỗi hạ tầng, PASS, FAIL, số trùng và số giữ. Nếu dùng công thức khác, phải định nghĩa rõ và kiểm các nhóm không đếm trùng.

- Tổng lượt thử = lượt có output chấm được + lượt lỗi hạ tầng (theo quy ước đã ghi).
- Lượt có output chấm được = PASS + FAIL; output sai format được tính FAIL.
- Nếu chỉ loại trùng trong nhóm PASS: số giữ = PASS - số PASS bị loại trùng.
- Pass rate = PASS / số lượt có output chấm được; báo riêng số lỗi hạ tầng.
- Mẫu mock, fixture và lời giải solver không được tính là output model thật.
- Lưu output gốc để người khác chấm lại; gọi model lại có thể không cho output giống hệt.

### Checklist trước khi nộp

- [ ] Điền tên nhóm, họ tên/MSSV, task và nơi nộp trong TEAM.md.
- [ ] Có code environment, verifier, phần sinh dữ liệu và hướng dẫn cài/chạy.
- [ ] Có một lượt kiểm toàn luồng bằng module thật; phần chưa chạy được ghi rõ.
- [ ] Có dataset giữ và vài mẫu bị loại kèm lý do, truy được về output gốc.
- [ ] Có bằng chứng thử lừa verifier và kết quả trước/sau vá nếu có.
- [ ] Chấm pool bằng phiên bản verifier cuối; tính lại thống kê từ dữ liệu.
- [ ] README một trang: task, luật chấm, model/cấu hình, số liệu, exploit, giới hạn, lệnh chạy.
- [ ] Mỗi người ghi đóng góp, bằng chứng và việc dùng AI coding assistant vào TEAM.md; README ghi việc dùng AI nếu có.
- [ ] Kiểm repo/nhánh đích là fork của nhóm trước khi đẩy bài.

Tài liệu phân công này được soạn với hỗ trợ của Codex sau khi đọc repo. Đây là kế hoạch làm việc; không phải bằng chứng rằng code, kiểm thử hay dataset đã hoàn thành.
