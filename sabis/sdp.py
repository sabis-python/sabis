from datetime import datetime
import functools
from requests.cookies import RequestsCookieJar
from pathlib import Path
from http.cookiejar import LWPCookieJar

from sabis.http import UnifiedSession

from .account_info import SDPInitialData, SDPLaterData
from .exceptions import IncorrectAuthentication, NotLoggedIn
from .login import login
from .oop import QuerySet
from .universal_info import Week
from .menu import Menu

def require_auth(func=None, *, require_data: bool = False):
    # If used with parentheses, func will be None, so we return a partial with the argument pre-filled
    if func is None:
        return functools.partial(require_auth, require_data=require_data)

    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if not self.is_logged_in:
            raise NotLoggedIn("You must login before using this function!")

        if require_data and getattr(self, "sdp_data", None) is None:
            raise AssertionError("SDP Data is not defined... Possibly, bugs will occur!")

        return func(self, *args, **kwargs)
    return wrapper

class SDPSession:
    def __init__(self, fixture_file: Path|None = None):
        self.is_logged_in: bool = False
        self.sdp_data: SDPInitialData|None = None
        self.fixture_file: Path|None = fixture_file
        self.session: UnifiedSession|None = None

    def login(self, username: str,  password: str):
        session: UnifiedSession = login(username, password, self.fixture_file)

        self.session = session
        self.is_logged_in = True

        self.sdp_data = SDPInitialData.from_jwt_key(self.session.cookies.get('l'))
        return self

    def logout(self):
        response = self.session.get(
            'https://digitalplatform.sabis.net/Logout',
            allow_redirects = True
        )

        self.is_logged_in = False

    @require_auth
    def get_user_info(self) -> SDPLaterData:
        return SDPLaterData.from_dict(self.session.get(
            'https://sdpres.sabis.net/api/account',
        ).json())

    @require_auth(require_data = True)
    def get_json(self, url, *args, **kwargs):
        return self.session.get(
            url,
            *args,
            **kwargs,
            headers = {
                'scid': self.sdp_data.school.id,
                'Content-Type': 'application/json'
            }
        ).json()

    @require_auth(require_data = True)
    def post_json(self, url, *args, **kwargs):
        return self.session.post(
            url,
            *args,
            **kwargs,
            headers = {
                'scid': self.sdp_data.school.id,
                'Content-Type': 'application/json'
            }
        ).json()

    def get_current_academic_year(self):
        return self.get_json("https://sdpres.sabis.net/api/school/currentprevacadyear")[0]

    def _handle_subitem(self, menu_item):
        subitems = []
        for subitem in menu_item['SubItems']:
            subitems.append(
                Menu.from_dict(data = subitem, session = self)
            )
        return subitems

    @require_auth(require_data = True)
    def get_menu_items(self) -> QuerySet[Menu]:
        MENU_URL = "https://sdpres.sabis.net/api/module/menuItems?accountId={}&selectedAccountId={}&savedAccountId=true"
        MENU_URL = MENU_URL.format(self.sdp_data.identifier.account_id, self.sdp_data.identifier.account_id)

        menu_items = self.get_json(MENU_URL)

        menus = []
        for menu_item in menu_items:
            if menu_item.get('SubItems', None) is not None:
                subitems = self._handle_subitem(menu_item)
                menus += subitems
            else:
                menus.append(
                    Menu.from_dict(data = menu_item, session = self)
                )

        return QuerySet(menus)

    @require_auth
    def save_cookies(self, path: str|Path):
        resultant_path = Path(path).absolute()
        storable_cookie_jar = LWPCookieJar()
        for cookie in self.session.cookies:
            storable_cookie_jar.set_cookie(cookie)

        storable_cookie_jar.save(str(resultant_path), ignore_discard=True, ignore_expires=True)

    @classmethod
    def resume(cls, path: str|Path, fixture_file: Path|None = None):
        resultant_path = Path(path).absolute()
        cookiejar = LWPCookieJar()
        cookiejar.load(str(resultant_path), ignore_discard=True, ignore_expires=True)

        new_cookie_jar = RequestsCookieJar()
        for cookie in cookiejar:
            new_cookie_jar.set_cookie(cookie)

        new_obj = cls()
        new_obj.is_logged_in = True
        new_obj.session = UnifiedSession(fixture_file = fixture_file)
        new_obj.session.cookies.update(new_cookie_jar)

        new_obj.sdp_data = SDPInitialData.from_jwt_key(new_cookie_jar.get('l'))

        new_obj.get_current_academic_year() # Testing using an authenticated request
        return new_obj

    @classmethod
    def resume_or_login_and_save(cls, path: str|Path, username: str, password: str, fixture_file: Path|None = None):
        path = Path(path)
        try:
            if path.exists():
                obj = cls.resume(path, fixture_file)
            else:
                obj = cls(fixture_file).login(username, password)
        except IncorrectAuthentication:
            obj = cls().login(username, password)

        obj.save_cookies(path)
        return obj


    @require_auth(require_data=True)
    def get_current_week(self):
        current_time = datetime.now().isoformat('T', 'milliseconds')
        TERMS_URL = f"https://sdpres.sabis.net/api/school/terms?day={current_time}&includeCurrentWeek=true"

        response = self.get_json(TERMS_URL)
        return Week.from_dict(response.get('CurrentWeek'))

    @require_auth(require_data=True)
    def get_term_weeks(self, term_number: int = 1):
        TERMS_URL = f"https://sdpres.sabis.net/api/school/allweeksperterms?schoolId={self.sdp_data.school.id}&selectedTerms={term_number}"

        response = self.get_json(TERMS_URL)

        return QuerySet([Week.from_dict(week) for week in response])
