# tương tác với api
import os
import time
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential
from src.llm_schema import ReviewAnalysis, build_review_analysis_schema

_last_request_at = 0.0

def build_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Thiếu biến môi trường GEMINI_API_KEY!")
    # Bound network waits so a stalled request cannot block the pipeline forever.
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30_000),
    )

@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=3), reraise=True)
def call_gemini_api(
    client: genai.Client,
    model_name: str,
    prompt: str,
    aspects: list[str],
    min_interval_s: float = 5.0,
) -> ReviewAnalysis:
    global _last_request_at
    wait_s = min_interval_s - (time.monotonic() - _last_request_at)
    if wait_s > 0:
        time.sleep(wait_s)
    _last_request_at = time.monotonic()

    response_schema = build_review_analysis_schema(aspects)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=0.0,
        ),
    )
    if response.text is None:
        raise ValueError("Gemini response did not contain text.")
    return response_schema.model_validate_json(response.text)
