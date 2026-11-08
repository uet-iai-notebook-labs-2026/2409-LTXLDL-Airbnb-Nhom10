# tương tác với api
import os
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential
from src.llm_schema import ReviewAnalysis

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
def call_gemini_api(client: genai.Client, model_name: str, prompt: str) -> ReviewAnalysis:
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReviewAnalysis,
            temperature=0.0,
        ),
    )
    if response.text is None:
        raise ValueError("Gemini response did not contain text.")
    return ReviewAnalysis.model_validate_json(response.text)
