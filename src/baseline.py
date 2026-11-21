import os
import re

import pandas as pd
from langdetect import DetectorFactory, detect
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

DetectorFactory.seed = 0
sia = SentimentIntensityAnalyzer()

# ==========================================
# TỪ ĐIỂN KHÍA CẠNH KHEN (POSITIVE)
# Chỉ lấy từ tập chỉnh data/samples/labels.csv và từ thông dụng;
# KHÔNG lấy từ tập chấm data/samples/labels_cham.csv
# ==========================================
KEYWORDS_POS = {
    "sach_se": ["clean", "tidy", "spotless", "pristine"],
    "tien_nghi": ["parking", "shuttle", "decor", "beautiful", "stylish", "cozy", "modern", "comfortable", "cute", "charming", "ac", "wifi", "internet", "kitchen", "balcony", "elevator", "beds", "spacious", "huge", "large", "amenities", "equipped", "functional", "bathroom", "towels", "appliances"],
    "vi_tri": ["location", "walk", "close to", "subway", "train", "neighborhood", "convenient", "near"],
    "do_on": ["quiet", "peaceful", "no noise", "no street noise"],
    "chu_nha": ["host", "kind", "responsive", "friendly", "helpful", "attentive", "flexible", "communicative", "welcoming", "hospitality", "thoughtful"],
    "an_toan": ["safe", "secure"],
    "gia_tri": ["good value", "worth", "reasonable price", "great deal", "awesome", "perfect", "loved", "recommend", "great", "amazing", "best", "enjoyed", "fantastic", "good", "nice", "wonderful", "excellent"]
}

# ==========================================
# TỪ ĐIỂN KHÍA CẠNH CHÊ (NEGATIVE) - cùng nguyên tắc như trên
# ==========================================
KEYWORDS_NEG = {
    "sach_se": ["stains", "mold", "dirty", "not clean"],
    "tien_nghi": ["small", "not in service", "didn't work", "no coffee machine", "no kettle", "no freezer"],
    "vi_tri": ["far", "farther"],
    "do_on": ["noise", "noisy", "loud", "footsteps"],
    "chu_nha": ["unhelpful", "wasn't as helpful"],
    "an_toan": ["unsafe"],
    "gia_tri": ["expensive", "disappointed", "bad"]
}


def khop(words, low):
    """Chỉ khớp nguyên từ/cụm từ: 'ac' không khớp trong 'place', 'far' không khớp trong 'farther'."""
    return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words)


def baseline_one(text):
    """Hàm xử lý 1 review đơn lẻ"""
    if not isinstance(text, str):
        return "unknown", [], [], "unknown"

    # đổi dấu nháy cong ’ thành ' để "didn’t" khớp với từ khoá "didn't";
    # gộp nhiều khoảng trắng thành một (dữ liệu gốc có chỗ "wasn’t as  helpful")
    low = re.sub(r"\s+", " ", text.lower().replace("’", "'"))

    # Kill Switch rút gọn, chỉ giữ cụm lấy từ tập chỉnh labels.csv và từ chê nặng thông dụng
    fatal_negatives = [
        "stains on the sheets", "mold", "elevator was not in service",
        "dishwasher didn't work", "terrible", "horrible", "worst"
    ]

    has_fatal = khop(fatal_negatives, low)
    if has_fatal:
        sentiment = "negative"
    else:
        # Ngưỡng compound ±0.05 là ngưỡng mặc định do tác giả VADER khuyến nghị.
        # Đã thử lưới trên tập chỉnh labels.csv (ngưỡng dương 0.05–0.6, ngưỡng âm −0.05 đến −0.5):
        # ngưỡng dương 0.05–0.4 cùng cho kết quả tốt nhất, ngưỡng âm không làm đổi kết quả,
        # nên giữ mặc định. Không dùng tập chấm labels_cham.csv để chọn ngưỡng.
        s = sia.polarity_scores(text)
        if s["pos"] > 0.1 and s["neg"] > 0.1:
            sentiment = "mixed"
        elif s["compound"] >= 0.05:
            sentiment = "positive"
        elif s["compound"] <= -0.05:
            sentiment = "negative"
        else:
            sentiment = "mixed"

    aspects_pos = [a for a, words in KEYWORDS_POS.items() if khop(words, low)]
    aspects_neg = [a for a, words in KEYWORDS_NEG.items() if khop(words, low)]

    if has_fatal and len(aspects_neg) == 0:
        aspects_neg.append("gia_tri")
    try:
        language = detect(text)
    except Exception:
        language = "unknown"

    return sentiment, aspects_pos, aspects_neg, language


def run(cfg):
    """
    Chạy baseline trên 1.000 review «Mẫu LLM» = x trong review_ids.csv.
    Mẫu này chứa cả tập chỉnh (labels.csv) lẫn tập chấm (labels_cham.csv), nên evaluate.py chấm được cả hai.
    """
    print("Đang chạy Baseline (trên các review có Mẫu LLM = 'x')...")

    results = []
    ids_file = "data/samples/review_ids.csv"
    try:
        df_ids = pd.read_csv(ids_file, dtype={"id": str})
    except FileNotFoundError:
        print(f"LỖI: Không tìm thấy file {ids_file}")
        return pd.DataFrame()
    df_ids['Mẫu LLM'] = df_ids['Mẫu LLM'].fillna('').astype(str).str.lower().str.strip()
    df_target = df_ids[df_ids['Mẫu LLM'] == 'x']
    target_ids = set(df_target['id'].tolist())

    print(f"Tìm thấy {len(target_ids)} review cần chạy Baseline.")
    snapshots = cfg.get("snapshots", ["2025-09-01"])
    snap = snapshots[0]  # Chỉ lấy mốc đầu tiên

    reviews_path = f"data/processed/filtered/{snap}/reviews.csv.gz"
    try:
        # Chỉ đọc 2 cột id và comments cho nhẹ máy
        df_reviews = pd.read_csv(reviews_path, usecols=["id", "comments"], dtype={"id": str})
    except FileNotFoundError:
        print(f"  [LỖI] Không tìm thấy file {reviews_path} chứa nội dung review.")
        return pd.DataFrame()

    df_merged = df_reviews[df_reviews['id'].isin(target_ids)]

    for _, row in df_merged.iterrows():
        rev_id = row['id']
        text = row['comments']

        sent, asp_pos, asp_neg, lang = baseline_one(text)

        results.append({
            "review_id": rev_id,
            "sentiment": sent,
            "aspects_pos": ";".join(asp_pos),
            "aspects_neg": ";".join(asp_neg),
            "language": lang
        })

    df_out = pd.DataFrame(results)
    os.makedirs("data/processed", exist_ok=True)
    output_path = "data/processed/baseline.csv"
    df_out.to_csv(output_path, index=False)
    print(f"Đã lưu kết quả baseline cho {len(df_out)} reviews vào {output_path}")

    return df_out
