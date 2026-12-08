from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    topic: str = Field(min_length=10, max_length=10000)
    top_k: int = Field(default=8, ge=1, le=20)
