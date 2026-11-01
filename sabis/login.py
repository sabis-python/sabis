from bs4 import BeautifulSoup

import requests
import html, json, base64

from .exceptions import IncorrectAuthentication
from .utils import get_cookies

LOGIN_URL = "https://sdpauth.sabis.net/login"

      
def _extract_model_json(page_content: str):
    soup = BeautifulSoup(page_content, features="lxml")
    script_value = json.loads(html.unescape(soup.find("script", id = "modelJson").text))
    return script_value

def _upgrade_session(session, login_response_content: str):
    soup = BeautifulSoup(login_response_content, 'lxml')
    input_elements = soup.find_all('input', attrs = {'type':'hidden'})
    
    fields = {}
    for input_element in input_elements:
        fields[input_element['name']] = input_element['value']
    
    home_response = session.post(
        "https://digitalplatform.sabis.net/default?src=1",
        data = fields,
        allow_redirects = True
    )
    session.cookies.update(get_cookies(home_response))
    
    jwt_payload = fields['access_token'].split('.')[1]
    return json.loads(base64.b64decode(jwt_payload + '==').decode())


def login(username: str, password: str):
    with requests.Session() as session:
        initial_response = session.get(LOGIN_URL, allow_redirects = True)
        session.cookies.update(get_cookies(initial_response))
        
        script_value = _extract_model_json(initial_response.text)
        idsrv_xsrf = script_value['antiForgery']['value']
        
        login_response = session.post(
            url = initial_response.url,
            data = {
                "username": username,
                "password": password,
                "idsrv.xsrf": idsrv_xsrf,
            },
            cookies = session.cookies,
            allow_redirects = True,
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
        )
        session.cookies.update(get_cookies(login_response))
                    
        if login_response.url != initial_response.url:
            initial_data = _upgrade_session(session, login_response.text)
            
            return session.cookies, initial_data
        
        error = _extract_model_json(login_response.text)['errorMessage']
        match error:
            case 'The Username and/or Password you entered is incorrect.':
                raise IncorrectAuthentication(error)