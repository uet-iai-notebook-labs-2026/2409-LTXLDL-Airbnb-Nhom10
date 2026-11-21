"""Bước evaluate: chấm LLM và baseline trên nhãn tay.

Hai bộ nhãn tay:
  - data/samples/labels.csv        tập chỉnh: 100 review «Nhãn tay» của đề (id hoặc review_id, sentiment, language,
                                   aspects_pos, aspects_neg; khía cạnh ngăn bằng ';'). Baseline được xây trên tập này,
                                   nên điểm của baseline ở đây là điểm lạc quan.
  - data/samples/labels_cham.csv   tập chấm: review nhóm tự chọn, baseline không được nhìn khi xây. Chỉ có nhãn
                                   cảm xúc (sentiment). Chỉ chấm khi mọi review đã có nhãn, để không ai xem kết quả
                                   trước khi gán xong. Review rỗng ghi note = empty thì bị loại.
Kết quả của máy:
  - data/processed/llm_cache.jsonl kết quả LLM (llm.py)
  - data/processed/baseline.csv    kết quả baseline không dùng LLM (baseline.py)

Đầu ra (trong reports/); tập chỉnh không có hậu tố, tập chấm có hậu tố _cham:
  - llm_eval[_cham].csv       bảng điểm: accuracy, macro-F1, precision/recall/F1 từng lớp, từng khía cạnh
  - llm_confusion[_cham].csv  bảng nhầm lẫn sentiment (nhãn tay × dự đoán) cho LLM và baseline
  - llm_errors[_cham].csv     các review LLM hoặc baseline đoán sai sentiment -> dùng cho phân tích lỗi
  - llm_compare[_cham].csv    so LLM với baseline trên cùng review: số cặp bất đồng, McNemar, khoảng tin cậy bootstrap

Mốc so sánh "doan_bua": gán mọi review bằng nhãn xuất hiện nhiều nhất trong nhãn tay.
Tự tính các chỉ số (không dùng sklearn) để dễ đối chiếu với công thức trong báo cáo.
"""
import json
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

LABELS = ["positive", "mixed", "negative"]


# ---------- đọc dữ liệu ----------
def doc_khia_canh(v):
    """list, chuỗi 'a;b', '[...]' hoặc ô trống -> set mã khía cạnh."""
    if isinstance(v, list):
        return {str(x).strip() for x in v if str(x).strip()}
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return set()
    s = str(v).strip()
    if s.startswith("["):
        try:
            return {str(x).strip() for x in json.loads(s.replace("'", '"')) if str(x).strip()}
        except ValueError:
            pass
    return {x.strip() for x in s.replace(",", ";").split(";") if x.strip()}


def chuan_hoa(df, ten):
    df = df.copy()
    if "review_id" not in df.columns and "id" in df.columns:
        df = df.rename(columns={"id": "review_id"})
    df["review_id"] = df["review_id"].astype(str).str.strip()
    df["sentiment"] = df["sentiment"].astype(str).str.strip().str.lower()
    df["language"] = df.get("language", pd.Series(index=df.index, dtype=str)).astype(str).str.strip().str.lower()
    for c in ("aspects_pos", "aspects_neg"):
        df[c] = df[c].apply(doc_khia_canh) if c in df.columns else [set()] * len(df)
    keep = ["review_id", "sentiment", "language", "aspects_pos", "aspects_neg"]
    out = df[keep].rename(columns={c: f"{c}_{ten}" for c in keep if c != "review_id"})
    return out


def doc_nhan(path):
    """Đọc một tệp nhãn tay; nhận cả cột 'sentiments' (xuất từ Google Sheets) thay cho 'sentiment'."""
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
    if "sentiment" not in raw.columns and "sentiments" in raw.columns:
        raw = raw.rename(columns={"sentiments": "sentiment"})
    return raw


# ---------- chỉ số ----------
def chi_so_phan_lop(y_true, y_pred, labels):
    rows, f1s = [], []
    for lab in labels:
        tp = int(((y_true == lab) & (y_pred == lab)).sum())
        fp = int(((y_true != lab) & (y_pred == lab)).sum())
        fn = int(((y_true == lab) & (y_pred != lab)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        f1s.append(f1)
        rows.append(dict(lop=lab, precision=p, recall=r, f1=f1, so_mau=int((y_true == lab).sum())))
    acc = float((y_true == y_pred).mean())
    return acc, sum(f1s) / len(f1s), rows


def chi_so_khia_canh(gold_sets, pred_sets, aspect):
    tp = sum(aspect in g and aspect in p for g, p in zip(gold_sets, pred_sets))
    fp = sum(aspect not in g and aspect in p for g, p in zip(gold_sets, pred_sets))
    fn = sum(aspect in g and aspect not in p for g, p in zip(gold_sets, pred_sets))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return dict(tp=tp, fp=fp, fn=fn, precision=p, recall=r, f1=2 * p * r / (p + r) if p + r else 0.0)


def mcnemar_chinh_xac(a, b):
    """p-value hai phía của kiểm định McNemar dạng chính xác (nhị thức, p = 0,5) trên a + b review bất đồng."""
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    duoi = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * duoi)


def so_sanh_cap(y, p_llm, p_base, seed, B, path):
    """So LLM với baseline trên CÙNG các review.

    a = LLM đúng, baseline sai;  b = baseline đúng, LLM sai.  Chỉ a và b phản ánh khác biệt.
    Bootstrap: lấy mẫu có hoàn lại 100 review, B lần, tính lại accuracy và macro-F1 của từng phương pháp
    và của hiệu LLM − baseline; khoảng 95% = phân vị 2,5% và 97,5%.
    """
    y, p_llm, p_base = (s.reset_index(drop=True).astype(str).str.lower() for s in (y, p_llm, p_base))
    dung_llm, dung_base = p_llm == y, p_base == y
    a = int((dung_llm & ~dung_base).sum())
    b = int((~dung_llm & dung_base).sum())
    rows = [dict(chi_so="ca_hai_dung", gia_tri=int((dung_llm & dung_base).sum())),
            dict(chi_so="a_llm_dung_baseline_sai", gia_tri=a),
            dict(chi_so="b_baseline_dung_llm_sai", gia_tri=b),
            dict(chi_so="ca_hai_sai", gia_tri=int((~dung_llm & ~dung_base).sum())),
            dict(chi_so="p_mcnemar", gia_tri=round(mcnemar_chinh_xac(a, b), 4))]

    rng = np.random.default_rng(seed)
    n = len(y)
    mau = {k: [] for k in ("acc_llm", "acc_base", "f1_llm", "f1_base")}
    for _ in range(B):
        idx = rng.integers(0, n, n)
        yy, pl, pb = y.iloc[idx].reset_index(drop=True), p_llm.iloc[idx].reset_index(drop=True), p_base.iloc[idx].reset_index(drop=True)
        for ten, pred in (("llm", pl), ("base", pb)):
            acc, mf1, _ = chi_so_phan_lop(yy, pred, LABELS)
            mau[f"acc_{ten}"].append(acc); mau[f"f1_{ten}"].append(mf1)
    mau = {k: np.array(v) for k, v in mau.items()}
    mau["acc_hieu"] = mau["acc_llm"] - mau["acc_base"]
    mau["f1_hieu"] = mau["f1_llm"] - mau["f1_base"]
    for k, v in mau.items():
        lo, hi = np.percentile(v, [2.5, 97.5])
        rows.append(dict(chi_so=f"{k}_ci95", gia_tri=f"{lo:.3f} – {hi:.3f}"))

    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    print(f"  So từng cặp: LLM đúng/baseline sai = {a}, baseline đúng/LLM sai = {b}, "
          f"p (McNemar) = {mcnemar_chinh_xac(a, b):.3f}")
    for k in ("acc_hieu", "f1_hieu"):
        lo, hi = np.percentile(mau[k], [2.5, 97.5])
        print(f"  Khoảng 95% của hiệu {'accuracy' if k.startswith('acc') else 'macro-F1'} (LLM − baseline): "
              f"{lo:+.3f} đến {hi:+.3f}" + ("  -> chứa 0: chưa đủ bằng chứng phương pháp nào hơn" if lo <= 0 <= hi else ""))
    print(f"  Ghi {path}")


# ---------- chấm một bộ nhãn ----------
def cham_mot_bo(raw_labels, llm, base, cfg, out_dir, hau_to=""):
    """Chấm LLM và baseline trên một bộ nhãn tay; ghi 4 tệp reports/llm_*{hau_to}.csv."""
    ev = cfg.get("evaluate", {})
    gold = chuan_hoa(raw_labels, "tay")
    df = gold.merge(llm, on="review_id", how="left").merge(base, on="review_id", how="left")
    n = len(df)
    thieu = {m: int(df[f"sentiment_{m}"].isin(["nan", "none", ""]).sum() + df[f"sentiment_{m}"].isna().sum())
             for m in ("llm", "base")}
    print(f"  {n} nhãn tay | thiếu kết quả: LLM {thieu['llm']}, baseline {thieu['base']}")

    y = df["sentiment_tay"]
    la = df.loc[~y.isin(LABELS), "review_id"].tolist()
    if la:
        print(f"  [cảnh báo] {len(la)} nhãn tay không thuộc {LABELS}: {la[:10]}")
    da_so = y.value_counts().idxmax()
    du_doan = {"llm": df["sentiment_llm"], "baseline": df["sentiment_base"],
               "doan_bua": pd.Series([da_so] * n, index=df.index)}

    # 1) sentiment
    rows, conf = [], []
    for ten, pred in du_doan.items():
        pred = pred.fillna("").astype(str).str.lower()
        acc, mf1, lop = chi_so_phan_lop(y, pred, LABELS)
        rows += [dict(phuong_phap=ten, nhiem_vu="sentiment", chi_so="accuracy", lop="", gia_tri=acc, n=n),
                 dict(phuong_phap=ten, nhiem_vu="sentiment", chi_so="macro_f1", lop="", gia_tri=mf1, n=n)]
        for r in lop:
            for k in ("precision", "recall", "f1"):
                rows.append(dict(phuong_phap=ten, nhiem_vu="sentiment", chi_so=k, lop=r["lop"],
                                 gia_tri=r[k], n=r["so_mau"]))
        if ten != "doan_bua":
            cm = pd.crosstab(y.rename("nhan_tay"), pred.rename("du_doan")).reindex(index=LABELS, columns=LABELS, fill_value=0)
            cm.insert(0, "phuong_phap", ten)
            conf.append(cm.reset_index())

    # 2) ngôn ngữ (chỉ khi bộ nhãn có cột language)
    co_ngon_ngu = "language" in raw_labels.columns and raw_labels["language"].fillna("").str.strip().ne("").any()
    if co_ngon_ngu:
        for ten, col in (("llm", "language_llm"), ("baseline", "language_base")):
            acc = float((df["language_tay"] == df[col].fillna("").str.lower()).mean())
            rows.append(dict(phuong_phap=ten, nhiem_vu="language", chi_so="accuracy", lop="", gia_tri=acc, n=n))
    else:
        print("  [bỏ qua] ngôn ngữ: bộ nhãn này không có cột language")

    # 3) khía cạnh (chỉ khi nhãn tay có điền)
    aspects = cfg.get("llm", {}).get("aspects", [])
    co_khia_canh = any(len(s) for s in df["aspects_pos_tay"]) or any(len(s) for s in df["aspects_neg_tay"])
    if co_khia_canh:
        for chieu in ("pos", "neg"):
            g = list(df[f"aspects_{chieu}_tay"])
            for ten, m in (("llm", "llm"), ("baseline", "base")):
                pr = [s if isinstance(s, set) else set() for s in df[f"aspects_{chieu}_{m}"]]
                for asp in aspects:
                    k = chi_so_khia_canh(g, pr, asp)
                    for chi in ("precision", "recall", "f1"):
                        rows.append(dict(phuong_phap=ten, nhiem_vu=f"aspects_{chieu}", chi_so=chi, lop=asp,
                                         gia_tri=k[chi], n=k["tp"] + k["fn"]))
    else:
        print("  [bỏ qua] khía cạnh: nhãn tay chưa điền aspects_pos/aspects_neg")

    bang = pd.DataFrame(rows)
    bang["gia_tri"] = bang["gia_tri"].round(4)
    bang.to_csv(out_dir / f"llm_eval{hau_to}.csv", index=False, encoding="utf-8-sig")
    pd.concat(conf).to_csv(out_dir / f"llm_confusion{hau_to}.csv", index=False, encoding="utf-8-sig")

    # 4) danh sách lỗi sentiment cho phân tích lỗi
    sai_llm = df["sentiment_llm"] != y
    sai_base = df["sentiment_base"] != y
    err = df[sai_llm | sai_base].copy()
    err["sai_o"] = ["ca_hai" if a and b else ("llm" if a else "baseline")
                    for a, b in zip(sai_llm[sai_llm | sai_base], sai_base[sai_llm | sai_base])]
    if "comments" in raw_labels.columns:  # kèm nội dung review để đọc khi phân tích lỗi
        id_col = "review_id" if "review_id" in raw_labels.columns else "id"
        txt = pd.DataFrame({"review_id": raw_labels[id_col].astype(str).str.strip(),
                            "comments": raw_labels["comments"]})
        err = err.merge(txt, on="review_id", how="left")
    for c in err.columns:
        if c.startswith("aspects_"):
            err[c] = err[c].apply(lambda s: ";".join(sorted(s)) if isinstance(s, set) else "")
    err["nguyen_nhan"] = ""  # nhóm tự đọc và ghi: mỉa mai, khen-chê lẫn lộn, câu ngắn, ...
    err.to_csv(out_dir / f"llm_errors{hau_to}.csv", index=False, encoding="utf-8-sig")

    # 5) so sánh LLM với baseline khi điểm sát nhau: so từng cặp review + khoảng tin cậy bootstrap
    so_sanh_cap(y, df["sentiment_llm"].fillna(""), df["sentiment_base"].fillna(""),
                int(cfg.get("seed", 42)), int(ev.get("bootstrap", 1000)), out_dir / f"llm_compare{hau_to}.csv")

    tom_tat = bang[(bang.nhiem_vu == "sentiment") & (bang.lop == "")].pivot(index="phuong_phap", columns="chi_so", values="gia_tri")
    print("  Sentiment (so với nhãn tay):")
    print(tom_tat.to_string())
    print(f"  Phân bố nhãn tay: {y.value_counts().to_dict()}")
    print(f"  Ghi {out_dir / f'llm_eval{hau_to}.csv'}, {out_dir / f'llm_confusion{hau_to}.csv'}, "
          f"{out_dir / f'llm_errors{hau_to}.csv'} ({len(err)} review sai)")


# ---------- hàm chính ----------
def run(cfg):
    ev = cfg.get("evaluate", {})
    p_labels = Path(ev.get("labels", "data/samples/labels.csv"))
    p_cham = Path(ev.get("labels_cham", "data/samples/labels_cham.csv"))
    p_llm = Path(cfg.get("llm", {}).get("cache", "data/processed/llm_cache.jsonl"))
    p_base = Path(ev.get("baseline", "data/processed/baseline.csv"))
    out_dir = Path(cfg.get("paths", {}).get("reports", "reports"))
    out_dir.mkdir(parents=True, exist_ok=True)

    for p in (p_labels, p_llm, p_base):
        if not p.exists():
            print(f"  [bỏ qua] evaluate: chưa có {p}")
            return

    llm = chuan_hoa(pd.read_json(p_llm, lines=True, dtype={"review_id": str}), "llm")
    base = chuan_hoa(pd.read_csv(p_base, dtype=str), "base")

    print(f"  == Tập chỉnh ({p_labels}); baseline được xây trên tập này nên điểm baseline là điểm lạc quan")
    cham_mot_bo(doc_nhan(p_labels), llm, base, cfg, out_dir, "")

    if not p_cham.exists():
        print(f"  [bỏ qua] tập chấm: chưa có {p_cham}")
        return
    raw = doc_nhan(p_cham)
    note = raw["note"].fillna("").str.strip().str.lower() if "note" in raw.columns else pd.Series("", index=raw.index)
    rong = note.eq("empty")
    chua_gan = raw["sentiment"].fillna("").str.strip().eq("") & ~rong
    if chua_gan.any():
        print(f"  [bỏ qua] tập chấm ({p_cham}): còn {int(chua_gan.sum())}/{len(raw)} review chưa gán nhãn. "
              "Gán đủ rồi chạy lại.")
        return
    if rong.any():
        print(f"  Tập chấm: loại {int(rong.sum())} review rỗng (note = empty)")
    print(f"\n  == Tập chấm ({p_cham}); baseline không được nhìn tập này khi xây")
    cham_mot_bo(raw[~rong], llm, base, cfg, out_dir, "_cham")