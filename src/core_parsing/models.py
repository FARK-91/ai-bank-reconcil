from typing import Literal

from pydantic import BaseModel, Field


class StatementExtractionRequest(BaseModel):
    filename: str = "statement"
    bank_code: str = "banesco"
    content_format: Literal["pdf", "txt"]
    raw_bytes: bytes | None = None
    raw_text: str | None = None


class ExtractedMovement(BaseModel):
    date: str = Field(min_length=1)
    ref: str
    payment_ref: str
    amount: float


class StatementExtractionResult(BaseModel):
    markdown_pages: list[str] = Field(default_factory=list)
    movements: list[ExtractedMovement] = Field(default_factory=list)
    used_ai_fallback: bool = False
