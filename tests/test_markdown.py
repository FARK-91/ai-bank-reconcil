import unittest
from unittest.mock import patch

from src.markdown import pdf_to_markdown_pages, txt_to_markdown
from tests.pdf_fakes import FakePdfDocument, FakePdfPage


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

    def test_pdf_to_markdown_omits_raw_text_when_tables_present(self):
        page_with_table = FakePdfPage(
            text="BANESCO\nPeríodo: 11-2026\nTEXTO DUPLICADO DE BANNER",
            tables=[
                [
                    ["Día", "Referencia", "Concepto", "Monto"],
                    ["01", "REF001", "ABONO CLIENTE", "1500.00"],
                ]
            ],
        )
        page_without_table = FakePdfPage(
            text="Continuación sin tabla detectada",
            tables=[],
        )
        fake_pdf = FakePdfDocument([page_with_table, page_without_table])

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            pages = pdf_to_markdown_pages(b"%PDF-1.4 fake")

        self.assertIn("Período: 11-2026", pages[0])
        self.assertIn("| 01 | REF001 | ABONO CLIENTE | 1500.00 |", pages[0])
        self.assertNotIn("TEXTO DUPLICADO DE BANNER", pages[0])
        self.assertIn("Período: 11-2026", pages[1])
        self.assertIn("Continuación sin tabla detectada", pages[1])

    def test_pdf_to_markdown_chunks_large_tables_preserving_header_and_period(self):
        header = ["Día", "Referencia", "Concepto", "Monto"]
        rows = [[f"{(i % 28) + 1:02d}", f"REF{i:03d}", "MOV", "10.00"] for i in range(1, 96)]
        page = FakePdfPage(
            text="BANESCO\nPeríodo: 11-2026",
            tables=[[header] + rows],
        )
        fake_pdf = FakePdfDocument([page])

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            chunks = pdf_to_markdown_pages(b"%PDF-1.4 dense", max_rows_per_chunk=40)

        self.assertEqual(len(chunks), 3)
        for chunk in chunks:
            self.assertIn("Período: 11-2026", chunk)
            self.assertIn("| Día | Referencia | Concepto | Monto |", chunk)
        self.assertIn("REF001", chunks[0])
        self.assertIn("REF040", chunks[0])
        self.assertIn("REF041", chunks[1])
        self.assertIn("REF080", chunks[1])
        self.assertIn("REF081", chunks[2])
        self.assertIn("REF095", chunks[2])


if __name__ == "__main__":
    unittest.main()
