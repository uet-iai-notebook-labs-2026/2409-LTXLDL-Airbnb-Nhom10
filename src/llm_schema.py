from typing import List, Literal
from pydantic import BaseModel, Field

class ReviewAnalysis(BaseModel):
    # TODO

def build_prompt(review_text: str, aspects: List[str]) -> str:
    # TODO 