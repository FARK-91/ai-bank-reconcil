from contextlib import contextmanager
from pathlib import Path

DEFAULT_SELECTORS = {
    "username": "#txtUsuario",
    "password": "#txtClave",
    "submit": "#bAceptar",
    "statements_menu": "text=Estados de Cuenta",
    "download_latest": "text=Descargar",
}


@contextmanager
def _default_playwright_browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


class BanescoPortalClient:
    def __init__(
        self,
        portal_url,
        username,
        password,
        browser_factory=None,
        selectors=None,
        timeout_ms=30000,
    ):
        self._portal_url = portal_url
        self._username = username
        self._password = password
        self._browser_factory = browser_factory or _default_playwright_browser
        self._selectors = {**DEFAULT_SELECTORS, **(selectors or {})}
        self._timeout_ms = timeout_ms

    def fetch_new_messages(self):
        try:
            with self._browser_factory() as browser:
                page = browser.new_page()
                page.goto(self._portal_url, timeout=self._timeout_ms)
                page.fill(self._selectors["username"], self._username)
                page.fill(self._selectors["password"], self._password)
                page.click(self._selectors["submit"])
                page.click(self._selectors["statements_menu"])
                with page.expect_download(timeout=self._timeout_ms) as download_info:
                    page.click(self._selectors["download_latest"])
                download_path = download_info.value.path()
                pdf_bytes = Path(download_path).read_bytes()
            return [{"pdf_content": pdf_bytes}]
        except Exception as exc:
            print(f"[PORTAL] Error al obtener estado de cuenta de Banesco: {exc}", flush=True)
            return []
