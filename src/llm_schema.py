from typing import List, Literal
from pydantic import BaseModel, Field


class ReviewAnalysis(BaseModel):
    sentiment: Literal["positive", "mixed", "negative"] = Field(
        description="Overall sentiment: positive, mixed, or negative."
    )
    aspects_pos: List[str] = Field(
        default_factory=list,
        description="Praised aspects from the allowed category list.",
    )
    aspects_neg: List[str] = Field(
        default_factory=list,
        description="Criticized aspects from the allowed category list (pay attention to negation phrases such as 'not good').",
    )
    language: str = Field(
        description="Two-letter ISO language code (e.g., en, vi, es...)."
    )


def build_prompt(review_text: str, aspects: List[str]) -> str:
    aspects_str = ", ".join(aspects)
    return f"""Analyze the following Airbnb review and extract JSON:

Review:
\"\"\"
{review_text}
\"\"\"

Allowed aspect categories: [{aspects_str}].

Rules:
1. sentiment: choose exactly one from ["positive", "mixed", "negative"].
2. aspects_pos: list of praised aspects from the allowed categories (or []).
3. aspects_neg: list of criticized aspects from the allowed categories (or []). Note: negation phrases (e.g., "not good", "not clean") must go into aspects_neg.
4. language: 2-letter ISO language code (e.g., en, vi, es...)."""