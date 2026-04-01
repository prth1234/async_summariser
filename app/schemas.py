from __future__ import annotations

from datetime import datetime

from pydantic import AnyHttpUrl, BaseModel, Field, model_validator



class SubmitRequest(BaseModel):
    url: AnyHttpUrl | None = Field(
        default=None,
        description="Public URL of the article / document to summarise.",
        examples=["https://example.com/article"],
    )
    text: str | None = Field(
        default=None,
        description="Raw text to summarise (max 50 000 characters).",
        min_length=50,
        max_length=50_000,
    )

    @model_validator(mode="after")
    def _exactly_one_input(self) -> SubmitRequest:
        has_url = self.url is not None
        has_text = self.text is not None and self.text.strip() != ""
        if has_url == has_text:  # both or neither
            raise ValueError("Provide exactly one of 'url' or 'text', not both or neither.")
        return self



class SubmitResponse(BaseModel):
    job_id: str
    status: str


class StatusResponse(BaseModel):
    job_id: str
    status: str
    created_at: datetime
    updated_at: datetime


class ResultResponse(BaseModel):
    job_id: str
    original_url: str | None = None
    summary: str | None = None
    error_message: str | None = None
    cached: bool
    processing_time_ms: int | None = None
    created_at: datetime
    completed_at: datetime | None = None



class HealthResponse(BaseModel):
    status: str
    postgres: str
    redis: str
    version: str = "1.0.0"
