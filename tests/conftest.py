"""Kiểm tra các lỗi đã gặp ở baseline (xem AI_USAGE.md) không quay lại."""
from src.baseline import baseline_one, khop


def test_khop_nguyen_tu():
    assert not khop(["ac"], "great place")          # 'ac' nằm trong 'place'
    assert not khop(["far"], "a bit farther away")  # 'far' nằm trong 'farther'
    assert not khop(["fee"], "free coffee")         # 'fee' nằm trong 'coffee'
    assert khop(["ac"], "the ac was cold")
    assert khop(["close to"], "very close to the subway")


def test_dau_nhay_cong():
    """'didn’t' (nháy cong) phải được hiểu như "didn't"."""
    s, _, neg, _ = baseline_one("Nice room but the dishwasher didn’t work.")
    assert s == "negative"
    assert "tien_nghi" in neg


def test_tu_che_nang_luon_la_negative():
    s, _, neg, _ = baseline_one("Worst stay ever.")
    assert s == "negative"
    assert neg            # có ít nhất một khía cạnh chê


def test_review_khen_ro_rang():
    s, pos, neg, lang = baseline_one("Very clean apartment, great location and a friendly host.")
    assert s == "positive"
    assert {"sach_se", "vi_tri", "chu_nha"} <= set(pos)
    assert neg == []
    assert lang == "en"


def test_review_khong_phai_chuoi():
    assert baseline_one(None) == ("unknown", [], [], "unknown")
