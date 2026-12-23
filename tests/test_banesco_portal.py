import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from src.banesco_portal import BanescoPortalClient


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


class FakePage:
    def __init__(self, pdf_bytes):
        self.actions = []
        self._pdf_bytes = pdf_bytes
        self.downloads = []

    def goto(self, url, timeout=30000):
        self.actions.append(("goto", url))

    def fill(self, selector, value):
        self.actions.append(("fill", selector, value))

    def click(self, selector):
        self.actions.append(("click", selector))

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


if __name__ == "__main__":
    unittest.main()
