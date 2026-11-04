from bs4 import BeautifulSoup
from urllib.parse import parse_qs, urlparse

import requests
import html, json, base64

from .exceptions import IncorrectAuthentication
from .utils import get_cookies

LOGIN_URL = "https://digitalplatform.sabis.net/default?src=1"
HOME_URL = "https://digitalplatform.sabis.net/pages/Home"

def _extract_hidden_tokens(content: str):
    soup = BeautifulSoup(content, 'lxml')
    input_elements = soup.find_all('input', attrs = {'type':'hidden'})

    fields = {}
    for input_element in input_elements:
        fields[input_element['name']] = input_element['value']

    return fields



def login(username: str, password: str):
    with requests.Session() as session:
        initial_response = session.get(LOGIN_URL, allow_redirects = True)
        session.cookies.update(get_cookies(initial_response))

        form_data = _extract_hidden_tokens(initial_response.text)
        form_data.update({"Input.Email": username, "Input.Password": password, "Input.RememberMe": False})

        login_response = session.post(
            url = initial_response.url,
            data = form_data,
            cookies = session.cookies,
            allow_redirects = True,
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
        )
        session.cookies.update(get_cookies(login_response))
        if (login_response.url == initial_response.url):
            raise IncorrectAuthentication("Most likely your username and password are incorrect! Truncated Response: " + login_response.text[:200])
        elif '/connect/authorize' in login_response.url:
            pass
        else:
            raise NotImplementedError("Do not know what do... Still need to check this case.")

        auth_fields = _extract_hidden_tokens(login_response.text)
        authorization_response = session.post(
            url = LOGIN_URL,
            data = auth_fields,
            cookies = session.cookies,
            allow_redirects = True,
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
        )
        session.cookies.update(get_cookies(authorization_response))

        assert HOME_URL in authorization_response.url
        return session.cookies
