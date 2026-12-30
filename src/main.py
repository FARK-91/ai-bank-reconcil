from datetime import datetime, timezone
import imaplib
import json
import os
import sys
import time
import urllib.request
import xmlrpc.client

from src.ai_adapter import AiClient
from src.banesco_parser import parse_banesco_pdf_movements
from src.banesco_portal import BanescoPortalClient
from src.imap_adapter import ImapClient
from src.odoo_adapter import OdooClient
from src.otp_provider import generate_totp_code
from src.sync import sync_banesco_txt


def _build_ai_complete_fn(api_url, api_key, model):
    def complete(prompt):
        payload = json.dumps(
            {
                "model": model,
                "temperature": 0,
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            api_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
        choice = body["choices"][0]
        content = choice["message"].get("content")
        if content is None:
            raise RuntimeError(
                f"La API de IA devolvio content=None "
                f"(finish_reason={choice.get('finish_reason')}, "
                f"message_keys={list(choice['message'].keys())}, "
                f"refusal={choice['message'].get('refusal')})"
            )
        return content

    return complete


def _connect_imap():
    host = os.environ["IMAP_HOST"]
    port = int(os.environ.get("IMAP_PORT", "993"))
    conn = imaplib.IMAP4_SSL(host, port)
    conn.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
    return conn


def _connect_odoo():
    url = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    user = os.environ["ODOO_USER"]
    password = os.environ["ODOO_PASSWORD"]
    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("No se pudo autenticar contra Odoo v18.0")
    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    return OdooClient(models=models, db=db, uid=uid, password=password)


def _is_truthy(value):
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def parse_security_questions(env):
    raw = (env.get("BANESCO_SECURITY_QUESTIONS") or "").strip()
    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("BANESCO_SECURITY_QUESTIONS debe ser un objeto JSON {pregunta: respuesta}.")
    return parsed


def parse_2fa_settings(env):
    return {
        "method": (env.get("BANESCO_2FA_METHOD") or "").strip().lower(),
        "otp_sender": (env.get("BANESCO_2FA_OTP_SENDER") or "").strip(),
        "otp_subject": (env.get("BANESCO_2FA_OTP_SUBJECT") or "").strip(),
        "timeout_seconds": int(env.get("BANESCO_2FA_TIMEOUT_SECONDS") or "90"),
        "totp_secret": (env.get("BANESCO_2FA_TOTP_SECRET") or "").strip(),
    }


def build_banesco_source(env, imap_factory, portal_factory):
    if _is_truthy(env.get("BANESCO_USE_PORTAL", "false")):
        return portal_factory()
    return imap_factory()


def run_once():
    imap_conn = None

    def _make_imap():
        nonlocal imap_conn
        mailbox = os.environ.get("IMAP_MAILBOX", "INBOX")
        print(f"[IMAP] Conectando a {os.environ['IMAP_HOST']}...", flush=True)
        imap_conn = _connect_imap()
        print(f"[IMAP] Conectado. Buzon: {mailbox}", flush=True)
        return ImapClient(imap_conn, mailbox=mailbox)

    def _make_portal():
        url = os.environ["BANESCO_PORTAL_URL"]
        two_factor = parse_2fa_settings(os.environ)
        provider = None
        if two_factor["method"] == "totp":
            provider = lambda: generate_totp_code(two_factor["totp_secret"])
        elif two_factor["method"] == "email":
            started_at = datetime.now(timezone.utc)

            def _fetch_email_otp():
                conn = _connect_imap()
                try:
                    mailbox = os.environ.get("IMAP_MAILBOX", "INBOX")
                    return ImapClient(conn, mailbox=mailbox).fetch_otp_code(
                        sender_filter=two_factor["otp_sender"],
                        subject_filter=two_factor["otp_subject"],
                        since_timestamp=started_at,
                        timeout_seconds=two_factor["timeout_seconds"],
                    )
                finally:
                    try:
                        conn.logout()
                    except Exception:
                        pass

            provider = _fetch_email_otp
        print(f"[PORTAL] Modo portal activado para Banesco ({url}).", flush=True)
        return BanescoPortalClient(
            portal_url=url,
            username=os.environ["BANESCO_PORTAL_USER"],
            password=os.environ["BANESCO_PORTAL_PASSWORD"],
            security_answers=parse_security_questions(os.environ),
            two_factor_code_provider=provider,
        )

    try:
        source = build_banesco_source(os.environ, _make_imap, _make_portal)
        ai_client = AiClient(
            complete_fn=_build_ai_complete_fn(
                api_url=os.environ["AI_API_URL"],
                api_key=os.environ["AI_API_KEY"],
                model=os.environ["AI_MODEL"],
            )
        )
        print(f"[ODOO] Conectando a {os.environ['ODOO_URL']}...", flush=True)
        odoo_client = _connect_odoo()
        print("[ODOO] Conectado y autenticado.", flush=True)
        journal_id = int(os.environ["ODOO_BANESCO_JOURNAL_ID"])
        created = sync_banesco_txt(
            source,
            ai_client,
            odoo_client,
            journal_id,
            local_pdf_parser=parse_banesco_pdf_movements,
        )
        print(f"[OK] Sync finalizado. Lineas creadas en Odoo: {created}", flush=True)
    finally:
        if imap_conn is not None:
            try:
                imap_conn.logout()
            except Exception:
                pass


def main():
    if "--once" in sys.argv:
        run_once()
        return

    interval = int(os.environ.get("POLL_INTERVAL_SECONDS", "60"))
    while True:
        try:
            run_once()
        except Exception as exc:
            print(f"Error en ciclo de sincronizacion: {exc}", flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()
