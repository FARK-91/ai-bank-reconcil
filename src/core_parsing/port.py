from typing import Protocol

from src.core_parsing.models import (
    StatementExtractionRequest,
    StatementExtractionResult,
)


class StatementExtractionPort(Protocol):
    def extract(self, request: StatementExtractionRequest) -> StatementExtractionResult:
        ...
