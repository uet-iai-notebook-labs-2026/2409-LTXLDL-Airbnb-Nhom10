# AI_USAGE.md

Nhóm DSE2049-C02-G10-new-york-city dùng trợ lý AI theo chế độ cho phép của môn. Nguyên tắc chung:

- Mọi đoạn mã do AI viết nháp đều được thành viên phụ trách đọc lại, chạy lại và đối chiếu với yêu cầu đề bài.
- Mỗi thành viên tự giải thích được phần mã của mình khi vấn đáp (không dùng AI khi vấn đáp).
- AI không gán nhãn tay thay nhóm và không quyết định số liệu trong báo cáo.

## 1. Tổng hợp

| Thành viên       | Công cụ AI     | Dùng vào việc gì                                                                                                                                                       | Tệp liên quan                                                                                                              |
| ---------------- | -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Nguyễn Thảo Ly   | Claude         | Khung repo, tải và lọc dữ liệu, tự kiểm tra, pipeline một lệnh; viết nháp `chi_phi.py`; rà lỗi `baseline.py`, `kpi.py`, `evaluate`; README; viết nháp test             | `run_pipeline.py`, `src/download.py`, `configs/`, `src/chi_phi.py`, `README.md`, `reports/report.pdf`, `tests/`            |
| Nguyễn Anh Minh  | Copilot vscode | Debug, hỗ trợ thống nhất định dạng giữa các file                                                                                                                       | `src/llm.py`, `src/llm_client.py`, `src/llm_schema.py`, `src/llm_cache.py`, `scripts/xuat_review.py`                       |
| Lương Thị Trà My | Claude         | Tái cấu trúc kpi.py (đọc cấu hình, sửa mẫu số KPI 3); hỗ trợ tổng hợp định nghĩa KPI, kiểm tra biểu đồ và phác thảo báo cáo; check 'viz.py' của Bình; biên tập báo cáo | `src/kpi.py`, `reports/report.pdf`, `data/processed/kpi_all.csv`,                                                          |
| Phan Thị Bình    | Claude         | Gợi ý danh sách luật QA; viết nháp `qa.py`, `viz.py`; kiểm tra dữ liệu sau tải; bổ sung hình 08 (tập chấm)                                                             | `src/qa.py`, `reports/qa_report.csv`, `configs/new-york-city.yaml`, `src/viz.py`, `figures/`, `reports/tu_dien_du_lieu.md` |
| Trần Đức Hiếu    | Deepseek       | Tối ưu baseline, hiểu biết evaluate.py                                                                                                                                 | `src/baseline.py`, `data/samples/labels.csv`, `data/samples/labels_cham.csv, `src/evaluate.py`                             |

## 2. Chi tiết từng thành viên

### Nguyễn Thảo Ly — dữ liệu, khung repo, pipeline

- **Công cụ:** Claude.
- **Prompt then chốt (vào tệp nào):**
  1. "Hướng dẫn download.py tải 3 tệp mỗi mốc, lọc theo danh sách ID, tự kiểm tra với số trong sheet" → `src/download.py`
  2. "Nối các bước thành một lệnh, có `--skip-llm`, `--force`, `--steps`" → `run_pipeline.py`
  3. "Check evaluate.py chấm LLM và baseline trên 100 nhãn tay: accuracy, macro-F1, bảng nhầm lẫn, McNemar, bootstrap" → `src/evaluate.py`
  4. "Ước tính chi phí nếu chạy LLM cho toàn bộ review của thành phố" → `src/chi_phi.py`
  5. "Viết test pytest cho evaluate, baseline, kpi, qa, download trên dữ liệu nhỏ có đáp án tính tay được" → `tests/`
  6. "Viết từ điển dữ liệu từ các tệp kết quả và qa_report.csv" → `reports/tu_dien_du_lieu.md` (nhóm đối chiếu tên cột với tệp thật)
- **AI sai ở đâu và nhóm phát hiện thế nào:**
  - Mốc 2025-09-01 bị Inside Airbnb gỡ (HTTP 403); bản đầu của `download.py` dừng hẳn. Sửa để dùng lại dữ liệu đã lọc có trong repo.
  - Bảng gợi ý từ khoá khía cạnh: `fee` khớp bên trong `coffee`, dấu nháy cong `’` trong "wasn’t" không được nhận, không hiểu phủ định ("could not hear any street noise" bị gợi ý là chê `do_on`). Phát hiện khi đọc kết quả mẫu; người gán nhãn tự sửa.
- **Kiểm chứng:**
  - `reports/data_check.csv`: 33/33 khớp số kiểm tra của đề.
  - `evaluate.py`: đối chiếu accuracy và macro-F1 với một cách tính độc lập.
  - Clone repo sang thư mục mới, cài theo README, chạy `--skip-llm`: kết quả trùng khớp.
  - Chạy thật bước LLM (xoá 10 dòng cache, gọi lại API): cache trở lại 1.000 dòng, không lỗi.
  - Đổi mốc cuối sang 2026-09-14: pipeline chạy hết 8 bước, phần tự kiểm tra chỉ in cảnh báo.
  - `tests/`: 25 test chạy đạt. Đáp án từng test được tính tay trước (ví dụ: luôn đoán positive trên tập 92/6/2 cho accuracy 0,92, macro-F1 0,319, khớp `reports/llm_eval.csv`). Thử đổi baseline về so khớp chuỗi con như bản lỗi cũ thì test báo lỗi, nên test bắt được lỗi thật.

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

- **Công cụ:** Claude
- **Prompt then chốt (vào tệp nào):**
  1. "Viết lại kpi.py để đọc mốc thời gian, đường dẫn và tham số price_iqr_k từ tệp cấu hình (config)" → `src/kpi.py`
  2. "Tính KPI 3 bằng cách chia cho số ngày thực tế có trong cửa sổ 90 ngày tính từ mốc" → `src/kpi.py`
  3. "Tính toán KPI 1–7 trên tập dữ liệu đã qua kiểm định chất lượng (QA)" → `src/kpi.py`
- **AI sai ở đâu và phát hiện thế nào:**
  - Sai lệch mẫu số của KPI 3: Mã nguồn do AI đề xuất ban đầu chia cố định cho 90 ngày. Tuy nhiên, tại mốc 2025-09-01, calendar trong cửa sổ thời gian chỉ có 89 ngày (bắt đầu từ 2025-09-02), dẫn đến sai lệch kết quả. Lỗi được thành viên Ly phát hiện khi rà soát lại và đã được khắc phục bằng cách chuyển mẫu số sang số ngày thực tế có trong dữ liệu.
  - Điều chỉnh nhận định về KPI 1: Cách diễn đạt ban đầu nhận định các căn nguyên căn có thời gian thuê tối thiểu dưới 30 đêm là "trái luật" là quá mạnh và thiếu cơ sở pháp lý tuyệt đối. Nhóm đã điều chỉnh về đúng bản chất dữ liệu là "dấu hiệu rủi ro cao nhất, không đủ cơ sở để kết luận vi phạm". Cụ thể, tại mốc 06/2026, trong 172 listings dưới 30 đêm có 68 trường hợp thuộc diện OSE, 102 trường hợp miễn trừ và 2 trường hợp khuyết thông tin. Đồng thời, KPI 2 được giữ vai trò bổ trợ song song chứ không thay thế KPI 1.
- **Kiểm chứng:** Kết quả KPI 3 tính từ dữ liệu calendar được đối chiếu chéo với trường availability_90 thông qua tệp data/processed/kpi_all.csv. Mức chênh lệch ghi nhận theo từng mốc thời gian gồm: 09/2025 (+0,21 điểm % sau làm tròn; +0,20 điểm % chưa làm tròn), 12/2025 (+0,07 điểm %), 03/2026 (+0,01 điểm %) và 06/2026 (+0,07 điểm %).

### Phan Thị Bình — QA, trực quan hoá

- **Công cụ:** Claude.
- **Prompt then chốt (vào tệp nào):**
  1. "Rà soát danh sách luật QA của nhóm theo 5 nhóm lỗi, mỗi luật đủ tên → điều kiện → lý do → hành động" → danh sách luật QA
  2. "Hỗ trợ viết nháp hàm gắn cờ `qa_<mã>` và tính KPI trước/sau cho từng luật, ngưỡng đọc từ config" → `src/qa.py`, `configs/new-york-city.yaml`
  3. "Kiểm tra qa.py sau khi sửa và đối chiếu với danh sách luật" → `src/qa.py`, `reports/qa_report.csv`
  4. "Gợi ý cách vẽ hình theo thời gian, không gian và LLM từ `kpi_all.csv`" → `src/viz.py`, `figures/`
  5. "Vẽ thêm hình số review đoán đúng của baseline với LLM trên tập chấm để dễ giải thích hơn" → src/viz.py (hàm dung_theo_lop)
  6. "Viết từ điển dữ liệu từ các tệp kết quả và qa_report.csv" → `reports/tu_dien_du_lieu.md` (nhóm đối chiếu tên cột với tệp thật)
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
  1. "Làm sao để sửa hàm baseline_one trong src/baseline.py để nó không bị đánh lừa bởi các câu khen chê lẫn lộn và không đoán quá nhiều Positive?" → src/baseline.py
  2. "Làm sao để tính Accuracy và Macro-F1 so sánh giữa Baseline và LLM dựa trên file 100 nhãn tay?" → src/evaluate.py
- **Quá trình làm:**
  - Bản đầu: danh sách từ khoá và ngưỡng VADER được chỉnh khi đọc các review trong sheet labels_cham, tức bộ review nhóm định dùng làm tập chấm. Nhóm phát hiện khi đối chiếu từ khoá với dữ liệu: nhiều cụm chỉ xuất hiện ở 1–2 review trong 5.000 review của nhóm (ví dụ parking tickets, jackhammered, rough night) đều lấy nguyên từ review của sheet này => Baseline bản này đã "học vẹt" tập chấm.
  - Bản hiện tại: Hiếu viết lại baseline, chỉ dùng tập chỉnh data/samples/labels.csv (100 review «Nhãn tay» của đề) và từ thông dụng. Đã kiểm tra lại: không còn cụm từ khoá hiếm nào xuất hiện trong 100 review của tập chấm.
- **AI sai ở đâu và phát hiện thế nào:**
  - **Khớp chuỗi con (w in text):** bản AI viết đầu tiên khớp cả từ khoá nằm bên trong từ khác: ac (điều hoà) khớp trong "place", hate trong "whatever", roach trong "approach". Phát hiện khi đọc kết quả dự đoán, thấy nhiều khía cạnh khen vô lý; sửa bằng regex \b (hàm khop). Khi viết lại baseline, lỗi này quay lại (bản viết lại dùng lại w in low): ac khớp bên trong từ khác ở 761/1.000 review, 87% review bị gán "khen tiện nghi" thay vì 56%. Claude phát hiện khi rà bản cuối; đã đưa lại hàm khop.
  - **Đoán quá nhiều positive:** hàm VADER nguyên thuỷ (ngưỡng compound >= 0.05) đoán 96,6% trong 5.000 review của nhóm là positive. Bản đầu xử lý bằng danh sách fatal_negatives và ngưỡng 0,3 / −0,1, nhưng các ngưỡng này được chọn khi nhìn tập chấm cũ.
  - **Từ khoá không bao giờ khớp:** dữ liệu gốc dùng dấu nháy cong (didn’t) và có chỗ hai dấu cách liền nhau (wasn’t as helpful), nên các từ khoá didn't work, wasn't as helpful lấy từ labels.csv không khớp được. Claude phát hiện khi rà bản cuối; đã chuẩn hoá dấu nháy và khoảng trắng trước khi dò từ khoá.
  - **Chỉ chạy trên 100 review «Nhãn tay»:** bản viết lại không tạo dự đoán cho tập chấm. Claude sửa để chạy trên 1.000 review «Mẫu LLM» (chứa cả tập chỉnh và tập chấm).
- **Ngưỡng VADER được chọn thế nào:** thử lưới ngưỡng chỉ trên tập chỉnh labels.csv (ngưỡng dương 0,05–0,6, ngưỡng âm −0,05 đến −0,5). Ngưỡng dương 0,05–0,4 cùng cho kết quả tốt nhất, ngưỡng âm không làm đổi kết quả, nên dùng ngưỡng mặc định của VADER (±0,05). Không dùng tập chấm để chọn ngưỡng. Thứ tự luật trong baseline_one: (1) review chứa cụm trong fatal_negatives → negative; (2) pos > 0.1 và neg > 0.1 → mixed; (3) compound >= 0.05 → positive; (4) compound <= -0.05 → negative; (5) còn lại → mixed.
- **Kiểm chứng (src/evaluate.py, các tệp trong reports/):**
  - **Tập chỉnh labels.csv (92 positive, 6 mixed, 2 negative):** baseline accuracy 0,95, macro-F1 0,69; LLM 0,94 và 0,49; đoán bừa "tất cả positive" 0,92 và 0,32. Đây là điểm lạc quan của baseline vì baseline được xây trên tập này. McNemar p = 1,0; khoảng tin cậy 95% của hiệu macro-F1 (LLM − baseline) từ −0,50 đến +0,22.
  - **Tập chấm labels_cham.csv (82 positive, 13 mixed, 5 negative; baseline không được xây trên tập này):** LLM accuracy 0,91, macro-F1 0,81; baseline 0,83 và 0,57; đoán bừa 0,82 và 0,30. Khác biệt nằm ở review mixed: LLM đoán đúng 12/13, baseline 2/13. Có 15 review LLM đúng mà baseline sai, 7 review ngược lại; McNemar p = 0,13; khoảng tin cậy 95% của hiệu accuracy từ −0,01 đến +0,17 và của hiệu macro-F1 từ −0,08 đến +0,51. Kết luận: LLM tốt hơn trên mẫu này, rõ nhất ở review khen chê lẫn lộn, nhưng chênh lệch chung chưa đủ ý nghĩa thống kê.
- **Hạn chế:** tập chỉnh chỉ có 6 review mixed và 2 negative nên gần như không có gì để chỉnh ngưỡng; nhiều từ khoá lấy nguyên cụm từ review cụ thể của labels.csv nên khó khớp với review khác; far tính cả "by far the best" là chê vị trí; bathroom, towels nằm trong danh sách khen nên cứ nhắc tới là bị gán khen; VADER chỉ hiểu tiếng Anh.

## 3. Nhãn tay

100 review trong `data/samples/labels.csv` (tập chỉnh) do thành viên nhóm tự đọc và gán theo bảng mã chung (sentiment, khía cạnh khen/chê, ngôn ngữ) và 100 reviews `data/samples/labels_cham.csv` (tập chấm này không ghi khía cạnh và ngôn ngữ) cũng do các thành viên cùng đọc và gán. AI tổng hợp các reviews có dấu x để tạo nhanh thành bảng tập chỉnh có các cột `id`, `listing_id`, `comments`, `sentiment` (để trống), `aspects_pos` (để trống), `aspect_neg` (để trống), `language`.

Cả 2 tập chỉnh và chấm đều được chia 5 (mỗi người 20 reviews) xếp theo thứ tự thành viên: Nguyễn Thảo Ly, Nguyễn Anh Minh, Lương Thị Trà My, Phan Thị Bình, Trần Đức Hiếu.

## 4. Báo cáo

Bản nháp `reports/report.pdf` do mỗi thành viên tự nháp phần của mình, sau đó Lương Thị Trà My tổng hợp lại (dùng claude để rà lỗi và biên tập lại báo cáo).
Bản báo cáo chính thức được nhóm trưởng check lại kỹ từng phần và nhờ Claude rút ngắn lại còn đúng 10 trang nội dung như yêu cầu của đề.

Cụ thể:

1. Nguyễn Thảo Ly: Mục I (khách hàng và câu hỏi), Mục II (dữ liệu, tải và lọc, quy trình một lệnh), Mục VI (khuyến nghị cho OSE), Mục VIII (phân công và khai báo sử dụng AI).
2. Phan Thị Bình: Mục III (kiểm tra chất lượng dữ liệu).
3. Lương Thị Trà My: Mục IV (KPI và phát hiện), Mục VII (hạn chế của dữ liệu, phương pháp và kết quả); dàn trang và xuất PDF.
4. Nguyễn Anh Minh: Mục V.1 (thiết lập LLM) và V.3 (phân tích lỗi).
5. Trần Đức Hiếu: Mục V.2 (so sánh LLM và baseline trên nhãn tay) và V.4 (chi phí nếu chạy cho cả thành phố).
