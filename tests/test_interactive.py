
from sabis.quizzes.components.interactive_text import AnswerTextbox, TextMethod


def test_answer_cleaning():
    box = AnswerTextbox(
        answering_time=1.0,
        correct_answers = ["5"],
        id = 'patata',
        ignored_chars = ["+", "#"],
        supports_script_toolbar = True,
        text_method = TextMethod(
            allow_symbols = False,
            char_limit = 100,
            input_method = "same_as_entry",
            move_cursor = False
        ),
        weight = 5.0,
        is_case_insensitive = False
    )

    assert box.clean_response('<script>Testing</script>') == 'Testing'
    assert box.clean_response('<sub>5</sub>') == '<sub>5</sub>'
    assert box.clean_response('<sub></sub>') == ''
    assert box.clean_response('<sub> 5</sub>') == ' <sub>5</sub>'
    assert box.clean_response('<sub> 5 </sub>') == ' <sub>5</sub> '

    assert box.clean_response("hi") == "hi"
    assert box.clean_response("5.00") == "5"
    assert box.clean_response("5.50") == "5.5"

    assert box.clean_response("\u200b5") == "5"
