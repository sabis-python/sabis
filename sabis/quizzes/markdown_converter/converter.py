from bs4 import BeautifulSoup, NavigableString, Tag, Comment

from .handler import ImageHandler

WRAPPER_TABLE = {
    'div': ('', '', '\n\n'),
    'p': ('', '', '\n\n'),

    'i': ('', '*', ''),
    'em': ('', '*', ''),

    'strong': ('', '**', ''),
    'b': ('', '**', ''),

    'sub': ('', '~', ''),
    'sup': ('', '^', ''),

    'u': ('<u>', '', '</u>'),
    'ins': ('<u>', '', '</u>'),
}

def detect_none(style: str):
    if style is None:
        return False
    else:
        return 'display:none' in style

def detect_special_css(style: str):
    start_wrapper, end_wrapper = '', ''
    bi_wrapper = ''

    if style is None:
        return start_wrapper, end_wrapper

    if 'line-through' in style:
        bi_wrapper += '~~'
    if 'font-weight: bold' in style or 'font-weight: 700' in style:
        bi_wrapper += '**'
    if 'font-style: italic' in style:
        bi_wrapper += "*"

    if 'underline' in style:
        start_wrapper += '<u>'
        end_wrapper += '</u>'

    return start_wrapper + bi_wrapper, bi_wrapper + end_wrapper

def convert_html_to_markdown(html: str|Tag, handle_image: ImageHandler, isInitial: bool = True) -> str:
    if html == "":
        return ""
    elif isInitial:
        soup: Tag = BeautifulSoup(html.strip(), features = 'lxml').body
    else:
        soup: Tag = html

    markdown_parts = []
    for child in soup.children:
        if isinstance(child, Comment):
            continue
        elif isinstance(child, NavigableString):
            text = str(child).replace('\xa0', ' ')
            markdown_parts.append(text)
            continue
        elif isinstance(child, Tag):
            tag_name = child.name
            inner_markdown = convert_html_to_markdown(child, handle_image, isInitial=False)

            style = child.get('style', None)
            css_start_wrapper, css_end_wrapper = detect_special_css(style)

            if detect_none(style):
                continue

            if tag_name in WRAPPER_TABLE:
                start_wrapper, bi_wrapper, end_wrapper = WRAPPER_TABLE[tag_name]
                start_wrapper, end_wrapper = start_wrapper + bi_wrapper + css_start_wrapper, css_end_wrapper + bi_wrapper + end_wrapper

                leading_space = " " if inner_markdown.startswith(' ') else ''
                trailing_space = ' ' if inner_markdown.endswith(' ') else ''

                markdown_parts.append(f'{leading_space}{start_wrapper}{inner_markdown.strip()}{end_wrapper}{trailing_space}')
            elif tag_name == 'a':
                href = child.get('href')
                if href:
                    markdown_parts.append(f'[{inner_markdown}]({href})')
                else:
                    markdown_parts.append(inner_markdown)
            elif tag_name == 'br':
                markdown_parts.append('\n')
            elif tag_name in ['o:p', 'style', 'script', 'meta']:
                pass
            elif tag_name == "img":
                width, height = (child.get('width', None), child.get('height', None))

                alt, src = child.get('alt', ""), handle_image.handle_image(str(child.get('src')), width, height)
                markdown_parts.append(f'![{alt}]({src})')
            elif tag_name == 'span':
                classes = child.get('class', [])
                start_wrapper, end_wrapper = '', ''

                if 'wi-droplist' in classes or 'wi-response' in classes:
                    start_wrapper += css_start_wrapper + '['
                    end_wrapper += css_end_wrapper + ']'

                markdown_parts.append(f'{start_wrapper}{inner_markdown}{end_wrapper}')

            elif tag_name == 'table':
                thead = child.find('thead')
                random_tr = child.find('tr')
                if not random_tr:
                    markdown_parts.append(f'{inner_markdown.strip()}\n')
                    continue
                cells_in_row = len(random_tr.find_all('td'))

                seperator = '| ----' * cells_in_row + '|'
                header = '' if thead else '| ' * cells_in_row + '|'

                markdown_parts.append(f'{header}\n{seperator}\n{inner_markdown.strip()}\n\n')

            elif tag_name == 'thead':
                random_tr = child.find('tr')
                if not random_tr:
                    markdown_parts.append(f'{inner_markdown.strip()}')
                    continue
                cells_in_row = len(random_tr.find_all('td'))
                seperator = '| ---- ' * cells_in_row + '|'
                markdown_parts.append(f'{inner_markdown.strip()}{seperator}\n')

            elif tag_name == 'tbody':
                markdown_parts.append(f'{inner_markdown.strip()}')
            elif tag_name in ['tr', 'th']:
                markdown_parts.append(f'{inner_markdown.strip()}|')
            elif tag_name == 'td':
               markdown_parts.append(f'|{inner_markdown.strip()}')

            else:
                print('Unhandled tag', tag_name)
                markdown_parts.append(f'{inner_markdown}')

    result =  "".join(markdown_parts)
    if isInitial:
        return result.strip()
    return result
