from src.markdown import pdf_to_markdown_pages, txt_to_markdown


def sync_banesco_txt(imap_client, ai_client, odoo_client, journal_id):
    total_created = 0
    for message in imap_client.fetch_new_messages():
        pdf_content = message.get("pdf_content")
        if pdf_content:
            try:
                pages = pdf_to_markdown_pages(pdf_content)
            except Exception:
                continue
            movements = []
            for page_md in pages:
                movements.extend(ai_client.extract_movements(page_md))
        else:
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
