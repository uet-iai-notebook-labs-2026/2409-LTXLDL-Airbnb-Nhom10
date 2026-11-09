"""Xuất nội dung của một số review đầu tiên trong danh sách ID của nhóm.

Cách chạy từ thư mục gốc repo:
  python scripts/xuat_review.py
  python scripts/xuat_review.py --limit 50
"""
import argparse
import re
from pathlib import Path

import pandas as pd
import yaml


def clean_comment(value):
    if pd.isna(value):
        return value
    text = re.sub(r"<br\s*/?>", " ", str(value))
    text = text.replace("&amp;", "&").replace("&quot;", '"')
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Xuất review theo danh sách ID của nhóm.")
    parser.add_argument("--config", default="configs/new-york-city.yaml", help="Đường dẫn file YAML")
    parser.add_argument("--limit", type=int, default=50, help="Số ID đầu tiên cần lấy (mặc định: 50)")
    parser.add_argument("--output", default="data/processed/reviews_sample.csv", help="Đường dẫn CSV đầu ra")
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit phải lớn hơn 0")

    with open(args.config, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    ids_path = Path(config["ids"]["reviews"])
    ids_df = pd.read_csv(ids_path, dtype=str)
    id_column = next((name for name in ("review_id", "id") if name in ids_df.columns), None)
    if id_column is None:
        raise ValueError(f"{ids_path} cần có cột 'review_id' hoặc 'id'.")

    llm_column = "Mẫu LLM"
    if llm_column not in ids_df.columns:
        raise ValueError(f"{ids_path} is missing the '{llm_column}' column.")

    review_ids = (
        ids_df.loc[
            ids_df[llm_column].fillna("").str.strip().str.casefold().eq("x"), id_column
        ]
        .dropna()
        .str.strip()
        .loc[lambda values: values.ne("")]
        .drop_duplicates()
        .head(args.limit)
        .tolist()
    )
    if not review_ids:
        raise ValueError(f"Không tìm thấy ID review hợp lệ trong {ids_path}.")

    review_ids_set = set(review_ids)
    found = []
    filtered_path = Path(config["paths"]["filtered"])
    for snapshot in config["snapshots"]:
        reviews_path = filtered_path / snapshot / "reviews.csv.gz"
        if not reviews_path.exists():
            raise FileNotFoundError(f"Không tìm thấy dữ liệu review: {reviews_path}")

        reviews = pd.read_csv(
            reviews_path,
            usecols=lambda column: column in {"id", "review_id", "listing_id", "date", "comments", "snapshot"},
            dtype={"id": str, "review_id": str},
            low_memory=False,
        )
        source_id = "review_id" if "review_id" in reviews.columns else "id"
        if source_id not in reviews.columns or "comments" not in reviews.columns:
            raise ValueError(f"{reviews_path} cần có cột ID và cột 'comments'.")
        reviews[source_id] = reviews[source_id].str.strip()
        matches = reviews[reviews[source_id].isin(review_ids_set)].copy()
        if not matches.empty:
            if source_id != "id":
                matches = matches.rename(columns={source_id: "id"})
            if "snapshot" not in matches.columns:
                matches["snapshot"] = snapshot
            found.append(matches)

    if found:
        output = pd.concat(found, ignore_index=True)
        output = output.drop_duplicates(subset="id", keep="first")
        order = {review_id: index for index, review_id in enumerate(review_ids)}
        output["_order"] = output["id"].map(order)
        output = output.sort_values("_order").drop(columns="_order")
    else:
        output = pd.DataFrame(columns=["id", "listing_id", "date", "comments", "snapshot"])

    if "comments" in output.columns:
        output["comments"] = output["comments"].map(clean_comment)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False, encoding="utf-8")

    missing = review_ids_set - set(output["id"])
    print(f"Found {len(output)}/{len(review_ids)} reviews.")
    if missing:
        print(f"Missing {len(missing)} IDs from snapshots: {', '.join(sorted(missing))}")
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    main()
