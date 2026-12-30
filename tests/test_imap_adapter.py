import unittest
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime

from src.imap_adapter import ImapClient


class FakeImapConnection:
    def __init__(self, messages_by_id):
        self._messages_by_id = messages_by_id

    def select(self, mailbox):
        return ("OK", [b"1"])

    def search(self, charset, criterion):
        ids = b" ".join(self._messages_by_id.keys())
        return ("OK", [ids])

    def fetch(self, msg_id, parts):
        raw = self._messages_by_id[msg_id]
        return ("OK", [(b"1 (RFC822)", raw)])


def build_email(
    subject,
    attachment_name=None,
    attachment_body=None,
    maintype="text",
    subtype="plain",
):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "analista@empresa.com"
    msg["To"] = "conciliacion@empresa.com"
    msg.set_content("Estado de cuenta adjunto.")
    if attachment_name and attachment_body is not None:
        payload = (
            attachment_body
            if isinstance(attachment_body, bytes)
            else attachment_body.encode("utf-8")
        )
        msg.add_attachment(
            payload,
            maintype=maintype,
            subtype=subtype,
            filename=attachment_name,
        )
    return msg.as_bytes()


class TestImapAdapter(unittest.TestCase):
    def test_adaptador_imap_descarga_adjunto_txt_de_correos_nuevos(self):
        txt_body = "2026-12-18|REF001|ABONO CLIENTE|1500.00"
        conn = FakeImapConnection(
            {
                b"1": build_email("Banesco TXT", "banesco.txt", txt_body),
                b"2": build_email("Sin adjunto"),
            }
        )
        client = ImapClient(conn)

        messages = client.fetch_new_messages()

        self.assertEqual(
            messages,
            [
                {"txt_content": txt_body},
                {"txt_content": None},
            ],
        )

    def test_imap_client_extracts_pdf_and_txt_attachments_ignoring_other_formats(self):
        txt_body = "2026-12-18|REF001|ABONO CLIENTE|1500.00"
        pdf_bytes = b"%PDF-1.4 banesco statement"
        conn = FakeImapConnection(
            {
                b"1": build_email("Banesco TXT", "banesco.txt", txt_body),
                b"2": build_email(
                    "Banesco PDF",
                    "banesco.pdf",
                    pdf_bytes,
                    maintype="application",
                    subtype="pdf",
                ),
                b"3": build_email(
                    "Imagen ignorada",
                    "comprobante.png",
                    b"\x89PNG",
                    maintype="image",
                    subtype="png",
                ),
            }
        )
        client = ImapClient(conn)

        messages = client.fetch_new_messages()

        self.assertEqual(
            messages,
            [
                {"txt_content": txt_body},
                {"pdf_content": pdf_bytes},
                {"txt_content": None},
            ],
        )

    def test_imap_client_extracts_otp_code_from_recent_filtered_message(self):
        since = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

        def build_otp_email(sender, subject, body, sent_at):
            msg = EmailMessage()
            msg["From"] = sender
            msg["Subject"] = subject
            msg["Date"] = format_datetime(sent_at)
            msg.set_content(body)
            return msg.as_bytes()

        conn = FakeImapConnection(
            {
                b"1": build_otp_email(
                    "seguridad@banesco.com",
                    "Código de verificación",
                    "Su codigo es 111222.",
                    datetime(2026, 12, 30, 11, 55, 0, tzinfo=timezone.utc),
                ),
                b"2": build_otp_email(
                    "otro@spam.com",
                    "Código de verificación",
                    "Su codigo es 999888.",
                    datetime(2026, 12, 30, 12, 1, 0, tzinfo=timezone.utc),
                ),
                b"3": build_otp_email(
                    "seguridad@banesco.com",
                    "Código de verificación BanescOnline",
                    "Su codigo temporal es 482913. No lo comparta.",
                    datetime(2026, 12, 30, 12, 2, 0, tzinfo=timezone.utc),
                ),
            }
        )
        client = ImapClient(conn)

        code = client.fetch_otp_code(
            sender_filter="seguridad@banesco.com",
            subject_filter="Código de verificación",
            since_timestamp=since,
            timeout_seconds=1,
            poll_interval_seconds=0,
        )

        self.assertEqual(code, "482913")

    def test_imap_client_returns_none_when_otp_times_out(self):
        conn = FakeImapConnection({})
        client = ImapClient(conn)

        code = client.fetch_otp_code(
            sender_filter="seguridad@banesco.com",
            subject_filter="Código de verificación",
            timeout_seconds=0,
            poll_interval_seconds=0,
        )

        self.assertIsNone(code)


if __name__ == "__main__":
    unittest.main()
