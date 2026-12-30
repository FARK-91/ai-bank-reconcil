from contextlib import contextmanager
from pathlib import Path
import unicodedata

DEFAULT_SELECTORS = {
    "login_iframe": "#ctl00_cp_frmAplicacion",
    "username": "#txtUsuario",
    "password": "#txtClave",
    "submit": "#bAceptar",
    "security_question_label": "#lblPrimeraP, #lblSegundaP",
    "security_answer_input": "#txtPrimeraR, #txtSegundaR",
    "security_submit": "#bAceptar",
    "security_error": ".security-error",
    "statements_menu": "text=Estados de Cuenta",
    "download_latest": "text=Descargar",
}


def _normalize_question(text):
    decomposed = unicodedata.normalize("NFKD", text or "")
    no_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(no_accents.lower().split())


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
        security_answers=None,
    ):
        self._portal_url = portal_url
        self._username = username
        self._password = password
        self._browser_factory = browser_factory or _default_playwright_browser
        self._selectors = {**DEFAULT_SELECTORS, **(selectors or {})}
        self._timeout_ms = timeout_ms
        self._security_answers = {
            _normalize_question(q): a for q, a in (security_answers or {}).items()
        }

    def _answer_security_questions(self, frame):
        labels = frame.locator(self._selectors["security_question_label"])
        count = labels.count()
        if not count:
            return
        inputs = frame.locator(self._selectors["security_answer_input"])
        for index in range(count):
            question_text = labels.nth(index).inner_text()
            answer = self._security_answers[_normalize_question(question_text)]
            inputs.nth(index).fill(answer)
        frame.locator(self._selectors["security_submit"]).click()
        if frame.locator(self._selectors["security_error"]).count():
            raise RuntimeError("Respuesta de seguridad rechazada por el portal.")

    def fetch_new_messages(self):
        try:
            with self._browser_factory() as browser:
                page = browser.new_page()
                page.goto(self._portal_url, timeout=self._timeout_ms)
                frame = page.frame_locator(self._selectors["login_iframe"])
                frame.locator(self._selectors["username"]).fill(self._username)
                frame.locator(self._selectors["submit"]).click()
                frame.locator(self._selectors["password"]).fill(self._password)
                frame.locator(self._selectors["submit"]).click()
                self._answer_security_questions(frame)
                page.click(self._selectors["statements_menu"])
                with page.expect_download(timeout=self._timeout_ms) as download_info:
                    page.click(self._selectors["download_latest"])
                download_path = download_info.value.path()
                pdf_bytes = Path(download_path).read_bytes()
            return [{"pdf_content": pdf_bytes}]
        except Exception as exc:
            print(f"[PORTAL] Error al obtener estado de cuenta de Banesco: {exc}", flush=True)
            return []
