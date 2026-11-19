"""Bước 1 của pipeline: tải dữ liệu Inside Airbnb, kiểm tra toàn vẹn, lọc theo ID của nhóm.

Với mỗi mốc trong config:
  1. Tải listings / calendar / reviews (.csv.gz) vào data/raw/<mốc>/ — tệp đã có thì bỏ qua.
  2. Kiểm tra tệp đọc được và có đủ cột khoá.
  3. Lọc giữ đúng listing và review trong danh sách ID của nhóm (đọc theo khối để không tràn RAM).
     Ghi ra data/processed/filtered/<mốc>/{listings,calendar,reviews}.csv.gz
  4. Tự kiểm tra số dòng so với số mong đợi trong config, ghi reports/data_check.csv.
"""
import shutil
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

BASE_URL = "https://data.insideairbnb.com"
CHUNK = 200_000  # số dòng đọc mỗi lần; giảm nếu máy ít RAM

# tên tệp -> (cột khoá phải có, kiểu dữ liệu ép khi đọc)
FILES = {
    "listings": ("listings.csv.gz", ["id", "room_type", "price", "minimum_nights", "number_of_reviews"],
                 {"id": str, "host_id": str}),
    "calendar": ("calendar.csv.gz", ["listing_id", "date", "available"],
                 {"listing_id": str}),
    "reviews": ("reviews.csv.gz", ["id", "listing_id", "date", "comments"],
                {"id": str, "listing_id": str}),
}
# calendar rất lớn: chỉ giữ các cột cần dùng
CALENDAR_COLS = {"listing_id", "date", "available", "price", "minimum_nights", "maximum_nights"}


# ---------- 1. Tải ----------
def tai_tep(url, dest):
    """Tải về tệp tạm .part rồi mới đổi tên, để tải dở không bị nhầm là tệp hoàn chỉnh."""
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    print(f"  tải {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (UET DSE2049 student project)"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
            shutil.copyfileobj(resp, f, length=1 << 20)
    except urllib.error.HTTPError as e:
        tmp.unlink(missing_ok=True)
        if e.code in (403, 404):
            raise RuntimeError(
                f"Inside Airbnb từ chối tải {url} (HTTP {e.code}). Trang chỉ công khai khoảng 12 tháng dữ liệu "
                "gần nhất; mốc cũ hơn chuyển sang dạng lưu trữ, phải xin cấp. Cách xử lý: giữ nguyên dữ liệu đã lọc "
                f"đã commit trong {dest.parent.as_posix().replace('raw', 'processed/filtered')}/ "
                "(pipeline tự dùng lại), hoặc chép data/raw/ từ máy đã tải trước đó."
            ) from e
        raise
    tmp.replace(dest)


# ---------- 2. Kiểm tra toàn vẹn ----------
def kiem_tra_tep(path, key_cols):
    if not path.exists() or path.stat().st_size == 0:
        raise FileNotFoundError(f"Thiếu tệp hoặc tệp rỗng: {path}")
    header = pd.read_csv(path, nrows=5)  # đọc được = gzip và CSV hợp lệ ở phần đầu
    thieu = [c for c in key_cols if c not in header.columns]
    if thieu:
        raise ValueError(f"{path} thiếu cột khoá: {thieu}")


# ---------- 3. Lọc ----------
def doc_va_loc(path, key, keep, dtype, usecols=None):
    """Đọc từng khối CHUNK dòng, chỉ giữ dòng có cột key nằm trong tập keep."""
    parts = []
    for chunk in pd.read_csv(path, dtype=dtype, usecols=usecols, chunksize=CHUNK, low_memory=False):
        parts.append(chunk[chunk[key].isin(keep)])
    return pd.concat(parts, ignore_index=True)


def doc_danh_sach_id(cfg):
    lst_ids = pd.read_csv(cfg["ids"]["listings"], dtype=str)
    rev_ids = pd.read_csv(cfg["ids"]["reviews"], dtype=str)
    for df, ten in ((lst_ids, "listing_ids"), (rev_ids, "review_ids")):
        if "id" not in df.columns:
            raise ValueError(f"{ten}.csv phải có cột 'id' — chạy lại scripts/xuat_id.py")
        df["id"] = df["id"].str.strip()
    return lst_ids, rev_ids


def loc_mot_moc(snap, cfg, lst_ids, rev_ids):
    raw = Path(cfg["paths"]["raw"]) / snap
    out = Path(cfg["paths"]["filtered"]) / snap
    out.mkdir(parents=True, exist_ok=True)
    keep_listing, keep_review = set(lst_ids["id"]), set(rev_ids["id"])

    _, _, dt = FILES["listings"]
    lst = doc_va_loc(raw / "listings.csv.gz", "id", keep_listing, dt)
    lst = lst.merge(lst_ids[["id", "analysis_area"]], on="id", how="left")

    _, _, dt = FILES["calendar"]
    cal = doc_va_loc(raw / "calendar.csv.gz", "listing_id", keep_listing, dt,
                     usecols=lambda c: c in CALENDAR_COLS)

    _, _, dt = FILES["reviews"]
    rev = doc_va_loc(raw / "reviews.csv.gz", "id", keep_review, dt)

    for df in (lst, cal, rev):
        df.insert(0, "snapshot", snap)
    lst.to_csv(out / "listings.csv.gz", index=False)
    cal.to_csv(out / "calendar.csv.gz", index=False)
    rev.to_csv(out / "reviews.csv.gz", index=False)
    return lst, cal, rev


# ---------- 4. Tự kiểm tra ----------
def tu_kiem_tra(snap, lst, cal, rev, n_listing, n_review, cfg):
    sc = cfg.get("self_check", {})
    rows = [
        ("so_listing", len(lst), n_listing),
        ("so_listing_thieu_vung", int(lst["analysis_area"].isna().sum()), 0),
        ("so_dong_calendar", len(cal), n_listing * sc.get("calendar_days", 365)),
        ("so_review", rev["id"].nunique(), n_review),
    ]
    for room, want in sc.get("room_types", {}).items():
        rows.append((f"room_type={room}", int((lst["room_type"] == room).sum()), want))
    if snap in sc.get("zero_reviews", {}):
        rows.append(("number_of_reviews=0", int((lst["number_of_reviews"] == 0).sum()),
                     sc["zero_reviews"][snap]))
    if snap in sc.get("missing_price", {}):
        rows.append(("thieu_price", int(lst["price"].isna().sum()), sc["missing_price"][snap]))

    out = [{"snapshot": snap, "check": c, "value": v, "expected": e, "ok": v == e} for c, v, e in rows]

    if "area_range" in sc:
        lo, hi = sc["area_range"]
        per_area = lst.groupby("analysis_area").size()
        out.append({"snapshot": snap, "check": "listing_moi_vung", "value": f"{per_area.min()}-{per_area.max()}",
                    "expected": f"{lo}-{hi}", "ok": bool(per_area.between(lo, hi).all())})

    for r in out:
        print(f"  [{'OK ' if r['ok'] else 'LỆCH'}] {r['check']}: {r['value']} (mong đợi {r['expected']})")
    return out


# ---------- Hàm chính, gọi từ run_pipeline.py ----------
def run(cfg):
    lst_ids, rev_ids = doc_danh_sach_id(cfg)
    print(f"Danh sách ID: {len(lst_ids)} listing, {len(rev_ids)} review")
    url_goc = f"{BASE_URL}/{cfg['data_root']}"
    ket_qua = []

    for snap in cfg["snapshots"]:
        print(f"\n== Mốc {snap} ==")
        out = Path(cfg["paths"]["filtered"]) / snap
        da_loc = all((out / f"{t}.csv.gz").exists() for t in ("listings", "calendar", "reviews"))
        if da_loc and not cfg.get("force"):
            # Đã lọc từ lần chạy trước: đọc lại tệp nhỏ, bỏ qua tải và lọc (thêm --force để làm lại)
            print("  đã có dữ liệu lọc -> dùng lại")
            lst = pd.read_csv(out / "listings.csv.gz", dtype=FILES["listings"][2], low_memory=False)
            cal = pd.read_csv(out / "calendar.csv.gz", dtype=FILES["calendar"][2])
            rev = pd.read_csv(out / "reviews.csv.gz", dtype=FILES["reviews"][2])
        else:
            raw = Path(cfg["paths"]["raw"]) / snap
            for name, (fname, key_cols, _) in FILES.items():
                tai_tep(f"{url_goc}/{snap}/data/{fname}", raw / fname)
                kiem_tra_tep(raw / fname, key_cols)
            lst, cal, rev = loc_mot_moc(snap, cfg, lst_ids, rev_ids)
        ket_qua += tu_kiem_tra(snap, lst, cal, rev, len(lst_ids), len(rev_ids), cfg)

    report = Path(cfg["paths"]["reports"]) / "data_check.csv"
    report.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ket_qua).to_csv(report, index=False)
    so_lech = sum(not r["ok"] for r in ket_qua)
    print(f"\nTự kiểm tra: {len(ket_qua) - so_lech} OK, {so_lech} lệch -> {report}")