import argparse
import sys
from pathlib import Path
import pandas as pd
import yaml
from tqdm import tqdm
from dotenv import load_dotenv

from src.llm_schema import build_prompt
from src.llm_cache import load_cache, append_to_cache
from src.llm_client import build_client, call_gemini_api

load_dotenv()

def load_reviews_sample(reviews_path: Path, sample_size: int, seed: int) -> pd.DataFrame:
    df = pd.read_csv(reviews_path, usecols=["id", "listing_id", "date", "comments"])
    df = df.dropna(subset=["comments"])
    df = df[df["comments"].str.strip() != ""]
    df_sample = df.sample(n=sample_size, random_state=seed).copy() if len(df) > sample_size else df.copy()
    df_sample["id"] = df_sample["id"].astype(str)
    return df_sample

def run_llm_pipeline(config_path: str | dict, skip_llm: bool = False) -> None:
    if isinstance(config_path, dict):
        config = config_path
        skip_llm = config.get("skip_llm", skip_llm)
    else:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

    city = config.get("city", "unknown")
    llm_cfg = config.get("llm", {})
    model_name = llm_cfg.get("model") or "gemini-2.5-flash"
    sample_size = llm_cfg.get("sample_size", 1000)
    sleep_s = llm_cfg.get("sleep_s", 5)
    seed = llm_cfg.get("seed", 42)
    aspects = llm_cfg.get("aspects", ["vị trí", "sạch sẽ", "chủ nhà", "giá trị", "tiện nghi", "độ ồn", "an toàn"])
    cache_path = Path(llm_cfg.get("cache", "data/processed/llm_cache.jsonl"))

    cache = load_cache(cache_path)
    reviews_file = Path("data/processed/reviews_sample.csv")
    if not reviews_file.exists():
        raise FileNotFoundError(
            f"Không tìm thấy {reviews_file}. Hãy chạy scripts/xuat_review.py trước."
        )

    df_sample = load_reviews_sample(reviews_file, sample_size=sample_size, seed=seed)
    client = build_client() if not skip_llm else None

    results = []
    for _, row in tqdm(df_sample.iterrows(), total=len(df_sample), desc="Phân tích reviews"):
        rev_id = str(row["id"])
        review_text = str(row["comments"]).strip()

        if rev_id in cache:
            cached_data = cache[rev_id]
            results.append({
                "review_id": rev_id,
                "listing_id": row["listing_id"],
                "date": row["date"],
                "comments": review_text,
                "sentiment": cached_data.get("sentiment"),
                "aspects_pos": cached_data.get("aspects_pos", []),
                "aspects_neg": cached_data.get("aspects_neg", []),
                "language": cached_data.get("language")
            })
            continue

        if skip_llm:
            continue

        if client is None:
            raise RuntimeError("Gemini client was not initialized.")

        prompt = build_prompt(review_text, aspects)
        try:
            analysis = call_gemini_api(
                client, model_name, prompt, aspects=aspects, min_interval_s=sleep_s
            )
            item_data = {
                "review_id": rev_id,
                "listing_id": row["listing_id"],
                "date": row["date"],
                "comments": review_text,
                "sentiment": analysis.sentiment,
                "aspects_pos": analysis.aspects_pos,
                "aspects_neg": analysis.aspects_neg,
                "language": analysis.language
            }
            append_to_cache(cache_path, item_data)
            cache[rev_id] = item_data
            results.append(item_data)
        except Exception as e:
            print(f"\n[Lỗi] ID={rev_id}: {e}", file=sys.stderr)

    out_file = Path(f"data/processed/llm_reviews_{city}.csv")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    if results:
        df_out = pd.DataFrame(results)
        df_out["aspects_pos"] = df_out["aspects_pos"].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
        df_out["aspects_neg"] = df_out["aspects_neg"].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
        df_out.to_csv(out_file, index=False, encoding="utf-8")
        print(f"Hoàn tất! Kết quả lưu tại {out_file}")

def run(cfg: dict) -> None:
    """Entry point called by the repository pipeline runner."""
    run_llm_pipeline(cfg, skip_llm=cfg.get("skip_llm", False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Điều phối phân tích review bằng LLM.")
    parser.add_argument("--config", type=str, required=True, help="Đường dẫn file YAML")
    parser.add_argument("--skip-llm", action="store_true", help="Chỉ dùng cache, không gọi API")
    args = parser.parse_args()

    run_llm_pipeline(config_path=args.config, skip_llm=args.skip_llm)
