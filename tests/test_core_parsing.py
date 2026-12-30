import ast
import unittest
from pathlib import Path
from unittest.mock import patch

from src.core_parsing import (
    DefaultStatementExtractionService,
    ExtractedMovement,
    StatementExtractionRequest,
    StatementExtractionResult,
)
from tests.pdf_fakes import FakePdfDocument, FakePdfPage

FORBIDDEN_IMPORTS = {"psycopg", "sqlalchemy", "xmlrpc", "playwright"}


class TestCoreParsingPort(unittest.TestCase):
    def test_extract_pdf_uses_local_parser_and_returns_pydantic_models(self):
        local_rows = [
            {
                "date": "2026-11-02",
                "ref": "REF001",
                "payment_ref": "PAGO CLIENTE",
                "amount": 1500.50,
            }
        ]
        fake_pdf = FakePdfDocument([FakePdfPage(text="BANESCO\nPeríodo: 11-2026")])
        service = DefaultStatementExtractionService(
            local_pdf_parser=lambda _b: local_rows,
            ai_extractor=lambda _md: (_ for _ in ()).throw(AssertionError("No debe usar IA")),
        )
        request = StatementExtractionRequest(
            filename="banesco.pdf",
            content_format="pdf",
            raw_bytes=b"%PDF-1.4 fake",
        )

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            result = service.extract(request)

        self.assertIsInstance(result, StatementExtractionResult)
        self.assertFalse(result.used_ai_fallback)
        self.assertEqual(len(result.markdown_pages), 1)
        self.assertIn("Período: 11-2026", result.markdown_pages[0])
        self.assertEqual(len(result.movements), 1)
        self.assertIsInstance(result.movements[0], ExtractedMovement)
        self.assertEqual(result.movements[0].amount, 1500.50)

    def test_extract_pdf_falls_back_to_ai_when_local_parser_returns_empty(self):
        ai_rows = [
            {
                "date": "2026-11-03",
                "ref": "AI001",
                "payment_ref": "FALLBACK",
                "amount": -25.00,
            }
        ]
        fake_pdf = FakePdfDocument([FakePdfPage(text="Formato desconocido")])
        service = DefaultStatementExtractionService(
            local_pdf_parser=lambda _b: [],
            ai_extractor=lambda _md: ai_rows,
        )
        request = StatementExtractionRequest(
            filename="otro.pdf",
            content_format="pdf",
            raw_bytes=b"%PDF-1.4 unknown",
        )

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            result = service.extract(request)

        self.assertTrue(result.used_ai_fallback)
        self.assertEqual(len(result.movements), 1)
        self.assertEqual(result.movements[0].ref, "AI001")

    def test_extract_txt_converts_markdown_and_uses_ai_extractor(self):
        ai_rows = [
            {
                "date": "2026-12-18",
                "ref": "TXT001",
                "payment_ref": "ABONO",
                "amount": 500.00,
            }
        ]
        service = DefaultStatementExtractionService(ai_extractor=lambda _md: ai_rows)
        request = StatementExtractionRequest(
            filename="extracto.txt",
            content_format="txt",
            raw_text="2026-12-18|TXT001|ABONO|500.00",
        )

        result = service.extract(request)

        self.assertTrue(result.used_ai_fallback)
        self.assertEqual(len(result.markdown_pages), 1)
        self.assertIn("```text", result.markdown_pages[0])
        self.assertEqual(result.movements[0].ref, "TXT001")

    def test_core_parsing_has_no_forbidden_infrastructure_imports(self):
        core_dir = Path("src/core_parsing")
        for py_file in core_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertNotIn(root, FORBIDDEN_IMPORTS, f"{py_file} importa {root}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    self.assertNotIn(root, FORBIDDEN_IMPORTS, f"{py_file} importa {root}")


if __name__ == "__main__":
    unittest.main()
