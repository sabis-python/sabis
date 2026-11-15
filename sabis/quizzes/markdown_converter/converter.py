from markdownify import MarkdownConverter

class SABISMarkdownConverter(MarkdownConverter):
    def process_tag(self, node, parent_tags=None):
        print(node)
        return super().process_tag(node, parent_tagss)

convert_html_to_markdown = SABISMarkdownConverter().convert
