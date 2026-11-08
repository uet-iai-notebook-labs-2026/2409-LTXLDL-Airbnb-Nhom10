"""
kpi.py - Tính các KPI của nhóm New York City (Inside Airbnb).

KPI 1-6: không dùng LLM, tính trên listings + calendar đã làm sạch (bước QA).
KPI 7:   dùng kết quả LLM (llm_cache.jsonl). Nếu chưa có cache thì bỏ qua và ghi rõ.

Chạy:  python src/kpi.py --config configs/nyc.yaml
Đầu ra: data/processed/kpi_all.csv
"""
import argparse
import json
import os
import sys

import pandas as pd

try:
    import yaml
except ImportError:  # vẫn chạy được với cấu hình mặc định
    yaml = None

SNAPSHOTS = ["2025-09-01", "2025-12-04", "2026-03-16", "2026-06-14"]
SHORT_TERM_NIGHTS = 30
WINDOW_DAYS = 90
ACTIVE_WINDOW = 365  # 12 tháng cho KPI 4 (dùng cột number_of_reviews_ltm)

DEFAULT_CFG = {
    "paths": {
        "listings": "data/processed/listings_{snap}.csv.gz",
        "calendar": "data/processed/calendar_{snap}.csv.gz",
        "listing_ids": "listing_ids.csv",
        "review_ids": "data/samples/review_ids.csv",
        "llm_cache": "data/processed/llm_cache.jsonl",
        "output": "data/processed/kpi_all.csv",
    },
    "price_iqr_k": 3,
    "llm": {
        "sample_flag_col": "Mẫu LLM",
        "sample_flag_val": "x",
        "neg_aspect_col": "aspects_neg",
        "noise_aspect": "do_on",
        "safety_aspect": "an_toan",
    },
    "price_snapshot": "2026-06-14",
}


def load_cfg(path):
    cfg = json.loads(json.dumps(DEFAULT_CFG))  # bản sao sâu
    if path and os.path.exists(path):
        if yaml is None:
            sys.exit("Cần cài pyyaml để đọc config: pip install pyyaml")
        with open(path, encoding="utf-8") as f:
            user = yaml.safe_load(f) or {}
        for k, v in user.items():
            if isinstance(v, dict) and k in cfg:
                cfg[k].update(v)
            else:
                cfg[k] = v
    else:
        print(f"[cảnh báo] không thấy config {path}, dùng giá trị mặc định")
    return cfg


def to_number(series):
    """'$1,234.00' -> 1234.0 ; giá trị không đọc được -> NaN."""
    return pd.to_numeric(
        series.astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce"
    )


def read_listings(path_tpl, snap):
    return pd.read_csv(path_tpl.format(snap=snap), dtype={"id": str, "listing_id": str},
                       low_memory=False)


def kpi_1(df, snap):
    """Tỉ lệ nguyên căn (Entire home/apt) có minimum_nights < 30."""
    rows = []
    ent = df[df["room_type"] == "Entire home/apt"].copy()
    ent["mn"] = pd.to_numeric(ent["minimum_nights"], errors="coerce")
    n_missing = int(ent["mn"].isna().sum())
    ent = ent.dropna(subset=["mn"])  # loại trống khỏi cả tử số và mẫu số
    for area, g in ent.groupby("analysis_area"):
        val = 100 * (g["mn"] < SHORT_TERM_NIGHTS).mean()
        rows.append(dict(kpi="KPI1_ty_le_ngan_han", snapshot=snap, area=area,
                         value=round(val, 2), unit="%", n=len(g), n_loai=n_missing))
    val = 100 * (ent["mn"] < SHORT_TERM_NIGHTS).mean()
    rows.append(dict(kpi="KPI1_ty_le_ngan_han", snapshot=snap, area="ALL",
                     value=round(val, 2), unit="%", n=len(ent), n_loai=n_missing))
    return rows


def kpi_2(df, snap):
    """Cơ cấu license trong các listing có minimum_nights < 30 (mọi loại phòng)."""
    rows = []
    short = df.copy()
    short["mn"] = pd.to_numeric(short["minimum_nights"], errors="coerce")
    short = short[short["mn"] < SHORT_TERM_NIGHTS]
    lic = short["license"].fillna("").astype(str).str.strip()

    def bucket(s):
        if s == "":
            return "trong"
        if s.upper().startswith("OSE-STRREG"):
            return "OSE"
        if s.lower() == "exempt":
            return "exempt"
        return "khac"

    short["nhom"] = lic.map(bucket)
    for area, g in list(short.groupby("analysis_area")) + [("ALL", short)]:
        n = len(g)
        for nhom in ["OSE", "exempt", "trong", "khac"]:
            k = int((g["nhom"] == nhom).sum())
            rows.append(dict(kpi=f"KPI2_{nhom}", snapshot=snap, area=area,
                             value=round(100 * k / n, 2) if n else None,
                             unit="%", n=n, n_loai=0))
    return rows


def kpi_4(df, snap):
    """Tỉ lệ listing có review trong 12 tháng (proxy): number_of_reviews_ltm > 0."""
    rows = []
    x = df.copy()
    x["ltm"] = pd.to_numeric(x["number_of_reviews_ltm"], errors="coerce").fillna(0)
    for area, g in list(x.groupby("analysis_area")) + [("ALL", x)]:
        rows.append(dict(kpi="KPI4_co_review_12t", snapshot=snap, area=area,
                         value=round(100 * (g["ltm"] > 0).mean(), 2), unit="%",
                         n=len(g), n_loai=0))
    return rows


def kpi_5(df, snap):
    """Tỉ lệ listing thuộc chủ có >= 2 listing (theo calculated_host_listings_count)."""
    rows = []
    x = df.copy()
    x["cnt"] = pd.to_numeric(x["calculated_host_listings_count"], errors="coerce")
    for area, g in list(x.groupby("analysis_area")) + [("ALL", x)]:
        rows.append(dict(kpi="KPI5_chu_co_>=2_listing", snapshot=snap, area=area,
                         value=round(100 * (g["cnt"] >= 2).mean(), 2), unit="%",
                         n=len(g), n_loai=int(g["cnt"].isna().sum())))
    return rows


def kpi_6(df, snap, k):
    """Giá trung vị một đêm (USD), loại thiếu giá và ngoại lai Q3 + k*IQR."""
    rows = []
    x = df.copy()
    x["price_num"] = to_number(x["price"])
    n_missing = int(x["price_num"].isna().sum())
    p = x.dropna(subset=["price_num"])
    q1, q3 = p["price_num"].quantile(0.25), p["price_num"].quantile(0.75)
    fence = q3 + k * (q3 - q1)
    n_out = int((p["price_num"] > fence).sum())
    kept = p[p["price_num"] <= fence]
    print(f"  KPI6 {snap}: thiếu {n_missing}, ngoại lai {n_out}, ngưỡng {fence:.2f} USD")
    for area, g in list(kept.groupby("analysis_area")) + [("ALL", kept)]:
        rows.append(dict(kpi="KPI6_gia_trung_vi", snapshot=snap, area=area,
                         value=round(float(g["price_num"].median()), 2), unit="USD",
                         n=len(g), n_loai=n_missing + n_out))
    return rows


def kpi_3(cal_path_tpl, df, snap):
    """Tỉ lệ ngày kín trong 90 ngày từ mốc (calendar) + đối chiếu availability_90."""
    rows = []
    cal = pd.read_csv(cal_path_tpl.format(snap=snap), dtype={"listing_id": str},
                      usecols=["listing_id", "date", "available"], low_memory=False)
    cal = cal[cal["listing_id"].isin(df["id"])]  # chỉ giữ 1.000 listing mẫu
    cal["date"] = pd.to_datetime(cal["date"])
    start = pd.Timestamp(snap)
    end = start + pd.Timedelta(days=WINDOW_DAYS - 1)
    win = cal[(cal["date"] >= start) & (cal["date"] <= end)].copy()
    win["kin"] = (win["available"] == "f").astype(int)
    per = win.groupby("listing_id")["kin"].agg(["sum", "count"])
    per["ty_le"] = 100 * per["sum"] / WINDOW_DAYS  # chia cho 90 ngày
    # Gán vùng
    areas = df.set_index("id")["analysis_area"]
    per["area"] = per.index.map(areas)
    for area, g in list(per.dropna(subset=["area"]).groupby("area")) + [("ALL", per)]:
        rows.append(dict(kpi="KPI3_ngay_kin_90t", snapshot=snap, area=area,
                         value=round(g["ty_le"].mean(), 2), unit="%",
                         n=len(g), n_loai=0))
    # đối chiếu với availability_90
    a90 = df.copy()
    a90["av"] = pd.to_numeric(a90["availability_90"], errors="coerce")
    alt = round(100 * (1 - a90["av"].mean() / WINDOW_DAYS), 2)
    main = round(per["ty_le"].mean(), 2)
    print(f"  KPI3 {snap}: calendar={main} | availability_90={alt} | chênh={main - alt:+.2f}")
    return rows


def kpi_7(cfg, llm_path, review_ids_path, listing_ids_path):
    """Tỉ lệ review chê về độ ồn hoặc an toàn, trên mẫu LLM theo vùng."""
    if not os.path.exists(llm_path):
        print("[bỏ qua] KPI7: chưa có llm_cache.jsonl (chưa chạy llm.py)")
        return []
    lc = cfg["llm"]
    rid = pd.read_csv(review_ids_path, dtype=str, encoding="utf-8-sig")
    sample = rid[rid[lc["sample_flag_col"]].fillna("").str.strip() == lc["sample_flag_val"]]
    areas = pd.read_csv(listing_ids_path, dtype=str, encoding="utf-8-sig") \
        .set_index("id")["analysis_area"]
    sample = sample.assign(area=sample["listing_id"].map(areas))

    recs = []
    with open(llm_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            recs.append(dict(id=str(o.get("review_id", o.get("id"))),
                             neg=o.get(lc["neg_aspect_col"], []) or []))
    llm = pd.DataFrame(recs)
    if llm.empty:
        print("[bỏ qua] KPI7: llm_cache.jsonl rỗng")
        return []
    merged = sample.merge(llm, on="id", how="left")
    merged["neg"] = merged["neg"].apply(lambda v: v if isinstance(v, list) else [])
    missing = int(merged["neg"].apply(len).eq(0).sum())  # chưa có nhãn hoặc không có khía cạnh chê
    flag = merged["neg"].apply(lambda v: any(a in v for a in [lc["noise_aspect"], lc["safety_aspect"]]))
    merged["hit"] = flag

    rows = []
    for area, g in list(merged.groupby("area")) + [("ALL", merged)]:
        rows.append(dict(kpi="KPI7_do_on_an_toan_LLM", snapshot="2026-06-14", area=area,
                         value=round(100 * g["hit"].mean(), 2), unit="%",
                         n=len(g), n_loai=0))
    print(f"  KPI7: mẫu {len(merged)} review, {missing} review chưa có nhãn LLM")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/nyc.yaml")
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    P = cfg["paths"]
    k = float(cfg["price_iqr_k"])

    all_rows = []
    for snap in SNAPSHOTS:
        print(f"== Mốc {snap}")
        df = read_listings(P["listings"], snap)
        df["id"] = df["id"].astype(str)
        # Vùng lấy từ listing_ids.csv (nguồn chuẩn); chỉ giữ 1.000 listing mẫu
        ids = pd.read_csv(P["listing_ids"], dtype=str, encoding="utf-8-sig")[["id", "analysis_area"]]
        df = df.drop(columns=["analysis_area"], errors="ignore")
        df = df.merge(ids, on="id", how="inner")
        all_rows += kpi_1(df, snap)
        all_rows += kpi_2(df, snap)
        all_rows += kpi_4(df, snap)
        all_rows += kpi_5(df, snap)
        if os.path.exists(P["calendar"].format(snap=snap)):
            all_rows += kpi_3(P["calendar"], df, snap)
        else:
            print(f"  [bỏ qua] KPI3: chưa có calendar {snap}")
        if snap == cfg["price_snapshot"]:
            all_rows += kpi_6(df, snap, k)

    all_rows += kpi_7(cfg, P["llm_cache"], P["review_ids"], P["listing_ids"])

    out = pd.DataFrame(all_rows)
    os.makedirs(os.path.dirname(P["output"]), exist_ok=True)
    out.to_csv(P["output"], index=False, encoding="utf-8-sig")
    print(f"Ghi {len(out)} dòng -> {P['output']}")


if __name__ == "__main__":
    main()