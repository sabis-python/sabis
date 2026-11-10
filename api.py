#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession

config = dotenv_values(".env")
sdp = SDPSession.resume_or_login_and_save(
    path = './save.txt',
    username = config['USERNAME'],
    password = config['PASSWORD'],
)
week = sdp.get_all_weeks().get(week_number = 11)

menu = sdp.get_menu_items().get(name__icontains="Exam Prep")
category = menu.get_categories().get(name__icontains="Exam Doc")

quiz = category.get_quizzes(week).first()
session = quiz.resume()
print(session.questions.first().image_url_handler(r"/QuestionFiles/192.168.50.18\Kmykolaich\1899169553_edit/1632935103468/Images/Library/image001481254161.png"))
