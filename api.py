#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession

config = dotenv_values(".env")
# sdp = SDPSession().login(
#     username = config['USERNAME'],
#     password = config['PASSWORD']
# )
# sdp.save_cookies('./save.txt')
sdp = SDPSession.resume('./save.txt')

sdp.get_current_week()

print(sdp)
