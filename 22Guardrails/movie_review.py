"""Schema shared by programs 01 and 02."""
from typing import List

from pydantic import BaseModel


class MovieReview(BaseModel):
    title: str
    sentiment: str  # 'positive' or 'negative'
    key_points: List[str]
