# Chạy LLM

Từ thư mục gốc project, mở PowerShell.

1. Lấy API key tại [Google AI Studio](https://aistudio.google.com/) → **Get API key** → **Create API key**.
2. Gán key trong terminal hiện tại:

   ```powershell
   $env:GEMINI_API_KEY = "dán_api_key_vào_đây"
   ```

3. Xuất 50 (mặc định là 5000) review từ dữ liệu đã có để chuẩn bị chuyển sang llm:

   ```powershell
   python scripts/xuat_review.py --limit 50
   ```

4. Chạy phân tích:

   ```powershell
   python -m src.llm --config configs/new-york-city.yaml
   ```

Kết quả: `data/processed/llm_reviews_new-york-city.csv`. Cache: `data/processed/llm_cache.jsonl`.
