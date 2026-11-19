import pandas as pd
import os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from langdetect import detect, DetectorFactory
import re

def khop(words, low):
    """Chỉ khớp nguyên từ/cụm từ: 'ac' không khớp trong 'place'."""
    return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words)

DetectorFactory.seed = 0 
sia = SentimentIntensityAnalyzer()

KEYWORDS_POS = {
    "sach_se": ["clean", "cleanest", "spotless", "spotlessly", "spottlessly", "tidy", "immaculate", "washed", "fresh", "squeaky clean"],
    "tien_nghi": [
        # do xe
        "parking", "free parking", "street parking", "parking space", "easy to park",
        # trang tri
        "decor", "decorated", "beautiful", "gorgeous", "stylish", "stunning", "cozy", 
        "modern", "morden", "renovated", "remodeled", "lovely", "natural light", "comfortable", "homey", "nicely decorated", "beautifully decorated", "cute", "charming", "fabulous", "luxury",
        # co so vat chat
        "ac", "air conditioning", "carpet", "wifi", "internet", "kitchen", "bathtub", "balcony", "elevator", "smart lock", "beds", "spacious", "huge", "large", "roomy", "amenities", "hot water", "kitchenware", "lockbox", "equipped", "pull out bed", "well equipped", "bigger", "comfortable bed", "high quality", "modern facilities"
    ],
    "vi_tri": ["location", "central", "walk", "close to", "subway", "train", "steps from", "neighborhood", "convenient", "near", "walking distance", "great location", "perfect location", "nice area", "close to everything", "proximity"],
    "do_on": ["quiet", "peaceful", "silent", "no noisy neighbors", "no noise", "quiet for the most part"],
    "chu_nha": ["host", "kind", "responsive", "friendly", "helpful", "attentive", "flexible", "communicative", "welcoming", "hospitality", "amazing host", "great host", "sweetest", "accommodating", "best host", "awesome host", "nice host", "polite host", "helpful staff", "great communication", "super responsive", "communicated", "fantastic host", "brilliant host", "exceptional host"],
    "an_toan": ["safe", "secure", "neighborhood is safe", "felt completely safe"],
    "gia_tri": [
        # gia nha
        "good value", "worth", "cheap", "good deal", "reasonably priced", "worth every penny", "great value", "fairly priced", "worth the price",
        # cam nghi cua khach
        "awesome", "perfect", "loved", "recommend", "recomended", "recomend","great", "amazing", "best", "exceeded expectations", "enjoyed", "memorable", "fantastic", "good", "nice", "wonderful", "fabulous", "brilliant", "gem", "cute", "excellent", "5 star", "highly recommend", "great stay", "loved the place", "would come back", "will be back", "stay again"
    ]
}
KEYWORDS_NEG = {
    "sach_se": ["dirty", "diry", "dust", "dusty", "bed bugs", "roaches", "cockroach", "stains", "mold", "hairs", "pee", "sticky", "unclean", "filthy", "weird smell", "bad smell", "odor", "foulness", "yellow stains", "stink", "smells like", "smell", "not clean", "wasn't clean", "dirty bathroom", "dirty tub", "unclean bedding", "dirtiness", "grime", "dusty", "smelled a little like pee"],
    "tien_nghi": [
        # do xe
        "parking tickets", "no parking", "parking situation", "parking was not clear",
        # trang tri
        "old", "run down", "outdated", "dark", "dreary", "needs refinishing", "broken furniture", "old furniture", "damaged", "collapsed", "dirty carpet", "filthy carpets", "stains on carpet",
        # co so vat chat
        "no ac", "wasn't working", "did not work", "missing", "no tv", "no microwave", "no towels", "broken", "leaking", "clogged", "tiny", "small", "thin walls", "no blinds", "no curtains", "no oven", "no hot water", "needs upgrading", "not working", "noisy radiator", "fridge was small", "awkward shower", "no outlets", "broken lock", "no soap", "no shampoo", "no breakfast", "small electric stove", "wifi went off", "no washcloths", "stove greasy", "door not staying closed", "showers leaked", "doorknobs missing", "no shower caddy", "no bathtub", "pullout bed collapsed", "lack of stuff", "broken lights", "no elevator", "tv channel not working", "no blinds or curtains", "front door hard to lock"
    ],
    "vi_tri": ["far", "nowhere near", "half a mile", "sketchy area", "distance", "not central", "misleading location", "bait & switch", "far from", "bad location", "too far", "not in the part of town advertised", "sketchy"],
    "do_on": ["noise", "noisy", "loud", "lough", "sirens", "construction", "screaming", "banging", "hissing", "jackhammered", "foot steps", "neighbors loud", "street noise", "deafeningly loud", "ear-splitting", "loud music", "insult to injury", "woken up early", "kept up late", "thin walls"],
    "chu_nha": ["rude", "unresponsive", "canceled", "cancelled", "no apology", "didn't respond", "blamed", "unwelcoming", "not friendly", "double billed", "cryptic", "unhelpful", "racist", "harsh communication", "ignored", "slow to reply", "never picked up", "cancel", "not helpful", "never replied", "bad host", "terrible hospitality", "no help", "canceled last minute", "wouldn't recommend david", "communication was hard", "no flexibility"],
    "an_toan": ["unsafe", "sketchy", "terrifying", "violated", "lock broken", "locked in", "hazardous", "dangerous", "vulnerable", "try to unlock", "broke in", "security issue"],
    "gia_tri": [
        # gia nha
        "expensive", "hidden fees", "overpriced", "excessive price", "pricy", "high cost", "abusive price", "fee", "excessive", "pricy pad", "not worth the cost", "not worth the high cost", "overpriced unit",
        # cam nghi cua khach
        "disappointed", "disappointing", "terrible", "horrible", "hated", "frustrating", "wouldn't recommend", "wouldn't stay", "avoid", "worst", "not worth", "never return", "not happy", "bad", "poor", "uncomfortable", "not the best", "sadly", "unfortunately", "complaints", "would not stay again", "problematic", "inconvenient", "rough night", "unacceptable", "false advertisement"
    ]
}

def baseline_one(text):
    """Hàm xử lý 1 review đơn lẻ"""
    if not isinstance(text, str):
        return "unknown", [], [], "unknown"
        
    low = text.lower()

    fatal_negatives = [
        "terrible", "horrible", "worst", "disgusting", "awful", "hate", 
        "nightmare", "scam", "fraud", "stolen", "racist", "rude",
        "never again", "never return", "never coming back", "wouldn't stay", 
        "would not stay", "wouldn't recommend", "would not recommend", 
        "wouldn't book", "would not book", "do not stay", "don't stay", 
        "do not go", "don't go", "do not book", "don't book", "stay away",
        "cockroach", "roach", "bed bug", "mold", "mildew",
        "canceled", "locked in", "no hot water"
    ]
    has_fatal = khop(fatal_negatives, low)
    if has_fatal:
        sentiment = "negative"
    else:
        s = sia.polarity_scores(text)
        if s["pos"] > 0.1 and s["neg"] > 0.1:
            sentiment = "mixed"
        elif s["compound"] >= 0.3:  
            sentiment = "positive"
        elif s["compound"] <= -0.1: 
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
    Hàm chính xử lý dữ liệu từ review_ids.csv (chỉ lấy Nhãn tay == 'x')
    """
    print("Đang chạy Baseline (chỉ trên các review có Nhãn tay = 'x')...")
    
    results = []
    ids_file = "data/samples/review_ids.csv"
    try:
        df_ids = pd.read_csv(ids_file, dtype={"id": str})
    except FileNotFoundError:
        print(f"LỖI: Không tìm thấy file {ids_file}")
        return pd.DataFrame()
    df_ids['Nhãn tay'] = df_ids['Nhãn tay'].fillna('').astype(str).str.lower().str.strip()
    df_target = df_ids[df_ids['Nhãn tay'] == 'x']
    target_ids = set(df_target['id'].tolist())
    
    print(f"Tìm thấy {len(target_ids)} review cần chạy Baseline.")
    snapshots = cfg.get("snapshots", ["2025-09-01"])
    snap = snapshots[0] # Chỉ lấy mốc đầu tiên
    
    reviews_path = f"data/processed/filtered/{snap}/reviews.csv.gz"
    try:
        # Chỉ đọc 2 cột id và comments cho nhẹ máy
        df_reviews = pd.read_csv(reviews_path, usecols=["id", "comments"], dtype={"id": str})
    except FileNotFoundError:
        print(f"  [LỖI] Không tìm thấy file {reviews_path} chứa nội dung review.")
        return pd.DataFrame()

    df_merged = df_reviews[df_reviews['id'].isin(target_ids)]
    
    # Chạy vòng lặp (giữ nguyên logic cũ)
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
