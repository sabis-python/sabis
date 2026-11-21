from urllib.parse import unquote
import re
import html

def clean_text(text: str):
    text = unquote(text, encoding="utf-8", errors="replace")
    text = text.replace("\ufffd", " ").replace('\u200b', '')
    text = re.sub(r'%u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)
    text = html.unescape(text)
    return text.strip()

def collapes_spaces(text: str):
    return re.sub(r'\s+', ' ', text)
