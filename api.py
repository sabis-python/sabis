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
week = sdp.get_all_weeks()
menu = sdp.get_menu_items().get(name__contains="Exam Prep")
category = menu.get_categories().get(name__contains="Exam Doc")
document = category.get_quizzes(week).filter(week__week_number = 9).first()

print(document)
