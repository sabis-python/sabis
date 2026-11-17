from PIL import Image

from sabis.quizzes.markdown_converter.converter import SABISMarkdownConverter
from sabis.quizzes.markdown_converter.handler import ImageHandler

converter = SABISMarkdownConverter(sub_symbol = "~", sup_symbol="^")

IMAGE_URL = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDWooor80PyA//Z"

def test_css():
    assert converter.convert('<span style="display: none;">none-display-failing</span>') == ""
    assert converter.convert('<span style="font-style: italic;">italic</span>') == "*italic*"
    assert converter.convert('<span style="font-weight:  bold;">bold</span>') == "**bold**"
    assert converter.convert('<span style="text-decoration:line-through;">striked</span>') == "~~striked~~"
    assert converter.convert('<u>g</u>') == "<u>g</u>"

def test_image_handler():
    def new_image_handler(_):
        image = Image.new("RGB", (5,5), (0, 255, 0))
        return image

    new_converter = SABISMarkdownConverter(image_handler = ImageHandler(url_handler = new_image_handler, image_component_dictionary = {}, download = False))
    assert new_converter.convert('<img src="HI.png" width="1" height="1" alt="text"/>') == f'![text]({IMAGE_URL})'
    assert new_converter.convert(f'<img src="{IMAGE_URL}" width="1" height="1" alt="text"/>') == f'![text]({IMAGE_URL})'
