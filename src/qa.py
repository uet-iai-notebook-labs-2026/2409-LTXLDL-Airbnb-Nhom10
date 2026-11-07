"""Bước 2 của pipeline: kiểm tra chất lượng dữ liệu (QA).

Đọc dữ liệu đã lọc ở data/processed/filtered/<mốc>/, áp các luật QA, rồi ghi:
  - data/processed/qa/{listings,reviews,calendar}.csv.gz : dữ liệu 4 mốc gộp lại, đã ép kiểu,
    mỗi luật "gắn cờ" thành một cột qa_<mã luật> (True = dòng vi phạm).
  - reports/qa_report.csv : mỗi luật x mỗi mốc một dòng: số dòng trước/vi phạm/sau, KPI trước/sau.

Mỗi luật có 4 phần theo đề: tên, điều kiện, lý do, hành động.
Hành động ưu tiên "gắn cờ" (giữ dòng, để KPI tự quyết định có dùng hay không).
Chỉ "loại" khi dòng chắc chắn là bản lặp, và "sửa" khi lỗi định dạng sửa được mà không mất thông tin.

KPI trước/sau: "trước" tính trên tất cả các dòng của mốc, "sau" tính khi bỏ các dòng vi phạm luật đó.
Nhờ vậy thấy được mỗi luật làm KPI thay đổi bao nhiêu.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOM_TYPES = {"Entire home/apt", "Private room", "Shared room", "Hotel room"}
BOROUGHS = {"Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"}
LICENSE_OK = re.compile(r"^(Exempt|OSE-STRREG-\d{7})$")
BOOL_COLS = ["host_is_superhost", "host_has_profile_pic", "host_identity_verified",
             "has_availability", "instant_bookable"]
DATE_COLS = ["last_scraped", "host_since", "first_review", "last_review"]

# Mỗi luật thuộc 1 trong 5 loại lỗi đề yêu cầu
NHOM_LOI = {
    **{m: "Giá trị thiếu" for m in ["M01", "M02", "M03", "M04", "M05", "R03", "K04"]},
    **{m: "Ngoại lai" for m in ["O01", "O02", "O03", "O04", "O05"]},
    **{m: "Trùng lặp" for m in ["D01", "D02", "D03", "D04", "R01", "R02", "K01"]},
    **{m: "Sai kiểu / logic" for m in ["T01", "T02", "T03", "T04", "T05", "R04", "R05", "K02", "K03", "K05"]},
    **{m: "Sai danh mục / khoá" for m in ["C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "R06"]},
}


# ---------- Đọc và ép kiểu ----------
def doc_ba_bang(cfg):
    goc = Path(cfg["paths"]["filtered"])
    lst, rev, cal = [], [], []
    for snap in cfg["snapshots"]:
        d = goc / snap
        # id rất dài (tới 19 chữ số) vượt độ chính xác của float -> luôn đọc dạng chuỗi
        lst.append(pd.read_csv(d / "listings.csv.gz", dtype={"id": str, "host_id": str}, low_memory=False))
        rev.append(pd.read_csv(d / "reviews.csv.gz", dtype={"id": str, "listing_id": str, "reviewer_id": str}))
        cal.append(pd.read_csv(d / "calendar.csv.gz", dtype={"listing_id": str}))
    return (pd.concat(lst, ignore_index=True), pd.concat(rev, ignore_index=True),
            pd.concat(cal, ignore_index=True))


def sang_bool(s):
    return s.map({"t": True, "f": False})  # giá trị khác t/f -> NaN (luật C06 bắt)


def ep_kieu(lst, rev, cal):
    lst["price_raw"] = lst["price"]
    lst["price_num"] = pd.to_numeric(lst["price"].astype("string").str.replace(r"[$,]", "", regex=True),
                                     errors="coerce").astype("float64")
    for c in BOOL_COLS:
        if c in lst:
            lst[c + "_raw"] = lst[c]
            lst[c] = sang_bool(lst[c])
    for c in DATE_COLS:
        lst[c + "_raw"] = lst[c]
        lst[c] = pd.to_datetime(lst[c], errors="coerce")
    for c in ["host_response_rate", "host_acceptance_rate"]:
        lst[c] = pd.to_numeric(lst[c].astype("string").str.rstrip("%"), errors="coerce").astype("float64") / 100
    lst["snapshot_date"] = pd.to_datetime(lst["snapshot"])

    rev["date_raw"] = rev["date"]
    rev["date"] = pd.to_datetime(rev["date"], errors="coerce")
    rev["snapshot_date"] = pd.to_datetime(rev["snapshot"])

    cal["available_raw"] = cal["available"]
    cal["available"] = sang_bool(cal["available"])
    cal["date"] = pd.to_datetime(cal["date"], errors="coerce")
    return lst, rev, cal


# ---------- KPI dùng để đo ảnh hưởng của luật (theo bảng 7 KPI của nhóm) ----------
# Mỗi luật ghi KPI nó ảnh hưởng. "trước" = tính trên mọi dòng của mốc, "sau" = bỏ dòng vi phạm
# (luật "sửa": tính lại trên giá trị đã sửa). Luật không ảnh hưởng KPI nào thì kpi=None.
LICH90 = {}      # (snapshot, listing_id) -> (số ngày đã kín, số ngày) trong 90 ngày kể từ mốc
MAU_LLM = set()  # id review thuộc mẫu LLM 1.000 review


def kpi1_ngan_han(df):
    """KPI 1: % listing nguyên căn có minimum_nights < 30 (bỏ dòng thiếu minimum_nights)."""
    e = df[(df["room_type"] == "Entire home/apt") & df["minimum_nights"].notna()]
    return 100 * (e["minimum_nights"] < 30).mean()


def kpi2_dang_ky(df):
    """KPI 2: trong listing < 30 đêm, % có số đăng ký OSE-STRREG-... (chữ hoa đúng chuẩn)."""
    s = df.loc[df["minimum_nights"] < 30, "license"].astype("string")
    return 100 * s.str.match(r"^OSE-STRREG-\d{7}$").fillna(False).mean()


def kpi3_ngay_kin_90(df):
    """KPI 3: % ngày available = f trong 90 ngày kể từ mốc.
    Nhận bảng calendar (có cột date/available) hoặc bảng listings (tra từ LICH90)."""
    if "available" in df and "date" in df:
        moc = pd.to_datetime(df["snapshot"])
        w = df[(df["date"] >= moc) & (df["date"] < moc + pd.Timedelta(days=90))]
        return 100 * (w["available"] == False).mean()  # noqa: E712
    cap = [LICH90.get(k, (0, 0)) for k in zip(df["snapshot"], df["id"])]
    kin, tong = sum(c[0] for c in cap), sum(c[1] for c in cap)
    return 100 * kin / tong if tong else np.nan


def kpi4_co_review_12_thang(df):
    """KPI 4: % listing có number_of_reviews_ltm > 0."""
    return 100 * (df["number_of_reviews_ltm"] > 0).mean()


def kpi5_tap_trung_chu_nha(df):
    """KPI 5: % listing có calculated_host_listings_count >= 2."""
    return 100 * (df["calculated_host_listings_count"] >= 2).mean()


def kpi6_gia_trung_vi(df):
    """KPI 6: giá trung vị một đêm (USD). Nhóm chỉ báo cáo ở mốc cuối; mốc 2025-12-04 không có giá."""
    return df["price_num"].median()


def kpi7_so_review_mau_llm(df):
    """KPI 7 cần kết quả Gemini; ở bước QA đo ảnh hưởng bằng số dòng review thuộc mẫu LLM (n)."""
    return float(df["id"].isin(MAU_LLM).sum())


TEN_KPI = {
    kpi1_ngan_han: "KPI 1 – % nguyên căn < 30 đêm",
    kpi2_dang_ky: "KPI 2 – % có số đăng ký OSE (listing < 30 đêm)",
    kpi3_ngay_kin_90: "KPI 3 – % ngày đã kín 90 ngày tới",
    kpi4_co_review_12_thang: "KPI 4 – % có review trong 12 tháng",
    kpi5_tap_trung_chu_nha: "KPI 5 – % listing của chủ có ≥ 2 listing",
    kpi6_gia_trung_vi: "KPI 6 – giá trung vị (USD)",
    kpi7_so_review_mau_llm: "KPI 7 – số review trong mẫu LLM (n)",
}


# ---------- Danh sách luật ----------
def luat_listings(lst, cfg, area_hop_le, lich90):
    q = cfg.get("qa", {})
    gia_min, gia_max = q.get("price_min_usd", 10), q.get("price_max_usd", 10000)
    nhay = q.get("price_jump_ratio", 3)
    dem_max = q.get("min_nights_cap", 365)
    vung = q.get("areas", {})  # 8 hình chữ nhật của sheet «Vùng»: [lon_min, lat_min, lon_max, lat_max]
    iqr_k = q.get("price_iqr_k", 3)

    # ngưỡng giá cao theo IQR, tính trên toàn mốc (không chia loại phòng) để khớp KPI 6
    g = lst.groupby("snapshot")["price_num"]
    q1, q3 = g.transform(lambda s: s.quantile(.25)), g.transform(lambda s: s.quantile(.75))
    tran_iqr = q3 + iqr_k * (q3 - q1)

    # giá đổi giữa các mốc: max/min của cùng một listing
    gmax = lst.groupby("id")["price_num"].transform("max")
    gmin = lst.groupby("id")["price_num"].transform("min")

    # số review giảm so với mốc trước (review không thể "mất" nếu dữ liệu đúng)
    lst = lst.sort_values(["id", "snapshot"])
    giam = lst.groupby("id")["number_of_reviews"].diff() < 0
    lst = lst.sort_index()
    giam = giam.reindex(lst.index)

    # số ngày còn trống trong 90 ngày tới theo calendar, để đối chiếu với cột availability_90
    cal90 = lst.set_index(["snapshot", "id"]).index.map(lich90).to_series(index=lst.index).astype("float64")
    lech90 = q.get("availability_90_tolerance", 5)

    lic = lst["license"].astype("string")
    lic_sua = lic.str.strip().str.replace(r"^ose-strreg-", "OSE-STRREG-", case=False, regex=True)

    return [
        # --- Giá trị thiếu ---
        dict(ma="M01", ten="thieu_gia", bang="listings", kpi=kpi6_gia_trung_vi,
             dieu_kien="price trống hoặc không đọc được",
             ly_do="Không tính được giá; mốc 2025-12-04 Inside Airbnb bỏ trống giá của toàn bộ listing",
             hanh_dong="gắn cờ; KPI giá bỏ qua dòng này (mốc 2025-12-04 không có KPI giá)",
             mask=lst["price_num"].isna()),
        dict(ma="M02", ten="thieu_diem_danh_gia", bang="listings", kpi=None,
             dieu_kien="review_scores_rating trống",
             ly_do="Listing chưa có review nào nên chưa có điểm; không phải lỗi nhập liệu",
             hanh_dong="gắn cờ; KPI điểm chỉ tính trên listing có điểm",
             mask=lst["review_scores_rating"].isna()),
        dict(ma="M03", ten="thieu_phong_giuong_tam", bang="listings", kpi=None,
             dieu_kien="bedrooms, beds hoặc bathrooms trống",
             ly_do="Thiếu thông tin quy mô chỗ ở; vẫn dùng được cho KPI không cần các cột này",
             hanh_dong="gắn cờ; không điền giá trị giả",
             mask=lst[["bedrooms", "beds", "bathrooms"]].isna().any(axis=1)),
        dict(ma="M05", ten="thieu_trang_thai_hoat_dong", bang="listings", kpi=None,
             dieu_kien="has_availability trống",
             ly_do="Không biết listing còn nhận khách không; cần cho KPI 'listing còn hoạt động'",
             hanh_dong="gắn cờ; KPI listing hoạt động dựa thêm vào availability và review 12 tháng",
             mask=lst["has_availability"].isna()),
        # --- Ngoại lai ---
        dict(ma="O01", ten="gia_ngoai_nguong", bang="listings", kpi=kpi6_gia_trung_vi,
             dieu_kien=f"price_num < {gia_min} hoặc > {gia_max} USD/đêm",
             ly_do="Giá phi thực tế, thường do nhập sai hoặc giá giữ chỗ",
             hanh_dong="gắn cờ; KPI giá bỏ qua dòng này",
             mask=(lst["price_num"] < gia_min) | (lst["price_num"] > gia_max)),
        dict(ma="O02", ten="gia_cao_bat_thuong_iqr", bang="listings", kpi=kpi6_gia_trung_vi,
             dieu_kien=f"price_num > Q3 + {iqr_k}*IQR tính trên toàn mốc, không chia loại phòng (config qa.price_iqr_k)",
             ly_do="Căn hạng sang hoặc giá sai; kéo lệch giá trung bình",
             hanh_dong="gắn cờ; loại khỏi KPI 6 (kpi.py dùng trực tiếp cờ qa_O02, không tự tính lại ngưỡng)",
             mask=lst["price_num"] > tran_iqr),
        dict(ma="O03", ten="dem_toi_thieu_qua_lon", bang="listings", kpi=kpi1_ngan_han,
             dieu_kien=f"minimum_nights > {dem_max}",
             ly_do="Quá một năm thì không còn là cho thuê lưu trú",
             hanh_dong="gắn cờ", mask=lst["minimum_nights"] > dem_max),
        dict(ma="O04", ten="toa_do_ngoai_8_vung", bang="listings", kpi=None,
             dieu_kien="toạ độ (latitude, longitude) không rơi vào hình chữ nhật nào trong 8 vùng A01–A08 "
                       "(sheet «Vùng», config qa.areas)",
             ly_do="Đề yêu cầu listing nằm trong 8 vùng phân tích; listing ngoài cả 8 vùng làm sai KPI theo vùng và bản đồ",
             hanh_dong="gắn cờ; KPI theo vùng dùng analysis_area cố định từ listing_ids.csv",
             mask=ngoai_8_vung(lst, vung)),
        dict(ma="O05", ten="gia_nhay_giua_moc", bang="listings", kpi=None,
             dieu_kien=f"giá cao nhất / thấp nhất của cùng listing qua các mốc > {nhay}",
             ly_do="Giá đổi quá mạnh giữa hai quý, có thể do nhập sai hoặc đổi kiểu cho thuê",
             hanh_dong="gắn cờ mọi mốc của listing đó; kiểm tra thủ công vài ví dụ",
             mask=(gmax / gmin) > nhay),
        # --- Trùng lặp ---
        dict(ma="D01", ten="trung_id_trong_moc", bang="listings", kpi=kpi1_ngan_han,
             dieu_kien="cùng id xuất hiện nhiều lần trong một mốc",
             ly_do="Bản ghi lặp sẽ bị đếm hai lần",
             hanh_dong="loại, giữ dòng đầu tiên",
             mask=lst.duplicated(["snapshot", "id"])),
        dict(ma="D02", ten="nghi_trung_listing", bang="listings", kpi=kpi5_tap_trung_chu_nha,
             dieu_kien="cùng host_id và cùng name trong một mốc (khác id)",
             ly_do="Chủ nhà đăng nhiều tin giống hệt nhau, có thể là cùng một chỗ ở",
             hanh_dong="gắn cờ; không loại vì có thể là nhiều phòng thật",
             mask=lst.duplicated(["snapshot", "host_id", "name"], keep=False)),
        dict(ma="D03", ten="so_review_giam_giua_moc", bang="listings", kpi=None,
             dieu_kien="number_of_reviews nhỏ hơn mốc liền trước của cùng listing",
             ly_do="Số review tích luỹ không thể giảm; dấu hiệu review bị xoá hoặc dữ liệu lỗi",
             hanh_dong="gắn cờ", mask=giam.fillna(False)),
        dict(ma="D04", ten="doi_chu_nha_giua_moc", bang="listings", kpi=kpi5_tap_trung_chu_nha,
             dieu_kien="cùng id nhưng host_id khác nhau giữa các mốc",
             ly_do="Listing được chuyển chủ; ảnh hưởng KPI theo chủ nhà",
             hanh_dong="gắn cờ mọi mốc của listing đó",
             mask=lst.groupby("id")["host_id"].transform("nunique") > 1),
        # --- Sai kiểu ---
        dict(ma="T01", ten="gia_sai_dinh_dang", bang="listings", kpi=kpi6_gia_trung_vi,
             dieu_kien="price có giá trị nhưng không đổi được sang số sau khi bỏ '$' và ','",
             ly_do="Giá lưu dạng chuỗi '$1,234.00', phải ép sang số",
             hanh_dong="sửa: tạo cột price_num; dòng không đổi được thì gắn cờ",
             mask=lst["price_raw"].notna() & lst["price_num"].isna()),
        dict(ma="T02", ten="ngay_sai_dinh_dang", bang="listings", kpi=kpi3_ngay_kin_90,
             dieu_kien="last_scraped / host_since / first_review / last_review có giá trị nhưng không đọc được ngày",
             ly_do="Ngày sai định dạng làm hỏng phân tích theo thời gian",
             hanh_dong="sửa: ép sang datetime; dòng không đọc được thì gắn cờ",
             mask=pd.concat([lst[c + "_raw"].notna() & lst[c].isna() for c in DATE_COLS], axis=1).any(axis=1)),
        dict(ma="T03", ten="ngay_mau_thuan", bang="listings", kpi=None,
             dieu_kien="first_review > last_review, hoặc last_review sau ngày chụp",
             ly_do="Thứ tự thời gian vô lý",
             hanh_dong="gắn cờ",
             mask=(lst["first_review"] > lst["last_review"]) | (lst["last_review"] > lst["snapshot_date"])),
        dict(ma="T04", ten="diem_hoac_ngay_trong_ngoai_mien", bang="listings", kpi=None,
             dieu_kien="review_scores_rating ngoài [0, 5] hoặc availability_365 ngoài [0, 365]",
             ly_do="Giá trị vượt miền hợp lệ của cột",
             hanh_dong="gắn cờ",
             mask=~lst["review_scores_rating"].between(0, 5) & lst["review_scores_rating"].notna()
                  | ~lst["availability_365"].between(0, 365)),
        dict(ma="T05", ten="availability_mau_thuan", bang="listings", kpi=kpi4_co_review_12_thang,
             dieu_kien="availability_30/60/90 ngoài miền [0, 30/60/90] hoặc không tăng dần, "
                       "hoặc number_of_reviews_ltm > number_of_reviews",
             ly_do="Các cột đếm lồng nhau phải tăng dần; review 12 tháng không thể nhiều hơn tổng review",
             hanh_dong="gắn cờ",
             mask=~lst["availability_30"].between(0, 30) | ~lst["availability_60"].between(0, 60)
                  | ~lst["availability_90"].between(0, 90)
                  | (lst["availability_30"] > lst["availability_60"]) | (lst["availability_60"] > lst["availability_90"])
                  | (lst["number_of_reviews_ltm"] > lst["number_of_reviews"])),
        dict(ma="K05", ten="availability_90_lech_lich", bang="listings", kpi=kpi3_ngay_kin_90,
             dieu_kien=f"|availability_90 - số ngày available trong calendar 90 ngày tới| > {lech90}",
             ly_do="Hai nguồn trong cùng mốc phải khớp; KPI 'ngày đã kín 90 ngày tới' cần biết dùng nguồn nào",
             hanh_dong="gắn cờ; KPI ngày kín tính từ calendar (chi tiết từng ngày)",
             mask=((lst["availability_90"] - cal90).abs() > lech90) | cal90.isna()),
        # --- Sai danh mục ---
        dict(ma="C01", ten="loai_phong_la", bang="listings", kpi=kpi1_ngan_han,
             dieu_kien=f"room_type không thuộc {sorted(ROOM_TYPES)}",
             ly_do="Danh mục lạ làm sai KPI chia theo loại phòng",
             hanh_dong="gắn cờ", mask=~lst["room_type"].isin(ROOM_TYPES)),
        dict(ma="C02", ten="quan_la", bang="listings", kpi=None,
             dieu_kien="neighbourhood_group_cleansed không phải 1 trong 5 quận của NYC",
             ly_do="Sai quận làm sai phân tích theo không gian",
             hanh_dong="gắn cờ", mask=~lst["neighbourhood_group_cleansed"].isin(BOROUGHS)),
        dict(ma="C03", ten="vung_phan_tich_la", bang="listings", kpi=kpi1_ngan_han,
             dieu_kien="analysis_area trống hoặc không có trong listing_ids.csv",
             ly_do="KPI theo vùng cần đúng 8 vùng của đề",
             hanh_dong="gắn cờ", mask=~lst["analysis_area"].isin(area_hop_le)),
        dict(ma="C04", ten="giay_phep_viet_thuong", bang="listings", kpi=kpi2_dang_ky,
             dieu_kien="license dạng 'ose-strreg-...' (chữ thường)",
             ly_do="Cùng một mã đăng ký OSE nhưng viết khác, sẽ bị đếm thành loại khác",
             hanh_dong="sửa: đổi sang 'OSE-STRREG-...' ở cột license_norm",
             mask=(lic != lic_sua).fillna(False), sua=("license_norm", lic_sua, "license")),
        dict(ma="C05", ten="giay_phep_sai_dinh_dang", bang="listings", kpi=kpi2_dang_ky,
             dieu_kien="license (sau khi sửa C04) có giá trị nhưng không phải 'Exempt' hay 'OSE-STRREG-' + 7 số",
             ly_do="Không phân loại được tình trạng đăng ký theo Local Law 18",
             hanh_dong="gắn cờ; xếp vào nhóm 'khác' khi tính KPI giấy phép",
             mask=lic_sua.notna() & ~lic_sua.fillna("").str.match(LICENSE_OK)),
        dict(ma="C06", ten="gia_tri_bool_la", bang="listings", kpi=None,
             dieu_kien="các cột t/f (" + ", ".join(BOOL_COLS) + ") có giá trị khác 't'/'f'",
             ly_do="Không đổi được sang True/False",
             hanh_dong="sửa: đổi t/f sang True/False; giá trị lạ thì gắn cờ",
             mask=pd.concat([lst[c + "_raw"].notna() & lst[c].isna() for c in BOOL_COLS if c in lst],
                            axis=1).any(axis=1)),
        dict(ma="C07", ten="doi_loai_phong_hoac_vung", bang="listings", kpi=kpi1_ngan_han,
             dieu_kien="cùng id nhưng room_type hoặc analysis_area khác nhau giữa các mốc",
             ly_do="So sánh theo thời gian sẽ lẫn hai nhóm khác nhau",
             hanh_dong="gắn cờ mọi mốc của listing đó",
             mask=(lst.groupby("id")["room_type"].transform("nunique") > 1)
                  | (lst.groupby("id")["analysis_area"].transform("nunique") > 1)),
        dict(ma="C08", ten="so_listing_chu_nha_khong_hop_le", bang="listings", kpi=kpi5_tap_trung_chu_nha,
             dieu_kien="calculated_host_listings_count trống hoặc < 1",
             ly_do="KPI tập trung chủ nhà dùng cột này ở cả 4 mốc (các cột host_* khác trống ở 2 mốc 2026)",
             hanh_dong="gắn cờ",
             mask=~(lst["calculated_host_listings_count"] >= 1)),
    ]


def ngoai_8_vung(lst, vung):
    """True nếu toạ độ không nằm trong hình chữ nhật nào của config qa.areas (thiếu config thì không gắn cờ)."""
    if not vung:
        return pd.Series(False, index=lst.index)
    trong = pd.Series(False, index=lst.index)
    for lon0, lat0, lon1, lat1 in vung.values():
        trong |= lst["longitude"].between(lon0, lon1) & lst["latitude"].between(lat0, lat1)
    return ~trong


def luat_reviews(rev, lst_ids, cfg):
    txt = rev["comments"].astype("string")
    min_ky_tu = cfg.get("qa", {}).get("comment_min_chars", 10)
    # cùng một review được Inside Airbnb đưa lại ở mỗi mốc -> gắn cờ các bản cũ, KHÔNG loại
    rev_sx = rev.sort_values("snapshot")
    lap = rev_sx.duplicated("id", keep="last").reindex(rev.index)
    co_html = txt.str.contains(r"<br\s*/?>|&[a-z]+;", regex=True).fillna(False)
    return [
        dict(ma="R01", ten="trung_review_id_trong_moc", bang="reviews", kpi=kpi7_so_review_mau_llm,
             dieu_kien="cùng id review xuất hiện nhiều lần trong một mốc",
             ly_do="Review lặp bị đếm hai lần và gửi LLM hai lần",
             hanh_dong="loại, giữ dòng đầu tiên", mask=rev.duplicated(["snapshot", "id"])),
        dict(ma="R02", ten="review_lap_giua_moc", bang="reviews", kpi=None,
             dieu_kien="cùng id review có ở nhiều mốc (không phải bản mới nhất)",
             ly_do="Mỗi mốc chứa toàn bộ review tới ngày chụp nên review cũ lặp lại ở mọi mốc; "
                   "khi gộp nhiều mốc phải lọc qa_R02 == False để không đếm trùng",
             hanh_dong="gắn cờ; không loại vì mỗi mốc cần đủ review có date ≤ ngày mốc",
             mask=lap & ~rev.duplicated(["snapshot", "id"])),
        dict(ma="R03", ten="binh_luan_rong_hoac_qua_ngan", bang="reviews", kpi=kpi7_so_review_mau_llm,
             dieu_kien=f"comments trống hoặc ngắn hơn {min_ky_tu} ký tự (config qa.comment_min_chars)",
             ly_do="Không đủ nội dung để phân tích cảm xúc",
             hanh_dong="gắn cờ; không gửi LLM",
             mask=txt.isna() | (txt.str.strip().str.len() < min_ky_tu).fillna(True)),
        dict(ma="R04", ten="binh_luan_co_the_html", bang="reviews", kpi=kpi7_so_review_mau_llm,
             dieu_kien="comments chứa '<br/>' hoặc ký tự HTML như '&amp;'",
             ly_do="Thẻ HTML là rác với LLM và baseline, làm tốn token",
             hanh_dong="sửa: thay '<br/>' bằng khoảng trắng ở cột comments_clean",
             mask=co_html,
             sua=("comments_clean",
                  txt.str.replace(r"<br\s*/?>", " ", regex=True).str.replace("&amp;", "&")
                  .str.replace("&quot;", '"').str.replace(r"\s+", " ", regex=True).str.strip(), "comments")),
        dict(ma="R05", ten="ngay_review_khong_hop_le", bang="reviews", kpi=kpi7_so_review_mau_llm,
             dieu_kien="date không đọc được hoặc sau ngày chụp của mốc",
             ly_do="Review không thể viết sau ngày chụp dữ liệu",
             hanh_dong="gắn cờ", mask=rev["date"].isna() | (rev["date"] > rev["snapshot_date"])),
        dict(ma="R06", ten="review_ngoai_mau_listing", bang="reviews", kpi=kpi7_so_review_mau_llm,
             dieu_kien="listing_id của review không có trong listing_ids.csv",
             ly_do="Review không gắn được với listing nào của nhóm",
             hanh_dong="gắn cờ", mask=~rev["listing_id"].isin(lst_ids)),
    ]


def luat_calendar(cal):
    so_ngay = cal.groupby(["snapshot", "listing_id"])["date"].transform("size")
    return [
        dict(ma="K01", ten="trung_ngay_lich", bang="calendar", kpi=kpi3_ngay_kin_90,
             dieu_kien="cùng listing_id và date xuất hiện nhiều lần trong một mốc",
             ly_do="Ngày lặp làm sai tỉ lệ ngày trống", hanh_dong="loại, giữ dòng đầu tiên",
             mask=cal.duplicated(["snapshot", "listing_id", "date"])),
        dict(ma="K02", ten="dem_toi_da_nho_hon_toi_thieu", bang="calendar", kpi=kpi3_ngay_kin_90,
             dieu_kien="maximum_nights < minimum_nights",
             ly_do="Khoảng số đêm vô lý, không đặt được phòng ngày đó",
             hanh_dong="gắn cờ", mask=cal["maximum_nights"] < cal["minimum_nights"]),
        dict(ma="K03", ten="available_la", bang="calendar", kpi=kpi3_ngay_kin_90,
             dieu_kien="available khác 't'/'f' hoặc date không đọc được",
             ly_do="Không biết ngày đó trống hay không",
             hanh_dong="sửa: đổi t/f sang True/False; giá trị lạ thì gắn cờ",
             mask=cal["available"].isna() | cal["date"].isna()),
        dict(ma="K04", ten="lich_khong_du_365_ngay", bang="calendar", kpi=kpi3_ngay_kin_90,
             dieu_kien="một listing trong một mốc không có đúng 365 dòng lịch",
             ly_do="Lịch thiếu ngày làm tỉ lệ trống không so sánh được giữa listing",
             hanh_dong="gắn cờ", mask=so_ngay != 365),
    ]


# ---------- Áp luật và đo ảnh hưởng ----------
def ap_luat(df, luat):
    """Gắn cột qa_<mã> cho mọi luật, thực hiện các hành động 'sửa', rồi loại các dòng của luật 'loại'."""
    dong_bao_cao, bo = [], pd.Series(False, index=df.index)
    for r in luat:
        m = r["mask"].reindex(df.index).fillna(False).astype(bool)
        df["qa_" + r["ma"]] = m
        if "sua" in r:
            cot, gia_tri, cot_goc = r["sua"]
            df[cot] = gia_tri
        loai = r["hanh_dong"].startswith("loại")
        if loai:
            bo |= m
        for snap, g in df.groupby("snapshot"):
            mg = m.loc[g.index]
            if r["kpi"] is None:  # luật không ảnh hưởng KPI nào của nhóm
                truoc = sau = np.nan
            elif "sua" in r:      # luật "sửa": KPI sau = tính lại trên giá trị đã sửa
                truoc, sau = r["kpi"](g), r["kpi"](g.assign(**{cot_goc: g[cot]}))
            else:                 # luật gắn cờ / loại: KPI sau = khi bỏ các dòng vi phạm
                truoc, sau = r["kpi"](g), r["kpi"](g[~mg])
            dong_bao_cao.append({
                "ma_luat": r["ma"], "nhom_loi": NHOM_LOI[r["ma"]], "ten_luat": r["ten"],
                "bang": r["bang"], "snapshot": snap,
                "dieu_kien": r["dieu_kien"], "ly_do": r["ly_do"], "hanh_dong": r["hanh_dong"],
                "so_dong_truoc": len(g), "so_dong_vi_pham": int(mg.sum()),
                "ty_le_vi_pham": round(mg.mean(), 4),
                "so_dong_sau": len(g) - int(mg.sum()) if loai else len(g),
                "kpi": TEN_KPI[r["kpi"]] if r["kpi"] else "không ảnh hưởng KPI",
                "kpi_truoc": None if pd.isna(truoc) else round(float(truoc), 4),
                "kpi_sau": None if pd.isna(sau) else round(float(sau), 4),
            })
    df = df[~bo].copy()
    return df, dong_bao_cao


def cot_rong_ca_moc(lst, cot_goc):
    """Cột trống 100% ở một mốc (Inside Airbnb ngừng công bố) -> ghi vào báo cáo, không phải lỗi dòng."""
    rows = []
    for snap, g in lst.groupby("snapshot"):
        rong = [c for c in cot_goc if g[c].isna().all()]
        rows.append({"ma_luat": "M04", "nhom_loi": NHOM_LOI["M04"], "ten_luat": "cot_trong_toan_bo_moc", "bang": "listings", "snapshot": snap,
                     "dieu_kien": "cột không có giá trị nào trong cả mốc",
                     "ly_do": "Nguồn ngừng công bố cột này ở mốc đó; không so sánh cột này theo thời gian",
                     "hanh_dong": "ghi nhận; KPI không dùng các cột này ở mốc đó",
                     "so_dong_truoc": len(g), "so_dong_vi_pham": len(rong), "ty_le_vi_pham": None,
                     "so_dong_sau": len(g), "kpi": "gián tiếp KPI 5, KPI 6 (chọn cột / mốc dùng)",
                     "kpi_truoc": None, "kpi_sau": None,
                     "ghi_chu": "; ".join(rong)})
    return rows


def run(cfg):
    lst, rev, cal = doc_ba_bang(cfg)
    cot_goc = list(lst.columns)
    print(f"Đọc: {len(lst)} dòng listings, {len(rev)} reviews, {len(cal)} calendar ({len(cfg['snapshots'])} mốc)")
    lst, rev, cal = ep_kieu(lst, rev, cal)

    ids = pd.read_csv(cfg["ids"]["listings"], dtype=str)
    area_hop_le = set(ids["analysis_area"].dropna())

    # số ngày available trong 90 ngày kể từ ngày chụp, theo calendar
    trong90 = cal[(cal["date"] >= pd.to_datetime(cal["snapshot"]))
                  & (cal["date"] < pd.to_datetime(cal["snapshot"]) + pd.Timedelta(days=90))]
    lich90 = trong90.groupby(["snapshot", "listing_id"])["available"].sum().to_dict()
    kin = (trong90["available"] == False).groupby([trong90["snapshot"], trong90["listing_id"]])  # noqa: E712
    LICH90.clear()
    LICH90.update({k: (int(v.sum()), int(v.size)) for k, v in kin})
    rev_ids = pd.read_csv(cfg["ids"]["reviews"], dtype=str)
    cot_mau = next((c for c in rev_ids.columns if "llm" in c.lower()), None)
    MAU_LLM.clear()
    if cot_mau:
        MAU_LLM.update(rev_ids.loc[rev_ids[cot_mau].notna() & rev_ids[cot_mau].str.strip().ne(""), "id"])

    lst, bc1 = ap_luat(lst, luat_listings(lst, cfg, area_hop_le, lich90))
    rev, bc2 = ap_luat(rev, luat_reviews(rev, set(ids["id"]), cfg))
    cal, bc3 = ap_luat(cal, luat_calendar(cal))
    bc4 = cot_rong_ca_moc(lst, cot_goc)

    # Cột tiện cho KPI: giá dùng được = giá không dính luật giá nào
    lst["price_ok"] = lst["price_num"].where(~(lst["qa_M01"] | lst["qa_O01"] | lst["qa_O02"] | lst["qa_T01"]))
    ln = lst["license_norm"].fillna("").astype(str)
    lst["license_status"] = np.select(
        [ln.eq("").to_numpy(), ln.eq("Exempt").to_numpy(),
         (ln.str.match(LICENSE_OK) & ln.ne("Exempt")).to_numpy()],
        ["khong_co", "mien_tru", "da_dang_ky"], default="khac")
    lst["qa_co_canh_bao"] = lst.filter(like="qa_").any(axis=1)
    if "comments_clean" in rev:
        rev["comments_clean"] = rev["comments_clean"].fillna(rev["comments"])

    out = Path(cfg["paths"].get("qa", "data/processed/qa"))
    out.mkdir(parents=True, exist_ok=True)
    bo_cot_tho = lambda df: df.drop(columns=[c for c in df.columns if c.endswith("_raw") or c == "snapshot_date"])
    bo_cot_tho(lst).to_csv(out / "listings.csv.gz", index=False)
    bo_cot_tho(rev).to_csv(out / "reviews.csv.gz", index=False)
    bo_cot_tho(cal).to_csv(out / "calendar.csv.gz", index=False)

    bao_cao = pd.DataFrame(bc1 + bc2 + bc3 + bc4)
    path = Path(cfg["paths"]["reports"]) / "qa_report.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    bao_cao.to_csv(path, index=False, encoding="utf-8-sig")  # utf-8-sig để Excel đọc đúng tiếng Việt

    tom_tat = bao_cao.groupby(["ma_luat", "ten_luat"])["so_dong_vi_pham"].sum()
    print(tom_tat[tom_tat > 0].to_string())
    print(f"Sau QA: {len(lst)} listings, {len(rev)} reviews, {len(cal)} calendar -> {out}")
    print(f"Báo cáo: {path} ({len(bao_cao)} dòng)")


if __name__ == "__main__":
    # chạy riêng bước QA: python -m src.qa --config configs/new-york-city.yaml
    import argparse
    import yaml
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/new-york-city.yaml")
    cfg = yaml.safe_load(open(ap.parse_args().config, encoding="utf-8"))
    cfg["snapshots"] = [str(x) for x in cfg["snapshots"]]
    run(cfg)
