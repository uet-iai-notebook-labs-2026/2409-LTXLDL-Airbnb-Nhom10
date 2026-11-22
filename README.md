# Bài tập lớn cuối kỳ — Inside Airbnb

**Môn học:** Lập trình xử lý dữ liệu (UET.DSE2049), học kỳ 1, năm học 2026–2027.

**Đề bài chính thức:** [Bài tập lớn Inside Airbnb](https://courses.iaidev.com/programming-for-data-processing/2627-1/projects/project_airbnb.html).

Đọc đầy đủ đề bài, phân công nhóm/thành phố và thông báo trên Canvas trước khi bắt đầu. Yêu cầu, thời hạn và rubric áp dụng theo thông báo chính thức mới nhất.

Repo template ban đầu chỉ có README này. Nhóm tự xây dựng mã nguồn, cấu hình và các sản phẩm theo đề bài, đồng thời cập nhật các mục bên dưới trong quá trình làm.

## Tạo repo của nhóm

1. Một thành viên mở [airbnb-project-template](https://github.com/tiendat-aops/airbnb-project-template), chọn **Use this template → Create a new repository**.
2. Chọn **Owner: `uet-iai-notebook-labs-2026`** và **Private**. Chỉ tạo một repo cho cả nhóm.
3. Tên gợi ý: `2627-LTXLDL-Airbnb-<TenNhom>`. Ví dụ: `2627-LTXLDL-Airbnb-dse2049_7-nhom01`.
4. Cấp quyền làm việc cho các thành viên trong nhóm; bảo đảm giảng viên phụ trách có quyền truy cập.
5. Điền URL repo vào bảng đăng ký do giảng viên cung cấp.

Nếu chưa có quyền đọc template hoặc tạo repo trong org, liên hệ giảng viên.

## Thông tin nhóm

- **Mã lớp:** UET.DSE2049 2
- **Tên/mã nhóm:** DSE2049-C02-G10-new-york-city
- **Thành phố được phân công:** New York City (United States)
- **Bên đặt hàng phân tích:** Chính quyền thành phố New York — Mayor's Office of Special Enforcement (OSE), cơ quan thực thi luật cho thuê ngắn hạn Local Law 18
- **Bốn mốc dữ liệu:** 2025-09-01, 2025-12-04, 2026-03-16, 2026-06-14

| Họ tên           | MSSV     | GitHub username  | Công việc phụ trách                                                               |
| ---------------- | -------- | ---------------- | --------------------------------------------------------------------------------- |
| Nguyễn Thảo Ly   | 25022931 | nguyenashley     | Dữ liệu và khung repo: tải, lọc theo ID, tự kiểm tra; nối các bước thành một lệnh |
| Nguyễn Anh Minh  | 25022942 | MinhMinhMinh123  | LLM: prompt, gọi Gemini, cache, ước tính chi phí                                  |
| Lương Thị Trà My | 25022953 | tmeow2407        | KPI, biên tập báo cáo PDF                                                         |
| Phan Thị Bình    | 25022797 | 25022797-lgtm    | QA và trực quan hóa                                                               |
| Trần Đức Hiếu    | 25022855 | tranduchieu-2311 | Baseline, chấm điểm, điều phối nhãn tay                                           |

Thêm dòng cho đầy đủ thành viên. Mỗi thành viên cần hiểu và giải thích được toàn bộ sản phẩm của nhóm.

## Cài đặt và chạy

Hướng dẫn dưới đây đã kiểm thử trên bản clone mới.

- **Phiên bản Python:** 3.13.5
- **Cài môi trường và thư viện** (thư viện ghim phiên bản trong `requirements.txt`):

  ```bash
  python -m venv .venv
  # Windows (PowerShell):  .venv\Scripts\activate
  #   nếu bị chặn chạy script: Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  # macOS/Linux:           source .venv/bin/activate
  pip install -r requirements.txt
  ```

- **Cấu hình thành phố, snapshot và tham số:** `configs/new-york-city.yaml`. Cách điều chỉnh (không cần sửa mã nguồn):
  - Đổi mốc chụp: sửa danh sách `snapshots`, ghi ngày trong dấu nháy, ví dụ `snapshots: ["2025-09-01", "2025-12-04", "2026-03-16", "2026-09-01"]`. Mốc mới được tự tải và lọc khi chạy lại pipeline.
  - Đổi thành phố: chép tệp thành `configs/<city>.yaml`, sửa `city`, `ma_du_lieu`, `data_root`, `currency`, `snapshots`, rồi chạy với `--config configs/<city>.yaml`.
  - Đổi tham số: ngưỡng QA trong mục `qa`, cột vùng và mốc giá của KPI trong mục `kpi`, model và cỡ lô LLM trong mục `llm`.
  - Lọc lại một mốc: xoá `data/processed/filtered/<mốc>/` rồi chạy lại.
- **Biến môi trường chứa API key:** `GEMINI_API_KEY`, nhà cung cấp Google Gemini API. Xem `.env.example`; không commit khoá thật.

  ```bash
  # Windows (PowerShell)
  $env:GEMINI_API_KEY = "<khoá của bạn>"
  # macOS/Linux
  export GEMINI_API_KEY="<khoá của bạn>"
  ```

- **Một lệnh chạy toàn bộ pipeline, bao gồm LLM:**

  ```bash
  python run_pipeline.py --config configs/new-york-city.yaml
  ```

- **Kiểm thử:** `python -m pytest -q` — 25 test trong `tests/` kiểm tra công thức chấm điểm (accuracy, macro-F1, McNemar), baseline, KPI, QA và bước lọc trên dữ liệu nhỏ tự tạo, có đáp án tính tay; không cần dữ liệu thật, không gọi API.

  Thêm `--skip-llm` để không gọi API và dùng kết quả LLM đã lưu trong `data/processed/llm_cache.jsonl`. Repo đã kèm dữ liệu đã lọc theo ID của nhóm trong `data/processed/filtered/`, pipeline tự dùng lại nên không cần tải dữ liệu thô. Mốc 2025-09-01 đã bị Inside Airbnb gỡ khỏi trang công khai, vì vậy không chạy `--force` cho mốc này.

- **Các tệp kết quả để đối chiếu:**

  | Nội dung                                                  | Tệp                                                                                                                          | Tạo bởi                           |
  | --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
  | Kiểm tra số dòng sau khi lọc                              | `reports/data_check.csv`                                                                                                     | `src/download.py`                 |
  | Dữ liệu đã lọc theo ID của nhóm                           | `data/processed/filtered/<mốc>/{listings,calendar,reviews}.csv.gz`                                                           | `src/download.py`                 |
  | QA                                                        | `reports/qa_report.csv`; dữ liệu sau QA trong `data/processed/qa/`                                                           | `src/qa.py`                       |
  | Kết quả LLM                                               | `data/processed/llm_cache.jsonl`                                                                                             | `src/llm.py`                      |
  | Ước tính chi phí LLM cho cả thành phố                     | `reports/llm_cost.csv`                                                                                                       | `src/chi_phi.py`                  |
  | Kết quả baseline (không dùng LLM)                         | `data/processed/baseline.csv`                                                                                                | `src/baseline.py`                 |
  | Chấm trên tập chỉnh (100 nhãn tay của đề)                 | `reports/llm_eval.csv`, `reports/llm_confusion.csv`, `reports/llm_errors.csv`, `reports/llm_compare.csv`                     | `src/evaluate.py`                 |
  | Chấm trên tập chấm (100 review khó, nhóm tự gán)          | `reports/llm_eval_cham.csv`, `reports/llm_confusion_cham.csv`, `reports/llm_errors_cham.csv`, `reports/llm_compare_cham.csv` | `src/evaluate.py`                 |
  | Nhãn tay – tập chỉnh                                      | `data/samples/labels.csv`                                                                                                    | nhóm gán tay                      |
  | Nhãn tay – tập chấm                                       | `data/samples/labels_cham.csv`                                                                                               | nhóm gán tay                      |
  | KPI                                                       | `data/processed/kpi_all.csv`                                                                                                 | `src/kpi.py`                      |
  | Hình                                                      | `figures/`                                                                                                                   | `src/viz.py`                      |
  | Kiểm thử                                                  | `tests/`                                                                                                                     | nhóm (chạy `python -m pytest -q`) |
  | Từ điển dữ liệu (ý nghĩa từng cột, cờ QA, định nghĩa KPI) | `reports/tu_dien_du_lieu.md`                                                                                                 | nhóm viết                         |
  | Báo cáo                                                   | `reports/report.pdf`                                                                                                         | nhóm viết                         |

## Lưu ý khi làm bài

- Commit và push thường xuyên từ đầu kỳ.
- Tạo `.gitignore` trước khi thêm dữ liệu hoặc khóa API: loại `data/raw/`, `.venv/`, `.env` và mọi tệp chứa khóa thật.
- Tạo và cập nhật `AI_USAGE.md` ở gốc repo theo yêu cầu minh bạch AI trong đề bài.
- Mã nguồn phải đọc khóa API từ biến môi trường để giảng viên có thể chạy lại bằng khóa riêng.
- Tự kiểm tra bằng cách clone repo sang thư mục mới, cài môi trường theo README và chạy lại toàn bộ pipeline.

## Nộp bài

Sau khi hoàn tất sản phẩm, cập nhật báo cáo và đẩy commit cuối lên GitHub, tạo tag theo đề bài:

```bash
git tag final
git push origin final
```

Ghi commit SHA được nộp vào báo cáo. Thời hạn, cách đăng ký và lịch vấn đáp xem tại đề bài và Canvas.
