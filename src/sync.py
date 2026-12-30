from concurrent.futures import ThreadPoolExecutor

from src.markdown import pdf_to_markdown_pages, txt_to_markdown


def _extract_page_movements(ai_client, msg_idx, total_messages, page_idx, total_pages, page_md):
    print(f"[IA] Mensaje {msg_idx}/{total_messages}, pagina {page_idx}/{total_pages}: extrayendo movimientos...", flush=True)
    extracted = ai_client.extract_movements(page_md)
    print(f"[IA] Mensaje {msg_idx}/{total_messages}, pagina {page_idx}/{total_pages}: {len(extracted)} movimiento(s).", flush=True)
    return extracted


def sync_banesco_txt(imap_client, ai_client, odoo_client, journal_id, local_pdf_parser=None):
    total_created = 0
    try:
        messages = imap_client.fetch_new_messages()
    except Exception as exc:
        print(f"[SYNC] Error al consultar origen de extractos ({exc}); se omite este ciclo.", flush=True)
        return 0
    total_messages = len(messages)
    for idx, message in enumerate(messages, start=1):
        pdf_content = message.get("pdf_content")
        if pdf_content:
            movements = []
            if local_pdf_parser is not None:
                try:
                    movements = local_pdf_parser(pdf_content)
                except Exception as exc:
                    print(f"[SYNC] Mensaje {idx}/{total_messages}: parser local fallo ({exc}), usando IA...", flush=True)
                    movements = []
                if movements:
                    print(f"[SYNC] Mensaje {idx}/{total_messages}: parser local extrajo {len(movements)} movimiento(s).", flush=True)
            if not movements:
                print(f"[SYNC] Mensaje {idx}/{total_messages}: convirtiendo PDF a Markdown...", flush=True)
                try:
                    pages = pdf_to_markdown_pages(pdf_content)
                except Exception as exc:
                    print(f"[SYNC] Mensaje {idx}/{total_messages}: PDF invalido omitido ({exc})", flush=True)
                    continue
                total_pages = len(pages)
                print(f"[SYNC] Mensaje {idx}/{total_messages}: {total_pages} pagina(s) extraidas.", flush=True)
                if total_pages:
                    with ThreadPoolExecutor(max_workers=min(3, total_pages)) as executor:
                        results = executor.map(
                            lambda item: _extract_page_movements(
                                ai_client, idx, total_messages, item[0], total_pages, item[1]
                            ),
                            enumerate(pages, start=1),
                        )
                        for extracted in results:
                            movements.extend(extracted)
        else:
            txt_content = message.get("txt_content")
            if not txt_content or not txt_content.strip():
                print(f"[SYNC] Mensaje {idx}/{total_messages}: sin adjunto TXT/PDF, omitido.", flush=True)
                continue
            markdown = txt_to_markdown(txt_content)
            print(f"[IA] Mensaje {idx}/{total_messages} (TXT): extrayendo movimientos...", flush=True)
            movements = ai_client.extract_movements(markdown)
            print(f"[IA] Mensaje {idx}/{total_messages} (TXT): {len(movements)} movimiento(s).", flush=True)
        if not movements:
            print(f"[SYNC] Mensaje {idx}/{total_messages}: sin movimientos validos, omitido.", flush=True)
            continue
        print(f"[ODOO] Mensaje {idx}/{total_messages}: creando {len(movements)} linea(s) en diario {journal_id}...", flush=True)
        odoo_client.create_statement_lines(journal_id, movements)
        total_created += len(movements)
    return total_created
