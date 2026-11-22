"""Kiểm tra nguyên tắc 'gắn cờ, không xoá' của src/qa.py."""
import pandas as pd

from src.qa import ap_luat, kpi6_gia_trung_vi


def bang_mau():
    return pd.DataFrame({"snapshot": "2026-06-14", "price_num": [100.0, 200.0, 300.0, 9000.0]})


def luat(hanh_dong):
    return dict(ma="O02", ten="Giá ngoại lai", bang="listings", dieu_kien="giá > ngưỡng",
                ly_do="kéo lệch trung vị", hanh_dong=hanh_dong, kpi=kpi6_gia_trung_vi,
                mask=lambda df: df["price_num"] > 1000)


def chay(hanh_dong):
    df = bang_mau()
    r = luat(hanh_dong)
    r["mask"] = r["mask"](df)
    return ap_luat(df, [r])


def test_gan_co_giu_nguyen_so_dong():
    df, bc = chay("gắn cờ")
    assert len(df) == 4                       # không xoá dòng nào
    assert df["qa_O02"].tolist() == [False, False, False, True]
    assert bc[0]["so_dong_vi_pham"] == 1
    assert bc[0]["kpi_truoc"] == 250.0         # trung vị khi còn giá 9000
    assert bc[0]["kpi_sau"] == 200.0           # trung vị khi bỏ dòng vi phạm


def test_luat_loai_moi_xoa_dong():
    df, bc = chay("loại")
    assert len(df) == 3
    assert bc[0]["so_dong_sau"] == 3
