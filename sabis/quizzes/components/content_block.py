from __future__ import annotations

from .component import Component
from ..decode_utils import clean_text

class ContentBlockComponent(Component):
    content: list[str] = []

    @property
    def supports_values(self):
        return True

    def parse(self):
        for content in self.P_Content:
            self.content.append(f'<div id="{content['id']}">{clean_text(content['Content'])}</div>')

    def to_html(self):
        return ''.join(self.content)
