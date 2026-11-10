from urllib.parse import unquote
import re

def clean_text(text):
    text = unquote(text, encoding="utf-8", errors="replace")
    text = text.replace("\ufffd", " ")
    text = re.sub(r'%u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)
    return text.strip()
