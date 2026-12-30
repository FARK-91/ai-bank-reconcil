from contextlib import contextmanager
from pathlib import Path
import unicodedata

DEFAULT_SELECTORS = {
    "iframe": "#ctl00_cp_frmAplicacion",
    "username": "#txtUsuario",
    "password": "#txtClave",
    "submit": "#bAceptar",
    "security_question_label": "#lblPrimeraP, #lblSegundaP",
    "security_answer_input": "#txtPrimeraR, #txtSegundaR",
    "security_submit": "#bAceptar",
    "security_error": "#Informacion1_lblTitulo, .security-error",
    "two_factor_input": ".two-factor-input, #txtCodigo",
    "two_factor_submit": ".two-factor-submit, #btnValidarCodigo",
    "two_factor_error": ".two-factor-error",
    "statements_menu_parent": "#m_11",
    "statements_menu": 'a[href="/Mantis/WebSite/EstadoDeCuentaElectronico/Consultar.aspx"]',
    "month_select": "#ctl00_cp_wz_ddlmes",
    "download_latest": "#ctl00_cp_wz_btnNext",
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
        two_factor_code_provider=None,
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
        self._two_factor_code_provider = two_factor_code_provider

    def _fill(self, target, selector, value):
        if hasattr(target, "fill"):
            target.fill(selector, value)
        else:
            target.locator(selector).fill(value)

    def _click(self, target, selector):
        if hasattr(target, "click"):
            target.click(selector)
        else:
            target.locator(selector).click()

    def _answer_security_questions(self, page):
        labels = page.locator(self._selectors["security_question_label"])
        count = labels.count()
        print(f"[PORTAL] Preguntas de seguridad detectadas: {count}", flush=True)
        if not count:
            return
        questions = [labels.nth(index).inner_text().strip() for index in range(count)]
        missing = [
            q for q in questions if _normalize_question(q) not in self._security_answers
        ]
        if missing:
            for q in missing:
                print(f"[PORTAL] Pregunta no configurada en BANESCO_SECURITY_QUESTIONS: {q!r}", flush=True)
            raise KeyError(f"Pregunta(s) de seguridad no configurada(s): {missing}")
        inputs = page.locator(self._selectors["security_answer_input"])
        for index, question_text in enumerate(questions):
            answer = self._security_answers[_normalize_question(question_text)]
            inputs.nth(index).fill(answer)
        self._click(page, self._selectors["security_submit"])
        if page.locator(self._selectors["security_error"]).count():
            raise RuntimeError("Respuesta de seguridad rechazada por el portal.")

    def _complete_two_factor(self, target):
        if not hasattr(target, "locator"):
            return
        code_input = target.locator(self._selectors["two_factor_input"])
        if not code_input.count():
            return
        if self._two_factor_code_provider is None:
            raise RuntimeError("Metodo 2FA no configurado.")
        code = self._two_factor_code_provider()
        if not code:
            raise RuntimeError("No se recibio codigo 2FA a tiempo.")
        code_input.nth(0).fill(code)
        self._click(target, self._selectors["two_factor_submit"])
        if target.locator(self._selectors["two_factor_error"]).count():
            raise RuntimeError("Codigo 2FA rechazado por el portal.")

    def _resolve_login_target(self, page):
        iframe_selector = self._selectors.get("iframe")
        if iframe_selector and hasattr(page, "frame_locator"):
            return page.frame_locator(iframe_selector)
        return page

    def _select_latest_month(self, page):
        month_selector = self._selectors.get("month_select")
        if not month_selector or not hasattr(page, "locator"):
            return
        month_select = page.locator(month_selector)
        if not month_select.count():
            return
        options = month_select.locator("option")
        values = [
            options.nth(i).get_attribute("value") or ""
            for i in range(options.count())
        ]
        non_empty = [v for v in values if v]
        if non_empty:
            month_select.select_option(non_empty[-1])

    def fetch_new_messages(self):
        try:
            with self._browser_factory() as browser:
                page = browser.new_page()
                page.goto(self._portal_url, timeout=self._timeout_ms)
                target = self._resolve_login_target(page)
                self._fill(target, self._selectors["username"], self._username)
                if hasattr(page, "frame_locator"):
                    self._click(target, self._selectors["submit"])
                    if hasattr(page, "wait_for_load_state"):
                        page.wait_for_load_state("networkidle")
                    if hasattr(page, "frames"):
                        frame_urls = [f.url for f in page.frames]
                        print(f"[PORTAL] Frames tras usuario: {frame_urls}", flush=True)
                        if any("error.aspx" in u.lower() for u in frame_urls):
                            raise RuntimeError("El portal redirigio a Error.aspx; se aborta de inmediato sin reintentos.")
                    self._answer_security_questions(target)
                    self._fill(target, self._selectors["password"], self._password)
                    self._click(target, self._selectors["submit"])
                    if hasattr(page, "wait_for_load_state"):
                        page.wait_for_load_state("networkidle")
                else:
                    self._fill(target, self._selectors["password"], self._password)
                    self._click(target, self._selectors["submit"])
                    self._answer_security_questions(target)
                self._complete_two_factor(target)
                page.click(self._selectors["statements_menu"])
                self._select_latest_month(page)
                with page.expect_download(timeout=self._timeout_ms) as download_info:
                    page.click(self._selectors["download_latest"])
                download_path = download_info.value.path()
                pdf_bytes = Path(download_path).read_bytes()
            return [{"pdf_content": pdf_bytes}]
        except Exception as exc:
            print(f"[PORTAL] Error al obtener estado de cuenta de Banesco: {exc}", flush=True)
            return []
