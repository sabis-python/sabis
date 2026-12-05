from bs4 import BeautifulSoup
from sabis.quizzes.components.interactive_text import (
    AnswerTextbox,
    DragDropCollection,
    InteractiveTextComponent,
    TextMethod,
    parse_soup,
)
from sabis.quizzes.markdown_converter.converter import SABISMarkdownConverter, convert_html_to_markdown
from sabis.oop import QuerySet


def _make_textbox(**overrides) -> AnswerTextbox:
    defaults = dict(
        answering_time=1.0,
        correct_answers=["5"],
        id="patata",
        ignored_chars=["+", "#"],
        supports_script_toolbar=True,
        text_method=TextMethod(
            allow_symbols=False,
            char_limit=100,
            input_method="same_as_entry",
            move_cursor=False,
        ),
        weight=5.0,
        is_case_sensitive=True,
    )
    defaults.update(overrides)
    return AnswerTextbox(**defaults)


def test_answer_cleaning():
    box = _make_textbox()

    assert box.clean_response('<script>Testing</script>') == 'Testing'
    assert box.clean_response('<sub>5</sub>') == '<sub>5</sub>'
    assert box.clean_response('<sub></sub>') == ''
    assert box.clean_response('<sub> 5</sub>') == ' <sub>5</sub>'
    assert box.clean_response('<sub> 5 </sub>') == ' <sub>5</sub> '

    assert box.clean_response("hi") == "hi"
    assert box.clean_response("5.00") == "5"
    assert box.clean_response("5.50") == "5.5"

    assert box.clean_response("\u200b5") == "5"


def test_case_sensitivity_and_ignored_chars_and_numbers():
    insensitive = _make_textbox(
        is_case_sensitive=False,
        supports_script_toolbar=False,
        ignored_chars=["x", "xy"],
        correct_answers=["Hello"],
    )
    # Preserves sub/sup regardless of supports_script_toolbar
    assert insensitive.clean_response("H<sub>2</sub>O") == "h<sub>2</sub>o"
    # Sorts ignored_chars longest-first ("xy" removed before "x")
    assert insensitive.clean_response("xyz") == "z"
    # Thousand separators and non-finite numeric strings
    assert insensitive.clean_response("1,000,000") == "1000000"
    assert insensitive.clean_response("inf") == "inf"
    assert insensitive.clean_response("NaN") == "nan"

    insensitive.type("HELLO")
    assert insensitive.is_correct is True

    sensitive = _make_textbox(is_case_sensitive=True, correct_answers=["Hello"])
    sensitive.type("hello")
    assert sensitive.is_correct is False


def test_textbox_type_and_dragdrop():
    tb = _make_textbox(correct_answers=["42"])
    collection = DragDropCollection.from_dict({
        "P_UseOnce": True,
        "P_DragDropObjects": {
            "tok1": {
                "P_ID": "tok1",
                "P_Type": "DragDropObject",
                "P_TypeCode": "ITDD",
                "P_TypeId": "1",
                "P_DragDropType": "DDText",
                "P_Content": "Alpha",
                "P_ImagePath": "",
                "P_ThumbnailWidth": "",
                "P_ThumbnailHeight": "",
                "P_RequiredWidth": "",
                "P_RequiredHeight": "",
                "P_Weight": 2.0,
            }
        },
    })

    html = '<p><span class="wi-response" id="patata"></span> <span class="wi-dragdrop" id="dd1" objectid="tok1"></span></p>'
    soup = parse_soup(html, QuerySet([tb]), collection)

    # Empty typing and multi-node typing do not crash or skip nodes
    tb.type("")
    assert tb.tag.get_text() == ""
    tb.type("5 <sub>2</sub>")
    assert tb.tag.decode_contents() == "5 <sub>2</sub>"

    dd_tag = soup.find("span", class_="wi-dragdrop")
    dd_tag.fill(0)
    assert dd_tag["dropedObjectId"] == "tok1"
    assert dd_tag.selected_dragdrop.id == "tok1"
    assert len(collection.working_tray) == 0
    # Original tokens preserved
    assert len(collection.tokens) == 1
    assert dd_tag.correct_token.id == "tok1"

    conv = SABISMarkdownConverter(show_answer_key=False)
    assert "[Alpha]" in conv.convert_soup(soup)

    collection.reset()
    assert dd_tag.selected_dragdrop is None
    assert "dropedObjectId" not in dd_tag.attrs
    assert len(collection.working_tray) == 1
    assert "[----]" in conv.convert_soup(soup)

    # convert_html_to_markdown wrapper works directly
    assert convert_html_to_markdown("<b>Hi</b>") == "**Hi**"
