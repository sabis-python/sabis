from sabis import SDPSession
from dotenv import dotenv_values

config = dotenv_values(".env")
sdp = SDPSession().login(
    username=config['USERNAME'],
    password=config['PASSWORD']
)

print(sdp.get_current_academic_year())
