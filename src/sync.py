from src.markdown import txt_to_markdown


def sync_banesco_txt(imap_client, ai_client, odoo_client, journal_id):
    total_created = 0
    for message in imap_client.fetch_new_messages():
        txt_content = message.get("txt_content")
        if not txt_content:
            continue
        markdown = txt_to_markdown(txt_content)
        movements = ai_client.extract_movements(markdown)
        if not movements:
            continue
        odoo_client.create_statement_lines(journal_id, movements)
        total_created += len(movements)
    return total_created
