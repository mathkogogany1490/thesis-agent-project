from pydantic import BaseModel, Field


class WritingRequest(BaseModel):
    requirements: str = Field(min_length=10, max_length=10000)
    analysis_id: int | None = None
    title: str = ""
    output_mode: str = "solution"
    paper_type: str = "해결 방안"
    language: str = "한국어"
    max_chars: int = Field(default=14000, ge=1000, le=100000)
    chapters: list[str] = Field(default_factory=list, max_length=12)
    citation_style: str = "APA"
    experiment_results: str = ""
