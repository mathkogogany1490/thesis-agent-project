from pydantic import BaseModel, ConfigDict, Field, field_validator


class PaperResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    page_count: int
    status: str
    provider: str
    language: str = "ko"
    summary: dict = Field(default_factory=dict)
    message: str = ""

    @field_validator("summary", mode="before")
    @classmethod
    def empty_summary(cls, value):
        return value or {}

    @field_validator("language", mode="before")
    @classmethod
    def empty_language(cls, value):
        return value or "ko"


class ChunkResponse(BaseModel):
    id: int
    page: int
    kind: str
    content: str
    payload: dict = Field(default_factory=dict)
