#!/usr/bin/env python3)
from dotenv import dotenv_values
from sabis import SDPSession
from pathlib import Path

config = dotenv_values(".env")
sdp = SDPSession.resume_or_login_and_save(
    path = './save.txt',
    username = config['USERNAME'],
    password = config['PASSWORD'],
    fixture_file = Path("./fixture.yaml")
)
week = sdp.get_term_weeks().get(week_number = 12)

menu = sdp.get_menu_items().get(name__icontains="Exam Prep")
category = menu.get_categories().get(name__icontains="Course Practice")
quiz = category.get_quizzes().filter(subject__code = 'E').first()

session = quiz.resume()

for question in session.questions:
    components = question.get_components()
    for component in components:
        print(component.given_content)
        for index, choice in enumerate(component.choices):
            print(choice.content)
            if input("Select? (y/n): ") == 'y':
                component.select(choice)

    question.answer_question(10)
