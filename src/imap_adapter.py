import email
from email import policy
from email.utils import parsedate_to_datetime
import re
import time

OTP_CODE_PATTERN = re.compile(r"\b(\d{4,8})\b")


class ImapClient:
    def __init__(self, connection, mailbox="INBOX"):
        self._connection = connection
        self._mailbox = mailbox

    def fetch_new_messages(self):
        self._connection.select(self._mailbox)
        _, data = self._connection.search(None, "UNSEEN")
        msg_ids = (data[0] or b"").split()
        total = len(msg_ids)
        print(f"[IMAP] Mensajes UNSEEN encontrados en '{self._mailbox}': {total}", flush=True)
        results = []
        for idx, msg_id in enumerate(msg_ids, start=1):
            print(f"[IMAP] Descargando mensaje {idx}/{total} (id={msg_id.decode(errors='replace')})...", flush=True)
            _, fetch_data = self._connection.fetch(msg_id, "(RFC822)")
            raw_bytes = fetch_data[0][1]
            message = email.message_from_bytes(raw_bytes, policy=policy.default)
            attachment = self._extract_statement_attachment(message)
            results.append(attachment)
        return results

    def _extract_statement_attachment(self, message):
        for part in message.iter_attachments():
            filename = (part.get_filename() or "").lower()
            if filename.endswith(".txt"):
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                charset = part.get_content_charset() or "utf-8"
                try:
                    return {"txt_content": payload.decode(charset)}
                except UnicodeDecodeError:
                    return {"txt_content": payload.decode("latin-1")}
            if filename.endswith(".pdf"):
                return {"pdf_content": part.get_payload(decode=True)}
        return {"txt_content": None}

    def fetch_otp_code(
        self,
        sender_filter="",
        subject_filter="",
        since_timestamp=None,
        timeout_seconds=90,
        poll_interval_seconds=2,
    ):
        deadline = time.monotonic() + timeout_seconds
        sender_norm = (sender_filter or "").strip().lower()
        subject_norm = (subject_filter or "").strip().lower()
        while True:
            self._connection.select(self._mailbox)
            _, data = self._connection.search(None, "UNSEEN")
            msg_ids = (data[0] or b"").split()
            for msg_id in reversed(msg_ids):
                _, fetch_data = self._connection.fetch(msg_id, "(RFC822)")
                raw_bytes = fetch_data[0][1]
                message = email.message_from_bytes(raw_bytes, policy=policy.default)
                if since_timestamp is not None:
                    raw_date = message.get("Date")
                    if not raw_date:
                        continue
                    sent_at = parsedate_to_datetime(raw_date)
                    if sent_at < since_timestamp:
                        continue
                sender = (message.get("From") or "").lower()
                subject = (message.get("Subject") or "").lower()
                if sender_norm and sender_norm not in sender:
                    continue
                if subject_norm and subject_norm not in subject:
                    continue
                body = message.get_body(preferencelist=("plain", "html"))
                text = body.get_content() if body is not None else ""
                match = OTP_CODE_PATTERN.search(text)
                if match:
                    return match.group(1)
            if time.monotonic() >= deadline:
                return None
            time.sleep(poll_interval_seconds)
