"""Kiểm tra các công thức chấm điểm trong src/evaluate.py bằng ví dụ tính tay."""
import pandas as pd
import pytest

from src.evaluate import chi_so_khia_canh, chi_so_phan_lop, doc_khia_canh, mcnemar_chinh_xac

LABELS = ["positive", "mixed", "negative"]


def test_accuracy_va_macro_f1_tinh_tay():
    y_true = pd.Series(["positive", "positive", "mixed", "negative"])
    y_pred = pd.Series(["positive", "mixed", "mixed", "positive"])
    acc, macro, rows = chi_so_phan_lop(y_true, y_pred, LABELS)
    assert acc == 0.5                       # đúng 2/4 review
    f1 = {r["lop"]: r["f1"] for r in rows}
    assert f1["positive"] == pytest.approx(0.5)      # P = 1/2, R = 1/2
    assert f1["mixed"] == pytest.approx(2 / 3)       # P = 1/2, R = 1/1
    assert f1["negative"] == 0.0                     # không đoán trúng review nào
    assert macro == pytest.approx((0.5 + 2 / 3 + 0) / 3)


def test_doan_bua_cao_accuracy_nhung_thap_macro_f1():
    """Như tập chỉnh 92/6/2: luôn đoán positive được accuracy 0,92 nhưng macro-F1 chỉ 0,319."""
    y_true = pd.Series(["positive"] * 92 + ["mixed"] * 6 + ["negative"] * 2)
    y_pred = pd.Series(["positive"] * 100)
    acc, macro, _ = chi_so_phan_lop(y_true, y_pred, LABELS)
    assert acc == pytest.approx(0.92)
    assert macro == pytest.approx(0.3194, abs=1e-4)


def test_chi_so_khia_canh():
    gold = [{"do_on"}, {"do_on", "sach_se"}, set(), {"vi_tri"}]
    pred = [{"do_on"}, set(), {"do_on"}, {"vi_tri"}]
    r = chi_so_khia_canh(gold, pred, "do_on")
    assert (r["tp"], r["fp"], r["fn"]) == (1, 1, 1)
    assert r["f1"] == pytest.approx(0.5)


@pytest.mark.parametrize("a, b, p", [
    (0, 0, 1.0),            # không có review bất đồng
    (3, 4, 1.0),            # tập chỉnh: gần như ngang nhau
    (15, 7, 0.1338),        # tập chấm: chưa đạt mức 5%
    (10, 0, 0.002),         # khác biệt rõ
])
def test_mcnemar(a, b, p):
    assert mcnemar_chinh_xac(a, b) == pytest.approx(p, abs=1e-3)


@pytest.mark.parametrize("v, ky_vong", [
    ("do_on;sach_se", {"do_on", "sach_se"}),
    ("['do_on', 'vi_tri']", {"do_on", "vi_tri"}),
    (["chu_nha"], {"chu_nha"}),
    (float("nan"), set()),
    ("", set()),
])
def test_doc_khia_canh(v, ky_vong):
    assert doc_khia_canh(v) == ky_vong
