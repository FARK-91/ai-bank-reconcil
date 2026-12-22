import io
import re

import pdfplumber

PERIOD_PATTERN = re.compile(r"Per[ií]odo:\s*(\d{2}-\d{4})", re.IGNORECASE)


def txt_to_markdown(txt_content):
    normalized = txt_content.replace("\r\n", "\n").strip()
    return f"# Estado de cuenta\n\n```text\n{normalized}\n```"


def _table_to_markdown(table):
    lines = []
    for row in table:
        cells = [(cell or "").strip() for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _chunk_table(table, max_rows_per_chunk):
    header, data_rows = table[0], table[1:]
    if len(data_rows) <= max_rows_per_chunk:
        return [table]
    return [
        [header] + data_rows[i : i + max_rows_per_chunk]
        for i in range(0, len(data_rows), max_rows_per_chunk)
    ]


def pdf_to_markdown_pages(pdf_bytes, max_rows_per_chunk=40):
    pages_md = []
    period = None
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            if period is None:
                match = PERIOD_PATTERN.search(text)
                if match:
                    period = match.group(1)

            tables = [table for table in (page.extract_tables() or []) if table]
            base_sections = [f"# Estado de cuenta (Página {index})"]
            if period:
                base_sections.append(f"Período: {period}")
            if tables:
                chunked_tables = []
                for table in tables:
                    chunked_tables.extend(_chunk_table(table, max_rows_per_chunk))
                for chunk in chunked_tables:
                    pages_md.append("\n\n".join(base_sections + [_table_to_markdown(chunk)]))
            else:
                if text:
                    base_sections.append(text)
                pages_md.append("\n\n".join(base_sections))
    return pages_md
