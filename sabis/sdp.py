import functools  # noqa: EXE002

import requests

from .account_info import SDPLaterData
from .exceptions import NotLoggedIn
from .login import login
from .utils import get_cookies


def require_auth(func):
    @functools.wraps(func)  # Preserves metadata of the original function
    def wrapper(self, *args, **kwargs):
        if not self.is_logged_in:
            raise NotLoggedIn("You must login before using this function!")
        result = func(self, *args, **kwargs)
        return result
    return wrapper


class SDPSession:
    def __init__(self):
        self.is_logged_in = False

    def login(self, username: str,  password: str):
        cookies_jar = login(username, password)

        self.cookies_jar = cookies_jar
        self.is_logged_in = True

        return self

    def logout(self):
        response = requests.get(
            'https://digitalplatform.sabis.net/Logout',
            cookies = self.cookies_jar,
            allow_redirects = True
        )
        self.cookies_jar.update(get_cookies(response))

        self.is_logged_in = False

    @require_auth
    def get_user_info(self):
        return SDPLaterData.from_dict(requests.get(
            'https://sdpres.sabis.net/api/account',
            cookies = self.cookies_jar
        ).json())
