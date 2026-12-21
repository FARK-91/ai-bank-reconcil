import unittest

from src.sync import sync_banesco_txt


class FakeImapClient:
    def __init__(self, messages):
        self._messages = messages

    def fetch_new_messages(self):
        return self._messages


class FakeAiClient:
    def __init__(self, movements):
        self._movements = movements
        self.received_markdown = []

    def extract_movements(self, markdown):
        self.received_markdown.append(markdown)
        return self._movements


class FakeOdooClient:
    def __init__(self):
        self.created = []

    def create_statement_lines(self, journal_id, movements):
        self.created.append((journal_id, movements))


class TestSyncBanescoTxt(unittest.TestCase):
    def test_carga_movimientos_de_txt_banesco_en_diario_odoo(self):
        txt_content = "2026-12-18|REF001|PAGO CLIENTE|1500.00"
        expected_movements = [
            {
                "date": "2026-12-18",
                "ref": "REF001",
                "payment_ref": "PAGO CLIENTE",
                "amount": 1500.00,
            }
        ]
        imap = FakeImapClient([{"txt_content": txt_content}])
        ai = FakeAiClient(expected_movements)
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 1)
        self.assertEqual(
            ai.received_markdown,
            [
                "# Estado de cuenta\n\n"
                "```text\n"
                "2026-12-18|REF001|PAGO CLIENTE|1500.00\n"
                "```"
            ],
        )
        self.assertEqual(odoo.created, [(7, expected_movements)])

    def test_registra_abonos_positivos_cargos_negativos_y_total_exacto(self):
        txt_content = (
            "2026-12-18|REF001|ABONO CLIENTE|1500.00\n"
            "2026-12-18|REF002|COMISION BANCARIA|-25.50"
        )
        movements = [
            {
                "date": "2026-12-18",
                "ref": "REF001",
                "payment_ref": "ABONO CLIENTE",
                "amount": 1500.00,
            },
            {
                "date": "2026-12-18",
                "ref": "REF002",
                "payment_ref": "COMISION BANCARIA",
                "amount": -25.50,
            },
        ]
        imap = FakeImapClient([{"txt_content": txt_content}])
        ai = FakeAiClient(movements)
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 2)
        _, created_lines = odoo.created[0]
        self.assertEqual(len(created_lines), 2)
        self.assertGreater(created_lines[0]["amount"], 0)
        self.assertLess(created_lines[1]["amount"], 0)
        self.assertEqual(created_lines[0]["amount"], 1500.00)
        self.assertEqual(created_lines[1]["amount"], -25.50)

    def test_omite_correo_sin_adjunto_txt_sin_crear_lineas_en_odoo(self):
        imap = FakeImapClient([{"txt_content": None}])
        ai = FakeAiClient([])
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 0)
        self.assertEqual(ai.received_markdown, [])
        self.assertEqual(odoo.created, [])

    def test_omite_txt_sin_movimientos_bancarios_sin_crear_lineas_en_odoo(self):
        imap = FakeImapClient([{"txt_content": "Documento informativo sin movimientos"}])
        ai = FakeAiClient([])
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 0)
        self.assertEqual(odoo.created, [])


if __name__ == "__main__":
    unittest.main()
