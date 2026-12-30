import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from src.banesco_portal import BanescoPortalClient
from src.otp_provider import generate_totp_code


class FakeDownload:
    def __init__(self, pdf_bytes):
        self._pdf_bytes = pdf_bytes
        self._tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        self._tmp.write(pdf_bytes)
        self._tmp.close()

    def path(self):
        return self._tmp.name


class FakeDownloadContext:
    def __init__(self, download):
        self.value = download

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeLocator:
    def __init__(self, texts=None, page=None, selector=None):
        self._texts = list(texts or [])
        self._page = page
        self._selector = selector

    def count(self):
        return len(self._texts)

    def nth(self, index):
        return FakeLocatorItem(self._texts[index], self._page, self._selector, index)


class FakeLocatorItem:
    def __init__(self, text, page, selector, index):
        self._text = text
        self._page = page
        self._selector = selector
        self._index = index

    def inner_text(self):
        return self._text

    def fill(self, value):
        self._page.actions.append(("fill", f"{self._selector}[{self._index}]", value))


class FakePage:
    def __init__(self, pdf_bytes, questions=None, security_error=False, two_factor=False, two_factor_error=False):
        self.actions = []
        self._pdf_bytes = pdf_bytes
        self.downloads = []
        self._questions = list(questions or [])
        self._security_error = security_error
        self._two_factor = two_factor
        self._two_factor_error = two_factor_error

    def goto(self, url, timeout=30000):
        self.actions.append(("goto", url))

    def fill(self, selector, value):
        self.actions.append(("fill", selector, value))

    def click(self, selector):
        self.actions.append(("click", selector))

    def locator(self, selector):
        if selector == "#lblPrimeraP, #lblSegundaP":
            return FakeLocator(self._questions, self, selector)
        if selector == "#txtPrimeraR, #txtSegundaR":
            return FakeLocator(["" for _ in self._questions], self, selector)
        if selector == "#Informacion1_lblTitulo, .security-error" and self._security_error:
            return FakeLocator(["Respuesta incorrecta"], self, selector)
        if selector == ".two-factor-input, #txtCodigo" and self._two_factor:
            return FakeLocator([""], self, selector)
        if selector == ".two-factor-error" and self._two_factor_error:
            return FakeLocator(["Codigo invalido"], self, selector)
        return FakeLocator([], self, selector)

    def expect_download(self, timeout=30000):
        self.actions.append(("expect_download",))
        download = FakeDownload(self._pdf_bytes)
        self.downloads.append(download)
        return FakeDownloadContext(download)


class FakeBrowser:
    def __init__(self, page):
        self._page = page
        self.closed = False

    def new_page(self):
        return self._page

    def close(self):
        for download in self._page.downloads:
            Path(download.path()).unlink(missing_ok=True)
        self.closed = True


class TestBanescoPortalClient(unittest.TestCase):
    def test_portal_client_logs_in_and_downloads_latest_monthly_statement_pdf(self):
        pdf_bytes = b"%PDF-1.4 latest banesco monthly statement"
        page = FakePage(pdf_bytes)
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertTrue(browser.closed)
        self.assertEqual(page.actions[0], ("goto", "https://www.banesconline.com/mantis/Website/Login.aspx"))
        self.assertIn(("fill", "#txtUsuario", "usuario_demo"), page.actions)
        self.assertIn(("fill", "#txtClave", "clave_demo"), page.actions)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_returns_empty_on_auth_failure_or_missing_statement(self):
        class FailingPage(FakePage):
            def __init__(self, fail_on):
                super().__init__(b"")
                self._fail_on = fail_on

            def click(self, selector):
                if self._fail_on == "auth" and selector == "#bAceptar":
                    raise RuntimeError("Fallo de autenticacion")
                super().click(selector)

            def expect_download(self, timeout=30000):
                if self._fail_on == "missing":
                    raise TimeoutError("Sin estado de cuenta mensual disponible")
                return super().expect_download(timeout=timeout)

        for scenario in ("auth", "missing"):
            page = FailingPage(scenario)
            browser = FakeBrowser(page)

            @contextmanager
            def fake_browser_factory(b=browser):
                try:
                    yield b
                finally:
                    b.close()

            client = BanescoPortalClient(
                portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
                username="usuario_demo",
                password="clave_demo",
                browser_factory=fake_browser_factory,
            )

            with self.subTest(scenario=scenario):
                self.assertEqual(client.fetch_new_messages(), [])
                self.assertTrue(browser.closed)

    def test_portal_client_answers_configured_security_questions_and_downloads_pdf(self):
        pdf_bytes = b"%PDF-1.4 statement after security questions"
        page = FakePage(
            pdf_bytes,
            questions=["  ¿cual es tu ciudad?  ", "¿NOMBRE DE TU MASCOTA?"],
        )
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            security_answers={
                "¿Cuál es tu ciudad?": "Caracas",
                "¿Nombre de tu mascota?": "Max",
            },
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertTrue(browser.closed)
        self.assertIn(("fill", "#txtPrimeraR, #txtSegundaR[0]", "Caracas"), page.actions)
        self.assertIn(("fill", "#txtPrimeraR, #txtSegundaR[1]", "Max"), page.actions)
        self.assertEqual(page.actions.count(("click", "#bAceptar")), 2)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_skips_security_step_when_not_prompted(self):
        pdf_bytes = b"%PDF-1.4 statement without security step"
        page = FakePage(pdf_bytes, questions=[])
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            security_answers={"¿Cuál es tu ciudad?": "Caracas"},
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertNotIn(("click", "#bAceptar"), page.actions[4:])
        self.assertIn(
            ("click", 'a[href="/Mantis/WebSite/EstadoDeCuentaElectronico/Consultar.aspx"]'),
            page.actions,
        )
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_aborts_without_retry_on_unknown_security_question(self):
        page = FakePage(b"%PDF-1.4 unused", questions=["¿Cuál es tu color favorito?"])
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            security_answers={"¿Cuál es tu ciudad?": "Caracas"},
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [])
        self.assertTrue(browser.closed)
        self.assertEqual(
            [a for a in page.actions if a[0] == "goto"],
            [("goto", "https://www.banesconline.com/mantis/Website/Login.aspx")],
        )
        self.assertNotIn(("click", "#bAceptar"), page.actions[4:])
        self.assertNotIn(
            ("click", 'a[href="/Mantis/WebSite/EstadoDeCuentaElectronico/Consultar.aspx"]'),
            page.actions,
        )

    def test_portal_client_aborts_without_retry_when_security_answer_is_rejected(self):
        page = FakePage(
            b"%PDF-1.4 unused",
            questions=["¿Cuál es tu ciudad?"],
            security_error=True,
        )
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            security_answers={"¿Cuál es tu ciudad?": "Valencia"},
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [])
        self.assertTrue(browser.closed)
        self.assertEqual(page.actions.count(("click", "#bAceptar")), 2)
        self.assertNotIn(
            ("click", 'a[href="/Mantis/WebSite/EstadoDeCuentaElectronico/Consultar.aspx"]'),
            page.actions,
        )

    def test_portal_client_completes_2fa_with_email_otp_and_downloads_pdf(self):
        pdf_bytes = b"%PDF-1.4 statement after email otp"
        page = FakePage(pdf_bytes, two_factor=True)
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            two_factor_code_provider=lambda: "482913",
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertIn(("fill", ".two-factor-input, #txtCodigo[0]", "482913"), page.actions)
        self.assertIn(("click", ".two-factor-submit, #btnValidarCodigo"), page.actions)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_skips_2fa_step_when_not_prompted(self):
        pdf_bytes = b"%PDF-1.4 statement without 2fa"
        page = FakePage(pdf_bytes, two_factor=False)
        browser = FakeBrowser(page)
        provider_called = []

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            two_factor_code_provider=lambda: provider_called.append(True) or "482913",
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertEqual(provider_called, [])
        self.assertNotIn(("click", ".two-factor-submit, #btnValidarCodigo"), page.actions)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_completes_2fa_with_totp_and_downloads_pdf(self):
        pdf_bytes = b"%PDF-1.4 statement after totp"
        secret = "JBSWY3DPEHPK3PXP"
        page = FakePage(pdf_bytes, two_factor=True)
        browser = FakeBrowser(page)

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            two_factor_code_provider=lambda: generate_totp_code(secret),
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        fill_actions = [a for a in page.actions if a[0] == "fill" and a[1] == ".two-factor-input, #txtCodigo[0]"]
        self.assertEqual(len(fill_actions), 1)
        self.assertEqual(len(fill_actions[0][2]), 6)
        self.assertTrue(fill_actions[0][2].isdigit())
        self.assertIn(("click", ".two-factor-submit, #btnValidarCodigo"), page.actions)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_skips_2fa_step_when_not_prompted(self):
        pdf_bytes = b"%PDF-1.4 statement without 2fa"
        page = FakePage(pdf_bytes, two_factor=False)
        browser = FakeBrowser(page)
        provider_called = []

        @contextmanager
        def fake_browser_factory():
            try:
                yield browser
            finally:
                browser.close()

        client = BanescoPortalClient(
            portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
            username="usuario_demo",
            password="clave_demo",
            browser_factory=fake_browser_factory,
            two_factor_code_provider=lambda: provider_called.append(True) or "482913",
        )

        messages = client.fetch_new_messages()

        self.assertEqual(messages, [{"pdf_content": pdf_bytes}])
        self.assertEqual(provider_called, [])
        self.assertNotIn(("click", ".two-factor-submit, #btnValidarCodigo"), page.actions)
        self.assertIn(("expect_download",), page.actions)

    def test_portal_client_aborts_without_retry_on_missing_2fa_config_timeout_or_rejection(self):
        scenarios = [
            ("missing_config", None, False, 0),
            ("timeout", lambda: None, False, 0),
            ("rejection", lambda: "123456", True, 1),
        ]
        for name, provider, error_flag, expected_submits in scenarios:
            page = FakePage(b"%PDF-1.4 unused", two_factor=True, two_factor_error=error_flag)
            browser = FakeBrowser(page)

            @contextmanager
            def fake_browser_factory(b=browser):
                try:
                    yield b
                finally:
                    b.close()

            client = BanescoPortalClient(
                portal_url="https://www.banesconline.com/mantis/Website/Login.aspx",
                username="usuario_demo",
                password="clave_demo",
                browser_factory=fake_browser_factory,
                two_factor_code_provider=provider,
            )

            with self.subTest(scenario=name):
                self.assertEqual(client.fetch_new_messages(), [])
                self.assertTrue(browser.closed)
                self.assertEqual(
                    page.actions.count(("click", ".two-factor-submit, #btnValidarCodigo")),
                    expected_submits,
                )
                self.assertNotIn(("expect_download",), page.actions)


if __name__ == "__main__":
    unittest.main()
