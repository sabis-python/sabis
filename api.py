#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession

config = dotenv_values(".env")
sdp = SDPSession().login(
    username=config['USERNAME'],
    password=config['PASSWORD']
)

sdp.get_menu_items().first().get_categories()[1].get_documents().first().download_document(
    path = "./idiot.pdf"
)
