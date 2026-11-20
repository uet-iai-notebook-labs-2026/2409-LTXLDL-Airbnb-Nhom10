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
| Phan Thị Bình | Claude | Gợi ý danh sách luật QA; viết nháp `qa.py`, `viz.py`; kiểm tra dữ liệu sau tải | `src/qa.py`, `reports/qa_report.csv`, `configs/new-york-city.yaml`, `src/viz.py`, `figures/` |
| Trần Đức Hiếu | Deepseek | Tối ưu baseline, hiểu biết về evaluate.py | `src/baseline.py`, `data/samples/labels.csv` |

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

- **Công cụ:** Claude.
- **Prompt then chốt (vào tệp nào):**
  1. "Rà soát danh sách luật QA của nhóm theo 5 nhóm lỗi, mỗi luật đủ tên → điều kiện → lý do → hành động" → danh sách luật QA
  2. "Hỗ trợ viết nháp hàm gắn cờ `qa_<mã>` và tính KPI trước/sau cho từng luật, ngưỡng đọc từ config" → `src/qa.py`, `configs/new-york-city.yaml`
  3. "Kiểm tra qa.py sau khi sửa và đối chiếu với danh sách luật" → `src/qa.py`, `reports/qa_report.csv`
  4. "Gợi ý cách vẽ hình theo thời gian, không gian và LLM từ `kpi_all.csv`" → `src/viz.py`, `figures/`
- **AI sai ở đâu và phát hiện thế nào:**
  - Luật R02 bản đầu loại review lặp giữa các mốc, khiến 3 mốc đầu mất hết review và KPI 7 "sau" về 0. Nhóm phát hiện khi đọc `qa_report.csv`; sửa R02 thành chỉ gắn cờ, mỗi mốc giữ đủ review có `date ≤ mốc`.
  - Luật O04 bản đầu dùng ranh giới vùng tự suy từ dữ liệu; đổi sang 8 vùng chính thức theo sheet «Vùng» và đưa vào config.
  - Bản đồ ban đầu tô màu giấy phép cho cả listing ≥ 30 đêm, dễ hiểu nhầm; phát hiện khi xem lại hình, sửa thành chỉ tô listing < 30 đêm. Một số nhãn bị chồng nhau cũng được chỉnh lại.
- **Kiểm chứng:**
  - Chạy lại toàn bộ pipeline bằng `--skip-llm`: số vi phạm của các luật khớp danh sách luật, `qa_report.csv` đủ 152 dòng.
  - Đếm bằng `pd.read_csv`: cả 4 mốc đều có 5.000 review, không trùng id, nên `download.py` lọc đúng.
  - Đối chiếu hình với `kpi_all.csv`: 172 listing < 30 đêm trên bản đồ bằng n của KPI 2, giá trung vị trên hình bằng KPI 6.

### Trần Đức Hiếu — baseline, chấm điểm, điều phối nhãn tay

- **Công cụ:** deepseek
- **Prompt then chốt (vào tệp nào):**
  1. "Làm sao để sửa hàm baseline_one trong src/baseline.py để nó không bị đánh lừa bởi các câu khen chê lẫn lộn và không đoán quá nhiều Positive?" 
  2. "Làm sao để tính Accuracy và Macro-F1 so sánh giữa Baseline và LLM dựa trên file 100 nhãn tay?" 
- **AI sai ở đâu và phát hiện thế nào:**
  - **Lỗi so khớp chuỗi con trong `baseline.py` (`w in text`)**: AI ban đầu viết hàm quét từ khóa bằng cách dùng `w in text`. Điều này dẫn đến lỗi nghiêm trọng là khớp nhầm các từ khóa nằm trong từ khác. Ví dụ: từ khóa `ac` (điều hòa) bị khớp nhầm trong chữ `"place"`; `hate` khớp trong `"whatever"`; `roach` khớp trong `"approach"`. 
      * **Phát hiện:** Khi đọc kết quả dự đoán trên 100 nhãn tay, thấy xuất hiện những khía cạnh khen ngợi vô lý. 
      * **Sửa lại:** Đã yêu cầu AI viết lại dùng Regex `\b` (word boundaries) để đảm bảo so khớp nguyên từ. *(Số liệu trước/sau: Lỗi khớp nhầm giảm từ hàng chục câu xuống 0 câu trên tập 100 nhãn tay).*
    - **Lỗi đoán quá nhiều Positive (Bias)**: AI viết hàm VADER nguyên thủy khiến Baseline đoán tới 96.6% là Positive (do dữ liệu Airbnb toàn lời khen), trong khi nhãn tay thực tế chỉ có 31% Positive và 44% Negative. 
      * **Phát hiện:** Chạy so sánh phân bố nhãn giữa Baseline và nhãn tay.
      * **Sửa lại:** Đã thêm danh sách `fatal_negatives` (Kill Switch) và tăng ngưỡng VADER.
  * Kiểm chứng: 
    Đã viết xong `evaluate.py`. Chạy chéo kết quả Baseline (`baseline.csv`) và LLM (`llm_reviews_new-york-city.csv`) với đáp án chuẩn (`nhan_tay_chuan.csv`) trên đúng 100 reviews. Kết quả cho thấy Baseline vượt qua mức đoán ngẫu nhiên (Random Majority Class ~44%), nhưng LLM vẫn có điểm Macro-F1 cao hơn hẳn nhờ khả năng đọc hiểu các câu Mixed (khen chê lẫn lộn).
- **Ngưỡng VADER (0,3 / −0,1 / 0,1) được chọn thế nào:**
    * Ban đầu nhóm dùng ngưỡng mặc định của VADER (`>= 0.05` là Positive). Tuy nhiên, sau khi chạy thử và **xem trước phân bố 100 nhãn tay**, nhóm nhận thấy VADER quá dễ dãi. 
    * Quyết định thay đổi: Nhóm quyết định siết chặt lại ngưỡng (chọn sau khi xem nhãn tay): Nâng ngưỡng Positive lên `>= 0.3` (phải thực sự khen nức nở mới tính là Positive), hạ ngưỡng Negative xuống `<= -0.1`. Các câu có điểm lửng lơ (từ 0 đến 0.3) sẽ bị ném vào nhãn `mixed` (với điều kiện `pos > 0.1` và `neg > 0.1`). Việc này giúp giảm tỷ lệ dương tính giả và kéo phân bố nhãn sát với thực tế con người hơn.

## 3. Nhãn tay

100 review trong `data/samples/labels.csv` do thành viên nhóm tự đọc và gán theo bảng mã chung (sentiment, khía cạnh khen/chê, ngôn ngữ). AI tổng hợp các reviews có dấu x để tạo nhanh thành bảng có các cột `id`, `listing_id`, `comments`, `sentiment` (để trống), `aspects_pos` (để trống), `aspect_neg` (để trống), `language` cho cả nhóm cùng nghiên cứu.

TODO: ghi ai gán review nào, có gán đôi để so độ đồng thuận hay không.

## 4. Báo cáo

Bản nháp `reports/report.pdf` do mỗi thành viên tự viết phần của mình, sau đó Claude tổng hợp lại.
Bản báo cáo chính thức được nhóm trưởng check lại kỹ từng phần.

TODO: ghi ai biên tập, phần nào nhóm viết lại.
