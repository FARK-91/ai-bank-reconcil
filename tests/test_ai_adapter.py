import json
import unittest

from src.ai_adapter import AiClient


class TestAiAdapter(unittest.TestCase):
    def test_adaptador_ia_extrae_movimientos_desde_markdown(self):
        captured_prompts = []
        raw_response = json.dumps(
            [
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
        )

        def fake_complete(prompt):
            captured_prompts.append(prompt)
            return raw_response

        markdown = (
            "# Estado de cuenta\n\n"
            "```text\n"
            "2026-12-18|REF001|ABONO CLIENTE|1500.00\n"
            "2026-12-18|REF002|COMISION BANCARIA|-25.50\n"
            "```"
        )
        client = AiClient(complete_fn=fake_complete)

        movements = client.extract_movements(markdown)

        self.assertEqual(len(captured_prompts), 1)
        self.assertIn(markdown, captured_prompts[0])
        self.assertEqual(
            movements,
            [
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
            ],
        )


if __name__ == "__main__":
    unittest.main()
