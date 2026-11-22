"""Kiểm tra KPI trên dữ liệu nhỏ tự tạo, biết trước đáp án."""
import pandas as pd
import pytest

from src.kpi import kpi_1, kpi_2, kpi_3, kpi_6

SNAP = "2026-06-14"


def lay(rows, area="ALL", kpi=None):
    return next(r for r in rows if r["area"] == area and (kpi is None or r["kpi"] == kpi))


def test_kpi1_chi_tinh_nguyen_can_va_bo_co_O03():
    lst = pd.DataFrame({
        "snapshot": SNAP,
        "analysis_area": ["A01", "A01", "A01", "A02", "A02"],
        "room_type": ["Entire home/apt", "Entire home/apt", "Private room", "Entire home/apt", "Entire home/apt"],
        "minimum_nights": [2, 30, 1, 5, 400],
        "qa_O03": [False, False, False, False, True],   # 400 đêm: bị loại khỏi KPI 1
    })
    rows = kpi_1(lst, SNAP)
    assert lay(rows, "A01")["value"] == 50.0      # 1/2 nguyên căn dưới 30 đêm
    assert lay(rows, "A02")["value"] == 100.0     # 1/1 sau khi bỏ listing 400 đêm
    assert lay(rows)["n"] == 3


def test_kpi2_co_cau_dang_ky():
    lst = pd.DataFrame({
        "snapshot": SNAP, "analysis_area": "A01",
        "minimum_nights": [1, 2, 3, 4, 30],
        "license_status": ["da_dang_ky", "mien_tru", "mien_tru", "khong_co", "da_dang_ky"],
    })
    rows = kpi_2(lst, SNAP)
    assert lay(rows, kpi="KPI2_mien_tru")["value"] == 50.0    # 2/4 listing dưới 30 đêm
    assert lay(rows, kpi="KPI2_da_dang_ky")["value"] == 25.0
    assert lay(rows, kpi="KPI2_mien_tru")["n"] == 4           # listing 30 đêm không tính


def test_kpi3_mau_so_la_so_ngay_thuc_co():
    """Listing 1 có đủ 90 ngày, kín 45; listing 2 chỉ có 89 ngày, kín 89 -> 50% và 100%."""
    ngay = pd.date_range(SNAP, periods=90).strftime("%Y-%m-%d")
    cal = pd.concat([
        pd.DataFrame({"snapshot": SNAP, "listing_id": "1", "date": ngay, "available": ["f"] * 45 + ["t"] * 45}),
        pd.DataFrame({"snapshot": SNAP, "listing_id": "2", "date": ngay[:89], "available": "f"}),
    ])
    lst = pd.DataFrame({"snapshot": SNAP, "id": ["1", "2"], "analysis_area": ["A01", "A02"],
                        "availability_90": [45, 0]})
    rows = kpi_3(cal, lst, SNAP)
    assert lay(rows, "A01")["value"] == 50.0
    assert lay(rows, "A02")["value"] == 100.0
    assert lay(rows)["value"] == 75.0


def test_kpi6_bo_listing_bi_gan_co_gia():
    lst = pd.DataFrame({
        "snapshot": SNAP, "analysis_area": "A01",
        "price_num": [100.0, 200.0, 300.0, None, 5000.0],
        "qa_M01": [False, False, False, True, False],
        "qa_O01": False,
        "qa_O02": [False, False, False, False, True],   # 5000 USD là ngoại lai
    })
    r = lay(kpi_6(lst, SNAP))
    assert r["value"] == pytest.approx(200.0)
    assert r["n"] == 3 and r["n_loai"] == 2