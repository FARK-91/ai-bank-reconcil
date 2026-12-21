import unittest
from unittest.mock import patch

from src.markdown import pdf_to_markdown_pages, txt_to_markdown


class FakePdfPage:
    def __init__(self, text, tables=None):
        self._text = text
        self._tables = tables or []

    def extract_text(self, layout=False):
        return self._text

    def extract_tables(self):
        return self._tables


class FakePdfDocument:
    def __init__(self, pages):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestTxtToMarkdown(unittest.TestCase):
    def test_convierte_txt_a_markdown(self):
        txt_content = "2026-12-18|REF001|ABONO CLIENTE|1500.00\r\n2026-12-18|REF002|COMISION|-25.50\r\n"

        result = txt_to_markdown(txt_content)

        expected = (
            "# Estado de cuenta\n\n"
            "```text\n"
            "2026-12-18|REF001|ABONO CLIENTE|1500.00\n"
            "2026-12-18|REF002|COMISION|-25.50\n"
            "```"
        )
        self.assertEqual(result, expected)

    def test_pdf_to_markdown_splits_pages_propagates_period_and_preserves_columns(self):
        page_1 = FakePdfPage(
            text="BANESCO\nPeríodo: 11-2026\nDetalle de movimientos",
            tables=[
                [
                    ["Día", "Referencia", "Concepto", "Monto"],
                    ["01", "REF001", "ABONO CLIENTE", "1500.00"],
                ]
            ],
        )
        page_2 = FakePdfPage(
            text="Continuación detalle de movimientos",
            tables=[
                [
                    ["Día", "Referencia", "Concepto", "Monto"],
                    ["02", "REF002", "COMISION", "-25.50"],
                ]
            ],
        )
        fake_pdf = FakePdfDocument([page_1, page_2])

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            pages = pdf_to_markdown_pages(b"%PDF-1.4 fake")

        self.assertEqual(len(pages), 2)
        self.assertIn("Período: 11-2026", pages[0])
        self.assertIn("Período: 11-2026", pages[1])
        self.assertIn("| 01 | REF001 | ABONO CLIENTE | 1500.00 |", pages[0])
        self.assertIn("| 02 | REF002 | COMISION | -25.50 |", pages[1])


if __name__ == "__main__":
    unittest.main()
