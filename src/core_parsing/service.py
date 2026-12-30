from collections.abc import Callable

from src.banesco_parser import parse_banesco_pdf_movements
from src.core_parsing.models import (
    ExtractedMovement,
    StatementExtractionRequest,
    StatementExtractionResult,
)
from src.markdown import pdf_to_markdown_pages, txt_to_markdown


class DefaultStatementExtractionService:
    def __init__(
        self,
        local_pdf_parser: Callable[[bytes], list[dict]] | None = None,
        ai_extractor: Callable[[str], list[dict]] | None = None,
    ):
        self._local_pdf_parser = local_pdf_parser or parse_banesco_pdf_movements
        self._ai_extractor = ai_extractor

    def extract(self, request: StatementExtractionRequest) -> StatementExtractionResult:
        if request.content_format == "txt":
            raw_text = request.raw_text or ""
            markdown_pages = [txt_to_markdown(raw_text)] if raw_text else []
            movements: list[dict] = []
            if markdown_pages and self._ai_extractor is not None:
                movements = self._ai_extractor(markdown_pages[0])
            return StatementExtractionResult(
                markdown_pages=markdown_pages,
                movements=[ExtractedMovement(**m) for m in movements],
                used_ai_fallback=bool(markdown_pages and self._ai_extractor is not None),
            )

        pdf_bytes = request.raw_bytes or b""
        if not pdf_bytes:
            return StatementExtractionResult()

        markdown_pages = pdf_to_markdown_pages(pdf_bytes)
        movements = []
        try:
            movements = self._local_pdf_parser(pdf_bytes)
        except Exception:
            movements = []

        if movements:
            return StatementExtractionResult(
                markdown_pages=markdown_pages,
                movements=[ExtractedMovement(**m) for m in movements],
                used_ai_fallback=False,
            )

        used_ai = False
        if self._ai_extractor is not None:
            used_ai = True
            for page_md in markdown_pages:
                movements.extend(self._ai_extractor(page_md))

        return StatementExtractionResult(
            markdown_pages=markdown_pages,
            movements=[ExtractedMovement(**m) for m in movements],
            used_ai_fallback=used_ai,
        )
