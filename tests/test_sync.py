import threading
import unittest
from unittest.mock import patch

from src.main import build_banesco_source
from src.sync import sync_banesco_txt
from tests.pdf_fakes import FakePdfDocument, FakePdfPage


class FakeSequenceAiClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.received_markdown = []

    def extract_movements(self, markdown):
        self.received_markdown.append(markdown)
        return self._responses.pop(0) if self._responses else []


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

    def test_pipeline_processes_multipage_pdf_per_page_and_creates_all_odoo_statement_lines(self):
        page_1_movements = [
            {
                "date": "2026-11-01",
                "ref": "REF001",
                "payment_ref": "ABONO CLIENTE",
                "amount": 1500.00,
            }
        ]
        page_2_movements = [
            {
                "date": "2026-11-02",
                "ref": "REF002",
                "payment_ref": "COMISION BANCARIA",
                "amount": -25.50,
            }
        ]
        fake_pdf = FakePdfDocument(
            [
                FakePdfPage(
                    text="BANESCO\nPeríodo: 11-2026\nSALDO MES ANTERIOR 1000,00",
                    tables=[[["01", "REF001", "ABONO CLIENTE", "1500,00"]]],
                ),
                FakePdfPage(
                    text="Continuación",
                    tables=[[["02", "REF002", "COMISION BANCARIA", "-25,50"]]],
                ),
            ]
        )
        imap = FakeImapClient([{"pdf_content": b"%PDF-1.4 multipage"}])
        ai = FakeSequenceAiClient([page_1_movements, page_2_movements])
        odoo = FakeOdooClient()

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 2)
        self.assertEqual(len(ai.received_markdown), 2)
        self.assertIn("Período: 11-2026", ai.received_markdown[0])
        self.assertIn("Período: 11-2026", ai.received_markdown[1])
        self.assertEqual(
            odoo.created,
            [(7, page_1_movements + page_2_movements)],
        )

    def test_pipeline_processes_mixed_txt_and_pdf_messages_without_breaking_txt_flow(self):
        txt_content = "2026-12-18|TXT001|PAGO CLIENTE|1500.00"
        txt_movements = [
            {
                "date": "2026-12-18",
                "ref": "TXT001",
                "payment_ref": "PAGO CLIENTE",
                "amount": 1500.00,
            }
        ]
        pdf_movements = [
            {
                "date": "2026-11-01",
                "ref": "PDF001",
                "payment_ref": "COMISION BANCARIA",
                "amount": -25.50,
            }
        ]
        fake_pdf = FakePdfDocument(
            [
                FakePdfPage(
                    text="BANESCO\nPeríodo: 11-2026",
                    tables=[[["01", "PDF001", "COMISION BANCARIA", "-25,50"]]],
                )
            ]
        )
        imap = FakeImapClient(
            [
                {"txt_content": txt_content},
                {"pdf_content": b"%PDF-1.4 single"},
            ]
        )
        ai = FakeSequenceAiClient([txt_movements, pdf_movements])
        odoo = FakeOdooClient()

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 2)
        self.assertEqual(
            ai.received_markdown[0],
            "# Estado de cuenta\n\n"
            "```text\n"
            "2026-12-18|TXT001|PAGO CLIENTE|1500.00\n"
            "```",
        )
        self.assertIn("Período: 11-2026", ai.received_markdown[1])
        self.assertEqual(
            odoo.created,
            [
                (7, txt_movements),
                (7, pdf_movements),
            ],
        )

    def test_pipeline_skips_pdf_without_movements_creating_no_odoo_lines(self):
        fake_pdf = FakePdfDocument(
            [
                FakePdfPage(text="Documento informativo sin movimientos"),
                FakePdfPage(text="Resumen informativo sin transacciones"),
            ]
        )
        imap = FakeImapClient([{"pdf_content": b"%PDF-1.4 info only"}])
        ai = FakeSequenceAiClient([[], []])
        odoo = FakeOdooClient()

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 0)
        self.assertEqual(len(ai.received_markdown), 2)
        self.assertEqual(odoo.created, [])

    def test_pipeline_skips_corrupted_or_unreadable_pdf_and_continues_processing_batch(self):
        valid_txt = "2026-12-18|TXT002|ABONO CLIENTE|500.00"
        valid_movements = [
            {
                "date": "2026-12-18",
                "ref": "TXT002",
                "payment_ref": "ABONO CLIENTE",
                "amount": 500.00,
            }
        ]
        imap = FakeImapClient(
            [
                {"pdf_content": b"not a valid pdf"},
                {"txt_content": valid_txt},
            ]
        )
        ai = FakeAiClient(valid_movements)
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 1)
        self.assertEqual(len(ai.received_markdown), 1)
        self.assertEqual(odoo.created, [(7, valid_movements)])

    def test_sync_processes_pdf_pages_in_parallel_preserving_order(self):
        barrier = threading.Barrier(3, timeout=2.0)

        class ParallelAiClient:
            def extract_movements(self, markdown):
                barrier.wait()
                if "Página 1" in markdown:
                    return [{"date": "2026-11-01", "ref": "R1", "payment_ref": "M1", "amount": 10.0}]
                if "Página 2" in markdown:
                    return [{"date": "2026-11-02", "ref": "R2", "payment_ref": "M2", "amount": 20.0}]
                return [{"date": "2026-11-03", "ref": "R3", "payment_ref": "M3", "amount": 30.0}]

        fake_pdf = FakePdfDocument(
            [
                FakePdfPage(text="Período: 11-2026\nPágina 1"),
                FakePdfPage(text="Página 2"),
                FakePdfPage(text="Página 3"),
            ]
        )
        imap = FakeImapClient([{"pdf_content": b"%PDF-1.4 parallel"}])
        ai = ParallelAiClient()
        odoo = FakeOdooClient()

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            created_count = sync_banesco_txt(imap, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 3)
        self.assertEqual(
            [m["ref"] for m in odoo.created[0][1]],
            ["R1", "R2", "R3"],
        )

    def test_sync_uses_local_parser_first_and_falls_back_to_ai_when_unrecognized(self):
        local_movements = [
            {"date": "2026-11-02", "ref": "LOC1", "payment_ref": "PAGO", "amount": 100.0}
        ]
        ai_movements = [
            {"date": "2026-11-03", "ref": "AI1", "payment_ref": "FALLBACK", "amount": -50.0}
        ]

        def fake_local_parser(pdf_bytes):
            return local_movements if b"banesco" in pdf_bytes else []

        fake_pdf = FakePdfDocument([FakePdfPage(text="Formato desconocido")])
        imap = FakeImapClient(
            [
                {"pdf_content": b"%PDF-1.4 banesco"},
                {"pdf_content": b"%PDF-1.4 unknown"},
            ]
        )
        ai = FakeAiClient(ai_movements)
        odoo = FakeOdooClient()

        with patch("src.markdown.pdfplumber.open", return_value=fake_pdf):
            created_count = sync_banesco_txt(
                imap,
                ai,
                odoo,
                journal_id=7,
                local_pdf_parser=fake_local_parser,
            )

        self.assertEqual(created_count, 2)
        self.assertEqual(len(ai.received_markdown), 1)
        self.assertEqual(
            odoo.created,
            [
                (7, local_movements),
                (7, ai_movements),
            ],
        )

    def test_switch_true_uses_portal_and_loads_movements_into_odoo(self):
        expected_movements = [
            {
                "date": "2026-11-02",
                "ref": "PORTAL001",
                "payment_ref": "ABONO PORTAL",
                "amount": 2500.00,
            }
        ]
        portal_source = FakeImapClient([{"pdf_content": b"%PDF-1.4 portal statement"}])
        ai = FakeAiClient([])
        odoo = FakeOdooClient()

        source = build_banesco_source(
            {"BANESCO_USE_PORTAL": "true"},
            imap_factory=lambda: (_ for _ in ()).throw(AssertionError("No debe usar IMAP")),
            portal_factory=lambda: portal_source,
        )
        created_count = sync_banesco_txt(
            source,
            ai,
            odoo,
            journal_id=7,
            local_pdf_parser=lambda _pdf: expected_movements,
        )

        self.assertEqual(created_count, 1)
        self.assertEqual(ai.received_markdown, [])
        self.assertEqual(odoo.created, [(7, expected_movements)])

    def test_sync_skips_odoo_and_keeps_running_when_portal_fails_or_is_empty(self):
        class BrokenSource:
            def fetch_new_messages(self):
                raise RuntimeError("Portal inaccesible")

        for source in (FakeImapClient([]), BrokenSource()):
            ai = FakeAiClient([])
            odoo = FakeOdooClient()
            with self.subTest(source=type(source).__name__):
                created_count = sync_banesco_txt(source, ai, odoo, journal_id=7)
                self.assertEqual(created_count, 0)
                self.assertEqual(odoo.created, [])

    def test_sync_creates_no_odoo_lines_when_security_validation_fails(self):
        from contextlib import contextmanager
        from src.banesco_portal import BanescoPortalClient

        class _Locator:
            def __init__(self, texts):
                self._texts = texts

            def count(self):
                return len(self._texts)

            def nth(self, index):
                class _Item:
                    def inner_text(self_inner):
                        return self._texts[index]

                    def fill(self_inner, value):
                        pass

                return _Item()

            def fill(self, value):
                pass

            def click(self):
                pass

        class _FailSecurityFrame:
            def locator(self, selector):
                if selector == "#lblPrimeraP, #lblSegundaP":
                    return _Locator(["¿Pregunta no configurada?"])
                return _Locator([])

        class _FailSecurityPage:
            def goto(self, url, timeout=30000):
                pass

            def frame_locator(self, selector):
                return _FailSecurityFrame()

            def click(self, selector):
                pass

        class _Browser:
            def new_page(self):
                return _FailSecurityPage()

        @contextmanager
        def fake_browser_factory():
            yield _Browser()

        portal = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            security_answers={"¿Cuál es tu ciudad?": "Caracas"},
        )
        ai = FakeAiClient([])
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(portal, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 0)
        self.assertEqual(ai.received_markdown, [])
        self.assertEqual(odoo.created, [])

    def test_sync_creates_no_odoo_lines_when_2fa_fails(self):
        from contextlib import contextmanager
        from src.banesco_portal import BanescoPortalClient

        class _Locator:
            def __init__(self, items):
                self._items = items

            def count(self):
                return len(self._items)

            def nth(self, index):
                class _Item:
                    def fill(self_inner, value):
                        pass

                return _Item()

        class _FailTwoFactorPage:
            def goto(self, url, timeout=30000):
                pass

            def fill(self, selector, value):
                pass

            def click(self, selector):
                pass

            def locator(self, selector):
                if selector == ".two-factor-input, #txtCodigo":
                    return _Locator([""])
                return _Locator([])

        class _Browser:
            def new_page(self):
                return _FailTwoFactorPage()

            def close(self):
                pass

        @contextmanager
        def fake_browser_factory():
            browser = _Browser()
            try:
                yield browser
            finally:
                browser.close()

        portal = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            two_factor_code_provider=lambda: None,
        )
        ai = FakeAiClient([])
        odoo = FakeOdooClient()

        created_count = sync_banesco_txt(portal, ai, odoo, journal_id=7)

        self.assertEqual(created_count, 0)
        self.assertEqual(odoo.created, [])


if __name__ == "__main__":
    unittest.main()
