from typing import Any

import requests
from requests.cookies import RequestsCookieJar
from pydantic_core import PydanticUndefined
from pydantic import Field


def wire(name: str, default: Any = PydanticUndefined) -> Any:
    """Field whose validation and serialization key are the same wire key."""
    return Field(default, validation_alias=name, serialization_alias=name)

def require_not_empty_dict(data: Any, cls: type) -> None:
    if not data:
        raise ValueError(f"Input Dictionary to {cls.__name__} must not be blank!")


def get_cookies(response: requests.Response) -> RequestsCookieJar:
    """Given a response, return all cookies as a dict."""
    cookies = response.cookies
    for r in response.history:
        cookies.update(r.cookies)
    return cookies
