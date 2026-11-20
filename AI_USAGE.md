# AI_USAGE.md

Nhóm DSE2049-C02-G10-new-york-city dùng trợ lý AI theo chế độ cho phép của môn. Nguyên tắc chung:

- Mọi đoạn mã do AI viết nháp đều được thành viên phụ trách đọc lại, chạy lại và đối chiếu với yêu cầu đề bài.
- Mỗi thành viên tự giải thích được phần mã của mình khi vấn đáp (không dùng AI khi vấn đáp).
- AI không gán nhãn tay thay nhóm và không quyết định số liệu trong báo cáo.


## 1. Tổng hợp

| Thành viên | Công cụ AI | Dùng vào việc gì | Tệp liên quan |
| --- | --- | --- | --- |
| Nguyễn Thảo Ly | Claude | Khung repo, tải và lọc dữ liệu, tự kiểm tra, pipeline một lệnh; viết nháp `evaluate.py`, `viz.py`, `chi_phi.py`; rà lỗi `baseline.py`, `kpi.py`; README; nháp báo cáo | `run_pipeline.py`, `src/download.py`, `configs/`, `src/evaluate.py`, `src/viz.py`, `src/chi_phi.py`, `README.md`, `reports/report.pdf`, |
| Nguyễn Anh Minh | Copilot vscode | Debug, hỗ trợ thống nhất định dạng giữa các file | `src/llm.py`, `src/llm_client.py`, `src/llm_schema.py`, `src/llm_cache.py`, `scripts/xuat_review.py` |
| Lương Thị Trà My | TODO | TODO | `src/kpi.py`, `reports/report.pdf` |
| Phan Thị Bình | TODO | TODO | `src/qa.py` |
| Trần Đức Hiếu | TODO | TODO | `src/baseline.py`, `data/samples/labels.csv` |

## 2. Chi tiết từng thành viên

### Nguyễn Thảo Ly — dữ liệu, khung repo, pipeline

- **Công cụ:** Claude.
- **Prompt then chốt (vào tệp nào):**
  1. "Hướng dẫn download.py tải 3 tệp mỗi mốc, lọc theo danh sách ID, tự kiểm tra với số trong sheet" → `src/download.py`
  2. "Nối các bước thành một lệnh, có `--skip-llm`, `--force`, `--steps`" → `run_pipeline.py`
  4. "Check evaluate.py chấm LLM và baseline trên 100 nhãn tay: accuracy, macro-F1, bảng nhầm lẫn, McNemar, bootstrap" → `src/evaluate.py`
  5. "Ước tính chi phí nếu chạy LLM cho toàn bộ review của thành phố" → `src/chi_phi.py`
- **AI sai ở đâu và nhóm phát hiện thế nào:**
  - Mốc 2025-09-01 bị Inside Airbnb gỡ (HTTP 403); bản đầu của `download.py` dừng hẳn. Sửa để dùng lại dữ liệu đã lọc có trong repo.
  - Bảng gợi ý từ khoá khía cạnh: `fee` khớp bên trong `coffee`, dấu nháy cong `’` trong "wasn’t" không được nhận, không hiểu phủ định ("could not hear any street noise" bị gợi ý là chê `do_on`). Phát hiện khi đọc kết quả mẫu; người gán nhãn tự sửa.
- **Kiểm chứng:**
  - `reports/data_check.csv`: 33/33 khớp số kiểm tra của đề.
  - `evaluate.py`: đối chiếu accuracy và macro-F1 với một cách tính độc lập.
  - Clone repo sang thư mục mới, cài theo README, chạy `--skip-llm`: kết quả trùng khớp.
  - Chạy thật bước LLM (xoá 10 dòng cache, gọi lại API): cache trở lại 1.000 dòng, không lỗi.
  - Đổi mốc cuối sang 2026-09-14: pipeline chạy hết 8 bước, phần tự kiểm tra chỉ in cảnh báo.

### Nguyễn Anh Minh — LLM

- **Công cụ:** Copilot vscode
- **Prompt then chốt (vào tệp nào):**
  1. Chuẩn hóa định dạng đầu ra của `llm.py` (`review_id`, `sentiment`, `aspects_pos`, `aspects_neg`, `language`) để khớp với đầu vào của `evaluate.py` và `kpi.py` → `src/llm.py`, `src/llm_schema.py`
  2. Sửa lỗi đọc/ghi cache JSONL và đồng bộ cột xuất ra trong script trích xuất mẫu review để kiểm tra nhãn → `src/llm_cache.py`, `scripts/xuat_review.py`
  3. Debug lỗi đường dẫn tệp dữ liệu và xử lý ngoại lệ khi gọi Gemini API → `src/llm_client.py`, `src/llm.py`
- **AI sai ở đâu và phát hiện thế nào:**
  1. Lệch định dạng giữa các tệp trong pipeline: Mã gợi ý ban đầu xuất cột `aspects_pos` và `aspects_neg` dưới dạng danh sách Python (`list`) thay vì chuỗi phân tách bởi dấu phẩy, đồng thời đặt tên cột ID là `id` thay vì `review_id`, gây lỗi không khớp khóa khi nối sang `evaluate.py` và `kpi.py`. Phát hiện khi chạy thử nghiệm tích hợp các tệp với nhau
  2. 
- **Kiểm chứng:**
  1. Chạy kiểm thử toàn bộ luồng LLM và chạy thật trên tập mẫu: kiểm tra tên cột, kiểu dữ liệu tệp CSV đầu ra và tệp `llm_cache.jsonl` khớp 100% với cấu trúc bảng nhãn tay và các bước kế tiếp
  2. Rà soát thủ công dữ liệu xuất ra từ `scripts/xuat_review.py` và kiểm tra kết quả JSON của một số review để đảm bảo định dạng nhất quán xuyên suốt các tệp

### Lương Thị Trà My — KPI, biên tập báo cáo

- **Công cụ:** TODO
- **Prompt then chốt (vào tệp nào):**
  1. TODO → `src/kpi.py`
  2. TODO
- **AI sai ở đâu và phát hiện thế nào:**
  - KPI 3 ban đầu chia cố định cho 90 ngày, trong khi mốc 2025-09-01 chỉ có 89 ngày calendar trong cửa sổ; đổi mẫu số thành số ngày thực có. TODO: ghi rõ ai phát hiện.
  - Bảng KPI nháp ban đầu giả định "nguyên căn < 30 đêm là trái luật"; dữ liệu thật cho thấy phần lớn có số đăng ký OSE hoặc ghi Exempt, nên đổi sang KPI 2 "cơ cấu đăng ký".
  - TODO (thêm nếu có)
- **Kiểm chứng:** KPI 3 tính từ calendar và đối chiếu với cột `availability_90`, lệch tối đa 0,21 điểm %. TODO

### Phan Thị Bình — QA, trực quan hoá

- **Công cụ:** TODO
- **Prompt then chốt (vào tệp nào):**
  1. TODO → `src/qa.py`
  2. TODO
- **AI sai ở đâu và phát hiện thế nào:** TODO
- **Kiểm chứng:** TODO (ví dụ: kiểm tra tay vài listing bị gắn cờ trong `reports/qa_report.csv`)

### Trần Đức Hiếu — baseline, chấm điểm, điều phối nhãn tay

- **Công cụ:** TODO
- **Prompt then chốt (vào tệp nào):**
  1. TODO → `src/baseline.py`
  2. TODO
- **AI sai ở đâu và phát hiện thế nào:**
  - So khớp chuỗi con trong `baseline.py` (`w in text`): `ac` khớp trong "place", `hate` trong "whatever", `roach` trong "approach". Đã đổi sang so khớp nguyên từ bằng `\b`. TODO: ghi số liệu trước/sau nếu có.
  - TODO (thêm nếu có)
- **Kiểm chứng:** TODO
- **Ngưỡng VADER (0,3 / −0,1 / 0,1) được chọn thế nào:** TODO (ghi trung thực: chọn trước hay sau khi xem 100 nhãn tay)

## 3. Nhãn tay

100 review trong `data/samples/labels.csv` do thành viên nhóm tự đọc và gán theo bảng mã chung (sentiment, khía cạnh khen/chê, ngôn ngữ). AI tổng hợp các reviews có dấu x để tạo nhanh thành bảng có các cột `id`, `listing_id`, `comments`, `sentiment` (để trống), `aspects_pos` (để trống), `aspect_neg` (để trống), `language` cho cả nhóm cùng nghiên cứu.

TODO: ghi ai gán review nào, có gán đôi để so độ đồng thuận hay không.

## 4. Báo cáo

Bản nháp `reports/report.pdf` do mỗi thành viên tự viết phần của mình, sau đó Claude tổng hợp lại.
Bản báo cáo chính thức được nhóm trưởng check lại kỹ từng phần.

TODO: ghi ai biên tập, phần nào nhóm viết lại.
