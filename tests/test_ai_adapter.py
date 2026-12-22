import json
import unittest
from unittest.mock import patch

from src.ai_adapter import AiClient
from src.main import _build_ai_complete_fn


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

    def test_prompt_includes_period_date_and_exclusion_rules(self):
        captured_prompts = []

        def fake_complete(prompt):
            captured_prompts.append(prompt)
            return "[]"

        client = AiClient(complete_fn=fake_complete)
        client.extract_movements("# Estado de cuenta (Página 1)\n\nPeríodo: 11-2026")

        prompt = captured_prompts[0]
        self.assertIn("Período: MM-YYYY", prompt)
        self.assertIn("YYYY-MM-DD", prompt)
        self.assertIn("RESUMEN DE MOVIMIENTOS", prompt)
        self.assertIn("RESUMEN DE SALDOS", prompt)
        self.assertIn("SALDO MES ANTERIOR", prompt)
        self.assertIn("banners", prompt)
        self.assertIn("'.' miles, ',' decimales", prompt)
        self.assertIn("[]", prompt)

    def test_ai_request_uses_zero_temperature_and_parses_compact_json_rows(self):
        captured_payloads = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return json.dumps(
                    {
                        "choices": [
                            {
                                "message": {
                                    "content": '```json\n[["2026-11-01","REF001","ABONO",1500.0],["2026-11-02","REF002","CARGO",-25.5]]\n```'
                                }
                            }
                        ]
                    }
                ).encode("utf-8")

        def fake_urlopen(request, timeout=60):
            captured_payloads.append(json.loads(request.data.decode("utf-8")))
            return FakeResponse()

        complete_fn = _build_ai_complete_fn(
            api_url="https://api.example.com/v1/chat/completions",
            api_key="test-key",
            model="test-model",
        )
        client = AiClient(complete_fn=complete_fn)

        with patch("src.main.urllib.request.urlopen", side_effect=fake_urlopen):
            movements = client.extract_movements("# Estado de cuenta\nPeríodo: 11-2026")

        self.assertEqual(captured_payloads[0]["temperature"], 0)
        self.assertEqual(
            movements,
            [
                {"date": "2026-11-01", "ref": "REF001", "payment_ref": "ABONO", "amount": 1500.0},
                {"date": "2026-11-02", "ref": "REF002", "payment_ref": "CARGO", "amount": -25.5},
            ],
        )

    def test_sync_logs_and_flags_incomplete_or_invalid_ai_json_response(self):
        invalid_responses = [
            None,
            "",
            '[["2026-11-01","REF001","TRUNCADO"',
            '{"error": "unexpected object"}',
        ]
        for bad_response in invalid_responses:
            client = AiClient(complete_fn=lambda _prompt, r=bad_response: r)
            with self.subTest(response=bad_response):
                with self.assertRaises(ValueError):
                    client.extract_movements("# Estado de cuenta")


if __name__ == "__main__":
    unittest.main()
