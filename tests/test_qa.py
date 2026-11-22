"""Kiểm tra bước lọc theo ID đọc từng khối (không cần dữ liệu thật)."""
import pandas as pd
import pytest

import src.download as dl


def test_loc_theo_id_qua_nhieu_khoi(tmp_path, monkeypatch):
    monkeypatch.setattr(dl, "CHUNK", 3)             # ép đọc thành nhiều khối nhỏ
    p = tmp_path / "calendar.csv.gz"
    pd.DataFrame({"listing_id": [str(i % 5) for i in range(20)], "date": "2026-06-14"}).to_csv(p, index=False)
    out = dl.doc_va_loc(p, "listing_id", {"1", "3"}, dtype=str)
    assert len(out) == 8                             # mỗi ID xuất hiện 4 lần
    assert set(out["listing_id"]) == {"1", "3"}


def test_kiem_tra_tep_bao_thieu_cot(tmp_path):
    p = tmp_path / "listings.csv.gz"
    pd.DataFrame({"name": ["a"]}).to_csv(p, index=False)
    with pytest.raises(ValueError):
        dl.kiem_tra_tep(p, ["id"])
    with pytest.raises(FileNotFoundError):
        dl.kiem_tra_tep(tmp_path / "khong_co.csv.gz", ["id"])
