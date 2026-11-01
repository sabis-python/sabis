import functools
import requests

from .account_info import SDPLaterData
from .exceptions import NotLoggedIn
from .login import login
from .utils import get_cookies


def require_auth(func=None, *, require_scid: bool = False):
    # If used with parentheses, func will be None, so we return a partial with the argument pre-filled
    if func is None:
        return functools.partial(require_auth, require_scid=require_scid)

    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if not self.is_logged_in:
            raise NotLoggedIn("You must login before using this function!")

        if require_scid and getattr(self, "scid", None) is None:
            raise Exception("SCID is not defined... Possibly, bugs will occur!")

        return func(self, *args, **kwargs)
    return wrapper

class SDPSession:
    def __init__(self):
        self.is_logged_in = False
        self.scid = None

    def login(self, username: str,  password: str):
        cookies_jar, scid = login(username, password)

        self.cookies_jar = cookies_jar
        self.is_logged_in = True
        self.scid = scid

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

    @require_auth(require_scid = True)
    def get_current_academic_year(self):
        return requests.get(
            "https://sdpres.sabis.net/api/school/currentprevacadyear",
            cookies = self.cookies_jar,
            headers = {'scid': self.scid}
        ).json()[0]
