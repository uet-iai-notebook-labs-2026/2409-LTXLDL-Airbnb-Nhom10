# Chạy LLM

1. Lấy API key tại [Google AI Studio](https://aistudio.google.com/) → **Get API key** → **Create API key**, rồi gán trong terminal:

   ```powershell
   $env:GEMINI_API_KEY = "dán_api_key_vào_đây"
   ```

2. (Chỉ khi cần tạo lại mẫu) Xuất 1.000 review có đánh dấu "Mẫu LLM" trong `data/samples/review_ids.csv`. Mặc định `--limit` là 50, nên phải ghi rõ 1000:

   ```powershell
   python scripts/xuat_review.py --limit 1000
   ```

   Kết quả: `data/processed/reviews_sample.csv`

3. Chạy riêng bước LLM:

   ```powershell
   python run_pipeline.py --config configs/new-york-city.yaml --steps llm
   ```

Kết quả: `data/processed/llm_reviews_new-york-city.csv`. Cache: `data/processed/llm_cache.jsonl`. Review đã có trong cache sẽ không gọi lại API.
