import unittest
from email.message import EmailMessage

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


if __name__ == "__main__":
    unittest.main()
