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


def pdf_to_markdown_pages(pdf_bytes):
    pages_md = []
    period = None
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            if period is None:
                match = PERIOD_PATTERN.search(text)
                if match:
                    period = match.group(1)

            sections = [f"# Estado de cuenta (Página {index})"]
            if period:
                sections.append(f"Período: {period}")
            if text:
                sections.append(text)
            for table in page.extract_tables() or []:
                if table:
                    sections.append(_table_to_markdown(table))
            pages_md.append("\n\n".join(sections))
    return pages_md
