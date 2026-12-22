import unittest
from unittest.mock import patch

from src.banesco_parser import parse_banesco_pdf_movements
from tests.pdf_fakes import FakePdfDocument, FakePdfPage


class TestBanescoPdfParser(unittest.TestCase):
    def test_banesco_pdf_parser_extracts_all_rows_with_period_and_signs(self):
        page_1 = FakePdfPage(
            text="BANESCO\nPeríodo: 11-2026\nRESUMEN DE MOVIMIENTOS",
            tables=[
                [
                    ["Día", "Referencia", "Concepto", "Cargo", "Abono"],
                    ["01", "", "SALDO MES ANTERIOR", "", "1.000,00"],
                    ["02", "REF001", "PAGO CLIENTE", "", "1.500,50"],
                    ["03", "REF002", "COMISION BANCARIA", "25,75", ""],
                ]
            ],
        )
        page_2 = FakePdfPage(
            text="Continuación",
            tables=[
                [
                    ["Día", "Referencia", "Concepto", "Monto"],
                    ["04", "REF003", "TRANSFERENCIA", "-100,00"],
                    ["05", "REF004", "DEPOSITO", "250,00"],
                ]
            ],
        )
        fake_pdf = FakePdfDocument([page_1, page_2])

        with patch("src.banesco_parser.pdfplumber.open", return_value=fake_pdf):
            movements = parse_banesco_pdf_movements(b"%PDF-1.4 banesco")

        self.assertEqual(
            movements,
            [
                {
                    "date": "2026-11-02",
                    "ref": "REF001",
                    "payment_ref": "PAGO CLIENTE",
                    "amount": 1500.50,
                },
                {
                    "date": "2026-11-03",
                    "ref": "REF002",
                    "payment_ref": "COMISION BANCARIA",
                    "amount": -25.75,
                },
                {
                    "date": "2026-11-04",
                    "ref": "REF003",
                    "payment_ref": "TRANSFERENCIA",
                    "amount": -100.00,
                },
                {
                    "date": "2026-11-05",
                    "ref": "REF004",
                    "payment_ref": "DEPOSITO",
                    "amount": 250.00,
                },
            ],
        )


if __name__ == "__main__":
    unittest.main()
