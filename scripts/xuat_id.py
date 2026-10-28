"""Chạy MỘT LẦN: tách danh sách ID của nhóm từ tệp phân công của giảng viên.

Đầu vào: assign_listing.csv và assign_review.csv (xuất từ Google Sheet, chứa ID của mọi nhóm).
Đầu ra:  data/samples/listing_ids.csv  (id, analysis_area)
         data/samples/review_ids.csv   (id + các cột đánh dấu mẫu LLM / nhãn tay)
Hai tệp đầu ra nhỏ, được commit; pipeline chỉ đọc hai tệp này.

Cách chạy (ở thư mục gốc repo):
  python scripts/xuat_id.py --config configs/new-york-city.yaml \
      --listing assign_listing.csv --review assign_review.csv
"""
import argparse
from pathlib import Path

import pandas as pd
import yaml

COT_NHOM = "Mã dữ liệu"


def doc(path):
    # dtype=str: ID Airbnb dài tới 19 chữ số, đọc thành số sẽ bị làm tròn
    df = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    return df


def loc_nhom(df, ma, ten_tep):
    if COT_NHOM not in df.columns:
        raise ValueError(f"{ten_tep} không có cột '{COT_NHOM}'. Các cột: {list(df.columns)}")
    out = df[df[COT_NHOM].str.strip() == ma].drop(columns=["Lớp", "Nhóm", COT_NHOM], errors="ignore")
    if out.empty:
        raise ValueError(f"Không tìm thấy dòng nào của {ma} trong {ten_tep}")
    return out


def cot_id(df, ung_vien, ten_tep):
    for c in ung_vien:
        if c in df.columns:
            return c
    raise ValueError(f"Không thấy cột ID trong {ten_tep}. Các cột: {list(df.columns)}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--listing", default="assign_listing.csv")
    p.add_argument("--review", default="assign_review.csv")
    args = p.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    ma = cfg["ma_du_lieu"]

    lst = loc_nhom(doc(args.listing), ma, args.listing)
    lst = lst.rename(columns={cot_id(lst, ["listing_id", "id"], args.listing): "id"})
    lst["id"] = lst["id"].str.strip()

    rev = loc_nhom(doc(args.review), ma, args.review)
    rev = rev.rename(columns={cot_id(rev, ["review_id", "id"], args.review): "id"})
    rev["id"] = rev["id"].str.strip()

    for df, ten in ((lst, "listing"), (rev, "review")):
        so_trung = df["id"].duplicated().sum()
        if so_trung:
            print(f"CẢNH BÁO: {so_trung} ID {ten} bị trùng")

    Path(cfg["ids"]["listings"]).parent.mkdir(parents=True, exist_ok=True)
    lst[["id", "analysis_area"]].to_csv(cfg["ids"]["listings"], index=False)
    rev.to_csv(cfg["ids"]["reviews"], index=False)

    print(f"{ma}: {len(lst)} listing (mong đợi 1000), {len(rev)} review (mong đợi 5000)")
    print("Số listing mỗi vùng:", lst["analysis_area"].value_counts().sort_index().to_dict())
    print("Các cột của review_ids.csv:", list(rev.columns))
    for c in rev.columns:
        if c != "id" and rev[c].nunique() <= 5:
            print(f"  {c}: {rev[c].value_counts(dropna=False).to_dict()}")


if __name__ == "__main__":
    main()
