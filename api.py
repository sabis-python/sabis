#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession

config = dotenv_values(".env")
sdp = SDPSession().login(
    username = config['USERNAME'],
    password = config['PASSWORD']
)
# sdp.save_cookies('./save.txt')
# sdp = SDPSession.resume('./save.txt')
weeks = sdp.get_all_weeks()
#

menu = sdp.get_menu_items().get(name__contains="Exam Prep")
category = menu.get_categories().get(name__contains="Exam Doc")
quizzes = category.get_documents()[100].week
print(quizzes)
