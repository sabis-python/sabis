import base64
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image
from io import BytesIO

url = "https://example.com/image.jpg"
response = requests.get(url, stream=True)

if response.status_code == 200:
    # Open image directly from the raw response stream
    img = Image.open(response.raw)


class ImageHandler:
    def __init__(self, url_handler: Callable, image_component_dictionary: dict|None = None):
        self.url_returner = url_handler

        if not image_component_dictionary:
            self.image_dictionary = {}
        else:
            self.image_dictionary = image_component_dictionary

    def handle_image(self, url: str, width: int|None = None, height: int|None = None):
        if url.startswith('data'):
            image = self.read_data_uri(url)
        else:
            image_path = self.get_image_name(url)
            image_path = self.image_dictionary.get(image_path, image_path)

            image_url = self.url_returner(image_path)
            image = self.download(image_url)

        image = self.regularize_image_mode(image)

        if width and height:
            image = self.resize(image, width, height)

        return self.convert_to_data_uri(image)

    def regularize_image_mode(self, image: Image.Image) -> Image.Image:
        if image.has_transparency_data:
            white_bg = Image.new("RGBA", image.size, "WHITE")
            image = Image.alpha_composite(white_bg, image)

        return image.convert('RGB')


    def get_image_name(self, url: str) -> str:
        parsed_input_path = Path(urlparse(url).path)
        return f'{parsed_input_path.stem}{parsed_input_path.suffix.lower()}'

    def download(self, url: str) -> Image.Image:
        response = requests.get(url)
        response.raise_for_status()

        buffer = BytesIO()
        for chunk in response.iter_content(chunk_size=128):
            buffer.write(chunk)

        format = response.headers.get('Content-Type', None)
        format = format.lower().removeprefix('image/') if format else format

        formats = [format] if format else format
        return Image.open(buffer, formats = formats)

    def resize(self, image: Image.Image, width: int, height: int) -> Image.Image:
        return image.resize((width, height))

    def convert_to_data_uri(self, image: Image.Image) -> str:
        buffer = BytesIO()
        image.save(buffer, format="JPEG")
        data = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return f"data:image/jpeg;base64,{data}"
