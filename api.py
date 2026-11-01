from sabis import SDPSession
from dotenv import load_dotenv

config = dotenv_values(".env")
sdp = SDPSession().login(
    username=config['username'],
    password=config['password']
)

sdp.logout()
print(sdp.get_user_info())
