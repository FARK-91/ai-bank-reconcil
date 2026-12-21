import email
from email import policy


class ImapClient:
    def __init__(self, connection, mailbox="INBOX"):
        self._connection = connection
        self._mailbox = mailbox

    def fetch_new_messages(self):
        self._connection.select(self._mailbox)
        _, data = self._connection.search(None, "UNSEEN")
        msg_ids = data[0].split()
        results = []
        for msg_id in msg_ids:
            _, fetch_data = self._connection.fetch(msg_id, "(RFC822)")
            raw_bytes = fetch_data[0][1]
            message = email.message_from_bytes(raw_bytes, policy=policy.default)
            results.append(self._extract_statement_attachment(message))
        return results

    def _extract_statement_attachment(self, message):
        for part in message.iter_attachments():
            filename = (part.get_filename() or "").lower()
            if filename.endswith(".txt"):
                return {"txt_content": part.get_payload(decode=True).decode("utf-8")}
            if filename.endswith(".pdf"):
                return {"pdf_content": part.get_payload(decode=True)}
        return {"txt_content": None}
