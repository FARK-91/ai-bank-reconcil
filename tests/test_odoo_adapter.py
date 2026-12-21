import unittest

from src.odoo_adapter import OdooClient


class FakeOdooModels:
    def __init__(self):
        self.calls = []

    def execute_kw(self, db, uid, password, model, method, args):
        self.calls.append((db, uid, password, model, method, args))
        return [101, 102]


class TestOdooAdapter(unittest.TestCase):
    def test_adaptador_odoo_crea_lineas_de_extracto_por_xmlrpc(self):
        models = FakeOdooModels()
        client = OdooClient(models=models, db="odoo_prod", uid=2, password="secret")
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

        ids = client.create_statement_lines(journal_id=7, movements=movements)

        self.assertEqual(ids, [101, 102])
        self.assertEqual(
            models.calls,
            [
                (
                    "odoo_prod",
                    2,
                    "secret",
                    "account.bank.statement.line",
                    "create",
                    [
                        [
                            {
                                "journal_id": 7,
                                "date": "2026-12-18",
                                "ref": "REF001",
                                "payment_ref": "ABONO CLIENTE",
                                "amount": 1500.00,
                            },
                            {
                                "journal_id": 7,
                                "date": "2026-12-18",
                                "ref": "REF002",
                                "payment_ref": "COMISION BANCARIA",
                                "amount": -25.50,
                            },
                        ]
                    ],
                )
            ],
        )


if __name__ == "__main__":
    unittest.main()
