from bs4 import Tag
from markdownify import MarkdownConverter

from sabis.quizzes.markdown_converter.handler import ImageHandler

def wrap_html_with_tag(style: str, node: Tag):
    styles = [s for s in style.replace(' ', '').split(';') if s]
    if 'display:none' in styles:
        return ""
    style_mapping = {
        'text-decoration:line-through': 's',
        'text-decoration:underline': 'u',
        'font-weight:bold': 'strong',
        'font-style:italic': 'i'
    }
    for target_style, tag_name in style_mapping.items():
        if target_style in styles:
            styles.remove(target_style)
            node['style'] = ';'.join(styles)
            new_tag = node.new_tag(tag_name)
            new_tag.append(node)
            return new_tag
    return node

class SABISMarkdownConverter(MarkdownConverter):
    def process_tag(self, node: Tag, parent_tags=None):
        style = node.get('style', None)
        if style is not None:
            new_node = wrap_html_with_tag(style, node)
        else:
            new_node = node
        if new_node == "":
            return ""
        return super().process_tag(new_node, parent_tags)

    def convert_u(self, el, text, parent_tags):
        return '<u>' + text + '</u>'

    def convert_img(self, el, text, parent_tags):
        image_handler: ImageHandler|None = self.options.get('image_handler', None)
        if image_handler is None:
            return super().convert_img(el, text, parent_tags)


        src, width, height = el.get('src', ''), el.get('width', None), el.get('height', None)
        width = int(width) if width else None
        height = int(height) if height else None

        new_src = image_handler.handle_image(src, width, height)

        el['src'] = new_src
        return super().convert_img(el, text, parent_tags)

    def convert_span(self, el, text, parent_tags):
        classes = el.get('class', [])
        show_answer_key: bool = self.options.get('show_answer_key', False)

        if 'wi-response' in classes:
            if show_answer_key and el.answer_textbox.correct_answers:
                answer_text = el.answer_textbox.correct_answers[0]
            else:
                answer_text = el.get_text()
            return f'[{answer_text}]'
        elif 'wi-dragdrop' in classes:
            selected = getattr(el, 'selected_dragdrop', None)
            selected_content = selected.to_html() if selected else "----"
            content = el.correct_token.to_html() if show_answer_key else selected_content
            text = self.convert(content)
            return f'[{text}]'
        return text

def convert_html_to_markdown(html: str, **options) -> str:
    return SABISMarkdownConverter(**options).convert(html)
