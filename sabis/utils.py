import requests 

def get_cookies(response: requests.Response) -> dict:
    """Given a response, return all cookies as a dict."""
    cookies = response.cookies
    for r in response.history:
        cookies.update(r.cookies)  
    return cookies