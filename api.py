#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession

config = dotenv_values(".env")
sdp = SDPSession().login(
    username = config['USERNAME'],
    password = config['PASSWORD']
)
#.resume('./save.txt')
