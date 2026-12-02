#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession
from pathlib import Path

from sabis.quizzes.components.interactive_text import InteractiveTextComponent

config = dotenv_values(".env")
sdp = SDPSession.resume_or_login_and_save(
    path = './save.txt',
    username = config['USERNAME'],
    password = config['PASSWORD'],
   # fixture_file = Path("./fixture.yaml")
)
week = sdp.get_term_weeks().get(week_number = 13)

menu = sdp.get_menu_items().get(name__icontains="Exam Prep")
category = menu.get_categories().get(name__icontains="Cou")
quiz = category.get_quizzes().filter(subject__code = 'O', name__icontains = "").first()
print(quiz)
session = quiz.start()


for question in session.questions:
    components = question.get_components()
    for component in components:
        if isinstance(component, InteractiveTextComponent):
            if not component.dragdrop_collection.is_blank:
                print(component.dragdrop_collection)
            print('=================')
