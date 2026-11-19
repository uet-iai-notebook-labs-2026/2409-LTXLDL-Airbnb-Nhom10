"""
kpi.py - Tính 7 KPI của nhóm New York City từ dữ liệu ĐÃ QA (data/processed/qa/).

Đầu vào:  data/processed/qa/listings.csv.gz, reviews.csv.gz, calendar.csv.gz (do qa.py tạo)
          data/samples/listing_ids.csv (vùng analysis_area), data/samples/review_ids.csv (mẫu LLM)
          data/processed/llm_cache.jsonl (chỉ cần cho KPI 7; chưa có thì bỏ qua KPI 7)
Đầu ra:   data/processed/kpi_all.csv  (cột: kpi, snapshot, area, value, unit, n, n_loai)

Chạy:     python src/kpi.py --config configs/nyc.yaml

Quy tắc dùng cờ QA:
  - Luật "gắn cờ" (qa_*): dòng vẫn còn trong file QA, KPI tự quyết định có loại hay không.
  - KPI 1 bỏ listing có qa_O03 (số đêm tối thiểu > 365).
  - KPI 6 bỏ listing có qa_M01 (thiếu giá), qa_O01 (ngoài miền giá), qa_O02 (ngoại lai IQR).
  - KPI 7 bỏ review có qa_R03 (quá ngắn / rỗng) và qa_R05 (ngày lỗi), không gửi cho LLM.
"""
import argparse
import json
import os
import sys

import pandas as pd
import yaml

SHORT_NIGHTS = 30
WINDOW_DAYS = 90
NEG_FIELD = "aspects_neg"          # trường LLM trả về (theo bảng định nghĩa)
NOISE, SAFETY = "do_on", "an_toan"  # tên khía cạnh trong config llm.aspects


def bool_col(s):
    """Cột t/f hoặc True/False đã đọc từ CSV -> bool, giá trị lạ -> False."""
    return s.astype(str).str.lower().isin(["true", "t", "1"])


def ngay_mau(df, snap):
    return df[df["snapshot"] == snap]


def kpi_1(lst, snap):
    d = ngay_mau(lst, snap)
    e = d[(d["room_type"] == "Entire home/apt")]
    e = e[e["minimum_nights"].notna() & ~bool_col(e["qa_O03"])]
    rows = []
    for area, g in list(e.groupby("analysis_area")) + [("ALL", e)]:
        v = 100 * (g["minimum_nights"] < SHORT_NIGHTS).mean()
        rows.append(dict(kpi="KPI1_ty_le_ngan_han", snapshot=snap, area=area,
                         value=round(v, 2), unit="%", n=len(g), n_loai=0))
    return rows


def kpi_2(lst, snap):
    d = ngay_mau(lst, snap)
    s = d[d["minimum_nights"] < SHORT_NIGHTS]
    rows = []
    for area, g in list(s.groupby("analysis_area")) + [("ALL", s)]:
        n = len(g)
        for nhom in ["da_dang_ky", "mien_tru", "khong_co", "khac"]:
            k = int((g["license_status"] == nhom).sum())
            rows.append(dict(kpi=f"KPI2_{nhom}", snapshot=snap, area=area,
                             value=round(100 * k / n, 2) if n else None,
                             unit="%", n=n, n_loai=0))
    return rows


def kpi_4(lst, snap):
    d = ngay_mau(lst, snap)
    rows = []
    for area, g in list(d.groupby("analysis_area")) + [("ALL", d)]:
        v = 100 * (g["number_of_reviews_ltm"].fillna(0) > 0).mean()
        rows.append(dict(kpi="KPI4_co_review_12t", snapshot=snap, area=area,
                         value=round(v, 2), unit="%", n=len(g), n_loai=0))
    return rows


def kpi_5(lst, snap):
    d = ngay_mau(lst, snap)
    rows = []
    for area, g in list(d.groupby("analysis_area")) + [("ALL", d)]:
        v = 100 * (g["calculated_host_listings_count"] >= 2).mean()
        rows.append(dict(kpi="KPI5_chu_co_>=2_listing", snapshot=snap, area=area,
                         value=round(v, 2), unit="%", n=len(g),
                         n_loai=int(g["calculated_host_listings_count"].isna().sum())))
    return rows


def kpi_6(lst, snap, k=3.0):
    d = ngay_mau(lst, snap)
    # Ngưỡng ngoại lai Q3 + k*IQR tính trên các listing có giá (k lấy từ config qa.price_iqr_k)
    p = d["price_num"].dropna()
    q1, q3 = p.quantile(0.25), p.quantile(0.75)
    nguong = q3 + k * (q3 - q1)
    n_thieu = int(d["price_num"].isna().sum())
    n_ngoai = int((p > nguong).sum())
    print(f"  KPI6 {snap}: thiếu {n_thieu}, ngoại lai {n_ngoai}, ngưỡng {nguong:.2f} USD")

    ok = d[d["price_num"].notna() & ~bool_col(d["qa_M01"]) & ~bool_col(d["qa_O01"])
           & ~bool_col(d["qa_O02"])]
    loai = len(d) - len(ok)
    rows = []
    for area, g in list(ok.groupby("analysis_area")) + [("ALL", ok)]:
        rows.append(dict(kpi="KPI6_gia_trung_vi", snapshot=snap, area=area,
                         value=round(float(g["price_num"].median()), 2), unit="USD",
                         n=len(g), n_loai=loai))
    return rows


def kpi_3(cal, lst, snap):
    """Tỉ lệ ngày kín trong 90 ngày từ mốc, theo calendar; đối chiếu với availability_90."""
    c = cal[cal["snapshot"] == snap].copy()
    c["date"] = pd.to_datetime(c["date"], errors="coerce")
    moc = pd.Timestamp(snap)
    w = c[(c["date"] >= moc) & (c["date"] < moc + pd.Timedelta(days=WINDOW_DAYS))].copy()
    w["kin"] = ~bool_col(w["available"])            # available = f -> kín
    per = w.groupby("listing_id")["kin"].agg(["sum", "count"])
    # Mẫu số = số ngày thực có trong cửa sổ 90 ngày (mốc đến mốc+89).
    # Mốc 2025-09-01 chỉ có 89 ngày trong calendar nên mẫu số là 89, không cố định 90.
    per = per[per["count"] > 0]
    per["ty_le"] = 100 * per["sum"] / per["count"]
    d = ngay_mau(lst, snap).set_index("id")
    per["area"] = d["analysis_area"].reindex(per.index)
    per = per.dropna(subset=["area"])
    rows = []
    for area, g in list(per.groupby("area")) + [("ALL", per)]:
        rows.append(dict(kpi="KPI3_ngay_kin_90t", snapshot=snap, area=area,
                         value=round(g["ty_le"].mean(), 2), unit="%", n=len(g), n_loai=0))
    alt = 100 * (1 - pd.to_numeric(d["availability_90"], errors="coerce").mean() / WINDOW_DAYS)
    print(f"  KPI3 {snap}: calendar={per['ty_le'].mean():.2f} | "
          f"availability_90={alt:.2f} | chênh={round(per['ty_le'].mean(), 2) - round(alt, 2):+.2f}")
    return rows


def kpi_7(rev, rid, llm_path, lid_area, snap_ref):
    if not os.path.exists(llm_path):
        print("[bỏ qua] KPI7: chưa có llm_cache.jsonl (chưa chạy llm.py)")
        return []
    cache = {}
    with open(llm_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                o = json.loads(line)
                cache[str(o.get("review_id", o.get("id")))] = o.get(NEG_FIELD) or []

    mau = rid[rid["Mẫu LLM"].fillna("").str.strip().eq("x")]["id"].astype(str)
    r = rev[(rev["snapshot"] == snap_ref) & rev["id"].astype(str).isin(set(mau))].copy()
    r["id"] = r["id"].astype(str)
    loai = bool_col(r["qa_R03"]) | bool_col(r["qa_R05"])
    r = r[~loai]
    r["area"] = r["listing_id"].astype(str).map(lid_area)
    co_nhan = r["id"].isin(cache.keys())
    r = r[co_nhan]                                    # chưa có nhãn LLM thì không đưa vào mẫu số
    r["hit"] = r["id"].map(lambda i: any(a in cache[i] for a in [NOISE, SAFETY]))
    rows = []
    for area, g in list(r.groupby("area")) + [("ALL", r)]:
        rows.append(dict(kpi="KPI7_do_on_an_toan_LLM", snapshot=snap_ref, area=area,
                         value=round(100 * g["hit"].mean(), 2), unit="%",
                         n=len(g), n_loai=int(loai.sum())))
    print(f"  KPI7: {len(r)} review có nhãn LLM trong mẫu, {int(loai.sum())} review bị loại bởi R03/R05")
    return rows


def self_check(cfg, lst):
    """So với số mong đợi trong yaml (self_check). Chỉ in cảnh báo, không dừng."""
    sc = cfg.get("self_check", {})
    for snap, mong in sc.get("zero_reviews", {}).items():
        d = lst[lst["snapshot"] == snap]
        tt = int(bool_col(d["qa_M02"]).sum())
        if tt != mong:
            print(f"[cảnh báo] {snap}: review_scores_rating trống = {tt}, mong đợi {mong}")
    for snap, mong in sc.get("missing_price", {}).items():
        d = lst[lst["snapshot"] == snap]
        tt = int(d["price_num"].isna().sum())
        if tt != mong:
            print(f"[cảnh báo] {snap}: thiếu giá = {tt}, mong đợi {mong}")


def run(cfg):
    """Điểm vào chuẩn của pipeline: run_pipeline.py gọi hàm này với cfg đã đọc từ yaml."""
    P = cfg["paths"]
    qa_dir = P.get("qa", "data/processed/qa")
    snaps = cfg["snapshots"]
    k = float(cfg.get("qa", {}).get("price_iqr_k", 3))
    price_snap = str(cfg["snapshots"][-1])  # đề: giá chỉ dùng ở mốc cuối
    llm_path = cfg["llm"]["cache"]

    lst = pd.read_csv(os.path.join(qa_dir, "listings.csv.gz"), dtype={"id": str, "host_id": str},
                      low_memory=False)
    rev = pd.read_csv(os.path.join(qa_dir, "reviews.csv.gz"), dtype={"id": str, "listing_id": str},
                      low_memory=False)
    cal = pd.read_csv(os.path.join(qa_dir, "calendar.csv.gz"), dtype={"listing_id": str},
                      low_memory=False)

    ids = pd.read_csv(cfg["ids"]["listings"], dtype=str, encoding="utf-8-sig")
    lid_area = dict(zip(ids["id"], ids["analysis_area"]))
    lst["analysis_area"] = lst["id"].map(lid_area)
    lst = lst[lst["analysis_area"].notna()]           # chỉ 1.000 listing mẫu, vùng từ listing_ids.csv
    cal = cal[cal["listing_id"].isin(set(lid_area))]
    rid = pd.read_csv(cfg["ids"]["reviews"], dtype=str, encoding="utf-8-sig")

    self_check(cfg, lst)

    rows = []
    for snap in snaps:
        print(f"== Mốc {snap}")
        rows += kpi_1(lst, snap)
        rows += kpi_2(lst, snap)
        rows += kpi_4(lst, snap)
        rows += kpi_5(lst, snap)
        rows += kpi_3(cal, lst, snap)
        if snap == price_snap:
            rows += kpi_6(lst, snap, k)
    rows += kpi_7(rev, rid, llm_path, lid_area, price_snap)

    out = pd.DataFrame(rows)
    path = os.path.join(qa_dir, "..", "kpi_all.csv")
    path = os.path.normpath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"Ghi {len(out)} dòng -> {path}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/new-york-city.yaml")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as f:
        run(yaml.safe_load(f))
