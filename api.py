from sabis import SDPSession
from pathlib import Path
from dotenv import dotenv_values

config = dotenv_values(".env")
sdp = SDPSession().login(
    username=config['USERNAME'],
    password=config['PASSWORD']
)
