from pathlib import Path

from requests import Response
from requests.cookies import RequestsCookieJar
from requests.exceptions import HTTPError, Timeout, RequestException
from requests.sessions import Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .exceptions import IncorrectAuthentication, SDPRequestError
import vcr

TIMEOUT = (10, 30)
RETRIES = 3

def get_cookies(response: Response) -> RequestsCookieJar:
    """Given a response, return all cookies as a dict."""
    cookies = response.cookies
    for r in response.history:
        cookies.update(r.cookies)
    return cookies

class UnifiedSession(Session):
    def __init__(self, fixture_file: Path|None = None) -> None:
        super().__init__()

        retries = Retry(total=RETRIES, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
        self.mount("https://", HTTPAdapter(max_retries=retries))
        self.mount("http://", HTTPAdapter(max_retries=retries))

        self.fixture_file: Path|None = fixture_file

    def request(self, method: str, url: str, *args, **kwargs):
        kwargs.setdefault("timeout", TIMEOUT)

        try:
            if self.fixture_file:
                with vcr.use_cassette(self.fixture_file, record_mode = "all"):
                    response = super().request(method, url, *args, **kwargs)
            else:
                response = super().request(method, url, *args, **kwargs)

        except Timeout as exc:
            raise SDPRequestError(f"{method} {url}: timed out after {kwargs['timeout']}s") from exc
        except RequestException as exc:
            raise SDPRequestError(f"{method} {url}: {exc}") from exc

        if response.status_code == 401:
            raise IncorrectAuthentication(f"{method} {url}: Unauthorized with message {response.text}")

        try:
            response.raise_for_status()
        except HTTPError as exc:
            snippet = (response.text or "").strip()[:300]
            message = f"{method} {url}: HTTP {response.status_code} {response.reason or ''}"
            raise SDPRequestError(f"{message}\n{snippet}" if snippet else message, response) from exc

        self.cookies.update(get_cookies(response))


        return response
