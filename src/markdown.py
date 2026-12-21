def txt_to_markdown(txt_content):
    normalized = txt_content.replace("\r\n", "\n").strip()
    return f"# Estado de cuenta\n\n```text\n{normalized}\n```"
