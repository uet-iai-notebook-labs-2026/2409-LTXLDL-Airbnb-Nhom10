"""Bước chi_phi: ước tính chi phí và thời gian nếu chạy LLM cho TOÀN BỘ review của thành phố.

Cách tính (mỗi review = 1 lần gọi API, đúng như src/llm.py):
  token_vào  mỗi review = token của prompt thật (src/llm_schema.build_prompt) + token của JSON schema đầu ra
  token_ra   mỗi review = token của JSON kết quả đã lưu trong llm_cache.jsonl
  Lấy trung bình trên mẫu 1.000 review, nhân với số review của cả thành phố.

Đổi ký tự -> token:
  - Nếu có GEMINI_API_KEY và không chạy --skip-llm: gọi count_tokens (miễn phí) trên 20 prompt để đo tỉ lệ thật.
  - Nếu không: dùng tỉ lệ mặc định trong config (llm.chars_per_token, mặc định 4 ký tự/token cho tiếng Anh).

Số review cả thành phố: đếm từ data/raw/<mốc cuối>/reviews.csv.gz nếu có trên máy,
nếu không thì đọc llm.city_review_count trong config.
Giá: llm.price_input_usd_per_mtok, llm.price_output_usd_per_mtok (USD / 1 triệu token), ghi kèm nguồn và ngày tra.

Đầu ra: reports/llm_cost.csv
"""
import json
import os
from pathlib import Path

import pandas as pd

from src.llm_schema import build_prompt, build_review_analysis_schema


def dem_review_thanh_pho(cfg):
    snap = str(cfg["snapshots"][-1])
    raw = Path(cfg["paths"]["raw"]) / snap / "reviews.csv.gz"
    if raw.exists():
        n = 0
        for chunk in pd.read_csv(raw, usecols=["comments"], chunksize=200_000):
            n += int(chunk["comments"].fillna("").str.strip().ne("").sum())
        return n, f"đếm từ {raw.as_posix()} (bỏ review rỗng)"
    n = cfg.get("llm", {}).get("city_review_count")
    if n:
        return int(n), "lấy từ llm.city_review_count trong config"
    return None, "chưa có: cần data/raw/<mốc cuối>/reviews.csv.gz hoặc llm.city_review_count trong config"


def ti_le_ky_tu_token(cfg, prompts):
    llm = cfg.get("llm", {})
    mac_dinh = float(llm.get("chars_per_token", 4.0))
    if cfg.get("skip_llm") or not os.getenv(llm.get("api_key_env", "GEMINI_API_KEY")):
        return mac_dinh, f"mặc định {mac_dinh} ký tự/token (không gọi API)"
    try:
        from src.llm_client import build_client
        client = build_client()
        mau = prompts[:20]
        tokens = sum(client.models.count_tokens(model=llm["model"], contents=p).total_tokens for p in mau)
        return sum(len(p) for p in mau) / tokens, f"đo bằng count_tokens trên {len(mau)} prompt"
    except Exception as e:  # không có mạng / thư viện / khoá sai -> dùng mặc định
        return mac_dinh, f"mặc định {mac_dinh} ký tự/token (count_tokens lỗi: {type(e).__name__})"


def run(cfg):
    llm = cfg.get("llm", {})
    p_cache = Path(llm.get("cache", "data/processed/llm_cache.jsonl"))
    if not p_cache.exists():
        print(f"  [bỏ qua] chi_phi: chưa có {p_cache}")
        return
    cache = pd.read_json(p_cache, lines=True, dtype={"review_id": str})
    aspects = llm.get("aspects", [])

    prompts = [build_prompt(str(t).strip(), aspects) for t in cache["comments"].fillna("")]
    schema_chars = len(json.dumps(build_review_analysis_schema(aspects).model_json_schema()))
    out_chars = cache.apply(lambda r: len(json.dumps(
        {k: r[k] for k in ("sentiment", "aspects_pos", "aspects_neg", "language")}, ensure_ascii=False)), axis=1)

    cpt, nguon_ti_le = ti_le_ky_tu_token(cfg, prompts)
    tok_in = (sum(len(p) for p in prompts) / len(prompts) + schema_chars) / cpt
    tok_out = out_chars.mean() / cpt

    n_city, nguon_n = dem_review_thanh_pho(cfg)
    gia_in, gia_out = llm.get("price_input_usd_per_mtok"), llm.get("price_output_usd_per_mtok")
    sleep_s = float(llm.get("sleep_s", 5))

    rows = [
        ("so_review_mau", len(cache), "review trong llm_cache.jsonl"),
        ("ky_tu_moi_token", round(cpt, 2), nguon_ti_le),
        ("token_vao_tb_moi_review", round(tok_in, 1), "prompt + schema JSON"),
        ("token_ra_tb_moi_review", round(tok_out, 1), "JSON kết quả"),
        ("so_review_thanh_pho", n_city, nguon_n),
    ]
    if n_city:
        tong_in, tong_out = tok_in * n_city, tok_out * n_city
        rows += [
            ("tong_token_vao_thanh_pho", round(tong_in), ""),
            ("tong_token_ra_thanh_pho", round(tong_out), ""),
            ("so_lan_goi_api", n_city, "1 review = 1 lần gọi (src/llm.py)"),
            ("thoi_gian_gio_voi_sleep", round(n_city * sleep_s / 3600, 1), f"{sleep_s} giây giữa 2 lần gọi (llm.sleep_s)"),
        ]
        if gia_in is not None and gia_out is not None:
            usd = tong_in / 1e6 * float(gia_in) + tong_out / 1e6 * float(gia_out)
            rows += [("chi_phi_usd_goi_tra_phi", round(usd, 2),
                      f"giá vào {gia_in}, ra {gia_out} USD/1 triệu token; nguồn: {llm.get('price_source', 'chưa ghi')}")]
        else:
            rows += [("chi_phi_usd_goi_tra_phi", None, "chưa điền llm.price_input_usd_per_mtok / price_output_usd_per_mtok")]

    out = Path(cfg.get("paths", {}).get("reports", "reports")) / "llm_cost.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["chi_so", "gia_tri", "ghi_chu"]).to_csv(out, index=False, encoding="utf-8-sig")
    for k, v, g in rows:
        print(f"  {k}: {v}  ({g})" if g else f"  {k}: {v}")
    print(f"  Ghi {out}")