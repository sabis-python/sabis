from requests.exceptions import HTTPError, Timeout, RequestException
from requests.sessions import Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .utils import get_cookies
from .exceptions import SDPRequestError

TIMEOUT = (10, 30)
RETRIES = 3

class UnifiedSession(Session):
    def __init__(self) -> None:
        super().__init__()

        retries = Retry(total=RETRIES, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
        self.mount("https://", HTTPAdapter(max_retries=retries))
        self.mount("http://", HTTPAdapter(max_retries=retries))

    def request(self, method: str, url: str, *args, **kwargs):
        kwargs.setdefault("timeout", TIMEOUT)

        try:
            response = super().request(method, url, *args, **kwargs)
        except Timeout as exc:
            raise SDPRequestError(f"{method} {url}: timed out after {kwargs['timeout']}s") from exc
        except RequestException as exc:
            raise SDPRequestError(f"{method} {url}: {exc}") from exc

        try:
            response.raise_for_status()
        except HTTPError as exc:
            snippet = (response.text or "").strip()[:300]
            message = f"{method} {url}: HTTP {response.status_code} {response.reason or ''}"
            raise SDPRequestError(f"{message}\n{snippet}" if snippet else message, response) from exc

        self.cookies.update(get_cookies(response))
        return response
