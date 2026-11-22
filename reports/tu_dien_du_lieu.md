# Từ điển dữ liệu — DSE2049-C02-G10-new-york-city

Mô tả các tệp dữ liệu và kết quả của pipeline: mỗi cột nghĩa là gì, kiểu, đơn vị, do bước nào tạo ra. Cột gốc của Inside Airbnb giữ nguyên tên; chỉ liệt kê các cột nhóm dùng. Định nghĩa đầy đủ của cột gốc xem mục Data Dictionary trên trang Get the Data của Inside Airbnb (https://insideairbnb.com/get-the-data/).

Quy ước: `ALL` = cả mẫu; mốc (`snapshot`) dạng `YYYY-MM-DD`; ID luôn đọc dưới dạng chuỗi; tiền tệ USD.

## 1. Danh sách mẫu của nhóm (`data/samples/`)

| Tệp               | Cột                                                 | Kiểu                              | Ý nghĩa                                           |
| ----------------- | --------------------------------------------------- | --------------------------------- | ------------------------------------------------- |
| `listing_ids.csv` | `id`                                                | chuỗi                             | ID listing được giao (1.000 listing)              |
|                   | `analysis_area`                                     | chuỗi                             | Vùng phân tích A01–A08 theo sheet phân công       |
| `review_ids.csv`  | `id`, `listing_id`                                  | chuỗi                             | ID review được giao (5.000) và listing của review |
|                   | `Mẫu LLM`                                           | cờ                                | Review thuộc mẫu 1.000 review chạy LLM            |
|                   | `Nhãn tay`                                          | cờ                                | Review thuộc 100 review gán nhãn tay (tập chỉnh)  |
| `labels.csv`      | `id`, `listing_id`, `comments`                      | chuỗi                             | Tập chỉnh: 100 review «Nhãn tay» của đề           |
|                   | `sentiment`                                         | `positive` / `mixed` / `negative` | Cảm xúc chung do nhóm gán                         |
|                   | `aspects_pos`, `aspects_neg`                        | mã ngăn bằng `;`                  | Khía cạnh khen / chê (7 mã ở mục 5)               |
|                   | `language`                                          | ISO 639-1                         | Ngôn ngữ review                                   |
| `labels_cham.csv` | `id`, `listing_id`, `date`, `comments`, `sentiment` |                                   | Tập chấm: 100 review khó, chỉ gán `sentiment`     |

## 2. Dữ liệu sau khi lọc và QA

`data/processed/filtered/<mốc>/` (do `download.py` tạo) giữ nguyên cột gốc, thêm `snapshot` và `analysis_area`. `data/processed/qa/` (do `qa.py` tạo) gộp 4 mốc, thêm các cột dưới đây. Mỗi cột `qa_<mã>` là cờ True/False của một quy tắc trong `reports/qa_report.csv`; dòng bị gắn cờ vẫn được giữ, KPI tự quyết định có bỏ hay không.

### 2.1 `listings.csv.gz` — một dòng = một listing ở một mốc

| Cột                                                         | Kiểu / đơn vị                                   | Ý nghĩa                                                   | Dùng ở          |
| ----------------------------------------------------------- | ----------------------------------------------- | --------------------------------------------------------- | --------------- |
| `snapshot`                                                  | ngày                                            | Mốc chụp dữ liệu                                          | mọi KPI         |
| `id`                                                        | chuỗi                                           | ID listing                                                | khoá            |
| `analysis_area`                                             | A01–A08                                         | Vùng phân tích được giao                                  | KPI theo vùng   |
| `room_type`                                                 | danh mục                                        | Entire home/apt, Private room, Shared room, Hotel room    | KPI 1           |
| `minimum_nights`                                            | đêm                                             | Số đêm tối thiểu; < 30 là thuê ngắn hạn theo Local Law 18 | KPI 1, 2        |
| `license`                                                   | chuỗi                                           | Số đăng ký gốc: `OSE-STRREG-…`, `Exempt` hoặc trống       | KPI 2           |
| `license_norm`                                              | chuỗi                                           | `license` đã chuẩn hoá chữ hoa (quy tắc C04)              | KPI 2           |
| `license_status`                                            | `da_dang_ky` / `mien_tru` / `khong_co` / `khac` | Có số OSE-STRREG / ghi Exempt / trống / sai định dạng     | KPI 2           |
| `availability_90`                                           | ngày (0–90)                                     | Số ngày còn trống trong 90 ngày tới theo Inside Airbnb    | đối chiếu KPI 3 |
| `number_of_reviews_ltm`                                     | review                                          | Số review trong 12 tháng gần nhất                         | KPI 4           |
| `calculated_host_listings_count`                            | listing                                         | Số listing của cùng chủ nhà trong thành phố               | KPI 5           |
| `host_id`                                                   | chuỗi                                           | ID chủ nhà                                                | QA D04          |
| `price`                                                     | chuỗi `$1,234.00`                               | Giá gốc một đêm                                           | —               |
| `price_num`                                                 | USD/đêm                                         | `price` đổi sang số (quy tắc T01)                         | KPI 6           |
| `price_ok`                                                  | USD/đêm                                         | `price_num` sau khi bỏ dòng dính M01, O01, O02, T01       | KPI 6           |
| `latitude`, `longitude`                                     | độ                                              | Toạ độ (đã làm nhiễu bởi Inside Airbnb)                   | bản đồ, QA O04  |
| `neighbourhood_group_cleansed`                              | danh mục                                        | Quận: Manhattan, Brooklyn, Queens, Bronx, Staten Island   | QA C02          |
| `review_scores_rating`                                      | điểm 0–5                                        | Điểm đánh giá trung bình                                  | QA M02, T04     |
| `first_review`, `last_review`, `last_scraped`, `host_since` | ngày                                            | Các mốc thời gian của listing                             | QA T02, T03     |
| `qa_co_canh_bao`                                            | bool                                            | True nếu listing dính ít nhất một cờ QA                   | thống kê QA     |

| Cột cờ   | Kiểu | Quy tắc                                                | Hành động                                                                           |
| -------- | ---- | ------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| `qa_M01` | bool | Giá trị thiếu: `thieu_gia`                             | gắn cờ; KPI giá bỏ qua dòng này (mốc 2025-12-04 không có KPI giá)                   |
| `qa_M02` | bool | Giá trị thiếu: `thieu_diem_danh_gia`                   | gắn cờ; KPI điểm chỉ tính trên listing có điểm                                      |
| `qa_M03` | bool | Giá trị thiếu: `thieu_phong_giuong_tam`                | gắn cờ; không điền giá trị giả                                                      |
| `qa_M05` | bool | Giá trị thiếu: `thieu_trang_thai_hoat_dong`            | gắn cờ; KPI listing hoạt động dựa thêm vào availability và review 12 tháng          |
| `qa_O01` | bool | Ngoại lai: `gia_ngoai_nguong`                          | gắn cờ; KPI giá bỏ qua dòng này                                                     |
| `qa_O02` | bool | Ngoại lai: `gia_cao_bat_thuong_iqr`                    | gắn cờ; loại khỏi KPI 6 (kpi.py dùng trực tiếp cờ qa_O02, không tự tính lại ngưỡng) |
| `qa_O03` | bool | Ngoại lai: `dem_toi_thieu_qua_lon`                     | gắn cờ                                                                              |
| `qa_O04` | bool | Ngoại lai: `toa_do_ngoai_8_vung`                       | gắn cờ; KPI theo vùng dùng analysis_area cố định từ listing_ids.csv                 |
| `qa_O05` | bool | Ngoại lai: `gia_nhay_giua_moc`                         | gắn cờ mọi mốc của listing đó; kiểm tra thủ công vài ví dụ                          |
| `qa_D01` | bool | Trùng lặp: `trung_id_trong_moc`                        | loại, giữ dòng đầu tiên                                                             |
| `qa_D02` | bool | Trùng lặp: `nghi_trung_listing`                        | gắn cờ; không loại vì có thể là nhiều phòng thật                                    |
| `qa_D03` | bool | Trùng lặp: `so_review_giam_giua_moc`                   | gắn cờ                                                                              |
| `qa_D04` | bool | Trùng lặp: `doi_chu_nha_giua_moc`                      | gắn cờ mọi mốc của listing đó                                                       |
| `qa_T01` | bool | Sai kiểu / logic: `gia_sai_dinh_dang`                  | sửa: tạo cột price_num; dòng không đổi được thì gắn cờ                              |
| `qa_T02` | bool | Sai kiểu / logic: `ngay_sai_dinh_dang`                 | sửa: ép sang datetime; dòng không đọc được thì gắn cờ                               |
| `qa_T03` | bool | Sai kiểu / logic: `ngay_mau_thuan`                     | gắn cờ                                                                              |
| `qa_T04` | bool | Sai kiểu / logic: `diem_hoac_ngay_trong_ngoai_mien`    | gắn cờ                                                                              |
| `qa_T05` | bool | Sai kiểu / logic: `availability_mau_thuan`             | gắn cờ                                                                              |
| `qa_K05` | bool | Sai kiểu / logic: `availability_90_lech_lich`          | gắn cờ; KPI ngày kín tính từ calendar (chi tiết từng ngày)                          |
| `qa_C01` | bool | Sai danh mục / khoá: `loai_phong_la`                   | gắn cờ                                                                              |
| `qa_C02` | bool | Sai danh mục / khoá: `quan_la`                         | gắn cờ                                                                              |
| `qa_C03` | bool | Sai danh mục / khoá: `vung_phan_tich_la`               | gắn cờ                                                                              |
| `qa_C04` | bool | Sai danh mục / khoá: `giay_phep_viet_thuong`           | sửa: đổi sang 'OSE-STRREG-...' ở cột license_norm                                   |
| `qa_C05` | bool | Sai danh mục / khoá: `giay_phep_sai_dinh_dang`         | gắn cờ; xếp vào nhóm 'khác' khi tính KPI giấy phép                                  |
| `qa_C06` | bool | Sai danh mục / khoá: `gia_tri_bool_la`                 | sửa: đổi t/f sang True/False; giá trị lạ thì gắn cờ                                 |
| `qa_C07` | bool | Sai danh mục / khoá: `doi_loai_phong_hoac_vung`        | gắn cờ mọi mốc của listing đó                                                       |
| `qa_C08` | bool | Sai danh mục / khoá: `so_listing_chu_nha_khong_hop_le` | gắn cờ                                                                              |

### 2.2 `calendar.csv.gz` — một dòng = một listing × một ngày ở một mốc

| Cột                                         | Kiểu / đơn vị | Ý nghĩa                                                                   |
| ------------------------------------------- | ------------- | ------------------------------------------------------------------------- |
| `snapshot`, `listing_id`                    |               | Mốc và listing                                                            |
| `date`                                      | ngày          | Ngày trong lịch 365 ngày kể từ mốc                                        |
| `available`                                 | `t` / `f`     | `f` = ngày không còn trống (đã đặt hoặc chủ nhà tự khoá) — dùng cho KPI 3 |
| `price`, `minimum_nights`, `maximum_nights` |               | Cột gốc của calendar                                                      |

| Cột cờ   | Kiểu | Quy tắc                                          | Hành động                                           |
| -------- | ---- | ------------------------------------------------ | --------------------------------------------------- |
| `qa_K01` | bool | Trùng lặp: `trung_ngay_lich`                     | loại, giữ dòng đầu tiên                             |
| `qa_K02` | bool | Sai kiểu / logic: `dem_toi_da_nho_hon_toi_thieu` | gắn cờ                                              |
| `qa_K03` | bool | Sai kiểu / logic: `available_la`                 | sửa: đổi t/f sang True/False; giá trị lạ thì gắn cờ |
| `qa_K04` | bool | Giá trị thiếu: `lich_khong_du_365_ngay`          | gắn cờ                                              |

### 2.3 `reviews.csv.gz` — một dòng = một review ở một mốc

| Cột                            | Kiểu  | Ý nghĩa                                                                              |
| ------------------------------ | ----- | ------------------------------------------------------------------------------------ |
| `snapshot`, `id`, `listing_id` | chuỗi | Mốc, ID review, ID listing                                                           |
| `date`                         | ngày  | Ngày khách viết review                                                               |
| `reviewer_id`, `reviewer_name` | chuỗi | Người viết                                                                           |
| `comments`                     | chuỗi | Nội dung gốc                                                                         |
| `comments_clean`               | chuỗi | `comments` đã thay `<br/>` bằng khoảng trắng (quy tắc R04); dùng cho LLM và baseline |

| Cột cờ   | Kiểu | Quy tắc                                         | Hành động                                                      |
| -------- | ---- | ----------------------------------------------- | -------------------------------------------------------------- |
| `qa_R01` | bool | Trùng lặp: `trung_review_id_trong_moc`          | loại, giữ dòng đầu tiên                                        |
| `qa_R02` | bool | Trùng lặp: `review_lap_giua_moc`                | gắn cờ; không loại vì mỗi mốc cần đủ review có date ≤ ngày mốc |
| `qa_R03` | bool | Giá trị thiếu: `binh_luan_rong_hoac_qua_ngan`   | gắn cờ; không gửi LLM                                          |
| `qa_R04` | bool | Sai kiểu / logic: `binh_luan_co_the_html`       | sửa: thay '<br/>' bằng khoảng trắng ở cột comments_clean       |
| `qa_R05` | bool | Sai kiểu / logic: `ngay_review_khong_hop_le`    | gắn cờ                                                         |
| `qa_R06` | bool | Sai danh mục / khoá: `review_ngoai_mau_listing` | gắn cờ                                                         |

## 3. KPI — `data/processed/kpi_all.csv` (do `kpi.py` tạo)

| Cột        | Ý nghĩa                                       |
| ---------- | --------------------------------------------- |
| `kpi`      | Mã KPI (bảng dưới)                            |
| `snapshot` | Mốc                                           |
| `area`     | A01–A08 hoặc `ALL`                            |
| `value`    | Giá trị KPI                                   |
| `unit`     | `%` hoặc `USD`                                |
| `n`        | Số listing (hoặc review với KPI 7) làm mẫu số |
| `n_loai`   | Số dòng bị loại khỏi KPI do cờ QA             |

| `kpi`                                                            | Định nghĩa                                                                                           | Đơn vị  | Mốc        |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------- | ---------- |
| `KPI1_ty_le_ngan_han`                                            | Nguyên căn có `minimum_nights` < 30 / tổng nguyên căn (bỏ cờ O03)                                    | %       | 4 mốc      |
| `KPI2_da_dang_ky`, `KPI2_mien_tru`, `KPI2_khong_co`, `KPI2_khac` | Cơ cấu `license_status` trong listing có `minimum_nights` < 30                                       | %       | 4 mốc      |
| `KPI3_ngay_kin_90t`                                              | Trung bình theo listing của (ngày `available = f` / số ngày có trong lịch) trong 90 ngày từ mốc      | %       | 4 mốc      |
| `KPI4_co_review_12t`                                             | Listing có `number_of_reviews_ltm` > 0 / tổng listing                                                | %       | 4 mốc      |
| `KPI5_chu_co_>=2_listing`                                        | Listing có `calculated_host_listings_count` ≥ 2 / tổng listing                                       | %       | 4 mốc      |
| `KPI6_gia_trung_vi`                                              | Trung vị `price_num` (bỏ cờ M01, O01, O02)                                                           | USD/đêm | 2026-06-14 |
| `KPI7_do_on_an_toan_LLM`                                         | Review được LLM gắn chê `do_on` hoặc `an_toan` / review trong mẫu 1.000 có nhãn LLM (bỏ cờ R03, R05) | %       | 2026-06-14 |

## 4. Kết quả LLM và baseline

| Tệp                                            | Cột                                                                                                                     | Ý nghĩa                                              |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `data/processed/reviews_sample.csv`            | `snapshot`, `listing_id`, `id`, `date`, `comments`                                                                      | 1.000 review mẫu gửi cho LLM                         |
| `data/processed/llm_cache.jsonl`               | mỗi dòng một JSON: `review_id`, `listing_id`, `date`, `comments`, `sentiment`, `aspects_pos`, `aspects_neg`, `language` | Kết quả Gemini; lần chạy sau dùng lại, không gọi API |
| `data/processed/llm_reviews_new-york-city.csv` | như trên, dạng bảng                                                                                                     | Bản CSV của cache để đọc nhanh                       |
| `data/processed/baseline.csv`                  | `review_id`, `sentiment`, `aspects_pos`, `aspects_neg`, `language`                                                      | Kết quả baseline (VADER + từ khoá + langdetect)      |

## 5. Mã khía cạnh (`aspects_pos`, `aspects_neg`)

| Mã          | Khía cạnh |
| ----------- | --------- |
| `vi_tri`    | Vị trí    |
| `sach_se`   | Sạch sẽ   |
| `chu_nha`   | Chủ nhà   |
| `gia_tri`   | Đáng tiền |
| `tien_nghi` | Tiện nghi |
| `do_on`     | Độ ồn     |
| `an_toan`   | An toàn   |

## 6. Báo cáo kiểm tra và đánh giá (`reports/`)

| Tệp                        | Cột                                                                                          | Ý nghĩa                                                             |
| -------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `data_check.csv`           | `snapshot`, `check`, `value`, `expected`, `ok`                                               | Tự kiểm tra sau khi lọc: số đo thực tế so với số trong sheet của đề |
| `qa_report.csv`            | `ma_luat`, `nhom_loi`, `ten_luat`, `bang`, `snapshot`, `dieu_kien`, `ly_do`, `hanh_dong`     | Mỗi dòng = một quy tắc QA ở một mốc                                 |
|                            | `so_dong_truoc`, `so_dong_vi_pham`, `ty_le_vi_pham`, `so_dong_sau`                           | Số dòng trước, vi phạm, tỉ lệ, sau khi áp quy tắc                   |
|                            | `kpi`, `kpi_truoc`, `kpi_sau`, `ghi_chu`                                                     | KPI bị ảnh hưởng và giá trị trước / sau khi bỏ dòng vi phạm         |
| `llm_eval[_cham].csv`      | `phuong_phap` (`llm` / `baseline` / `doan_bua`), `nhiem_vu`, `chi_so`, `lop`, `gia_tri`, `n` | Accuracy, macro-F1, precision/recall/F1 từng lớp và từng khía cạnh  |
| `llm_confusion[_cham].csv` | `nhan_tay`, `phuong_phap`, `positive`, `mixed`, `negative`                                   | Bảng nhầm lẫn sentiment                                             |
| `llm_errors[_cham].csv`    | nhãn `_tay`, `_llm`, `_base`; `sai_o`, `comments`, `nguyen_nhan`                             | Review LLM hoặc baseline chấm sai                                   |
| `llm_compare[_cham].csv`   | `chi_so`, `gia_tri`                                                                          | Số cặp bất đồng, p-value McNemar, khoảng tin cậy bootstrap          |
| `llm_cost.csv`             | `chi_so`, `gia_tri`, `ghi_chu`                                                               | Ước tính token, chi phí, thời gian nếu chạy LLM cho toàn thành phố  |

Hậu tố `_cham` = kết quả trên tập chấm `labels_cham.csv`; không hậu tố = tập chỉnh `labels.csv`.
