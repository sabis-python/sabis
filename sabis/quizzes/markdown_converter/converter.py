from markdownify import MarkdownConverter

class SABISMarkdownConverter(MarkdownConverter):
    def process_tag(self, node, parent_tags=None):

        if node.style and ('display: none' in node.style or 'display:none' in node.style):
            return ""
        return super().process_tag(node, parent_tags)

convert_html_to_markdown = SABISMarkdownConverter.convert
