import json
from unittest.mock import MagicMock

from sabis.oop import QuerySet
from sabis.quizzes.components import component_factory
from sabis.quizzes.components.content_block import ContentBlockComponent
from sabis.quizzes.components.multiple_choice import MultipleChoiceComponent
from sabis.quizzes.decoder import decode_versions_xml
from sabis.quizzes.question import Question
from sabis.quizzes.student_answer import SubpartsData


def _make_mc_data(credit_rule: str = "full", weight: str = "1.5") -> dict:
    return {
        "P_ID": "mc_1",
        "P_Type": "MultipleChoice",
        "P_TypeId": 2,
        "P_TypeCode": "MC",
        "P_ParentID": "parent_1",
        "P_GivenContent": "<p>Pick one</p>",
        "P_ShuffleInPreview": False,
        "P_Weight": weight,
        "P_AnsweringTime": "30.5",
        "PartSettings": {
            "CorrectionCreditRule": credit_rule,
            "RestrictedAnswers": credit_rule == "full",
        },
        "P_ChoicesCollection": [
            {"P_ID": "c0", "P_IsAnswerKey": False, "P_Content": "Wrong", "P_Weight": "0.000"},
            {"P_ID": "c1", "P_IsAnswerKey": True, "P_Content": "Right 1", "P_Weight": "1.000"},
            {"P_ID": "c2", "P_IsAnswerKey": True, "P_Content": "Right 2", "P_Weight": "2.000"},
        ],
        "OrderedChoicesCollection": [0, 1, 2],
    }


def _make_cb_data(p_content=None) -> dict:
    data = {
        "P_ID": "cb_1",
        "P_Type": "ContentBlock",
        "P_TypeId": 1,
        "P_TypeCode": "CB",
        "P_ParentID": "parent_0",
    }
    if p_content is not None:
        data["P_Content"] = p_content
    return data


def _make_question() -> Question:
    sdp_session = MagicMock()
    sdp_session.sdp_data.identifier.account_id = "acc_1"
    quiz_session = MagicMock()
    quiz_session.quiz.id = 10
    quiz_session.session_type = 1
    quiz_session.session_status = 1
    quiz_session.id = 20
    quiz_session.access_key = "sess_key"
    quiz_session.question_access_key = "q_key"

    q = Question.from_dict({
        "QuestionNumber": "123",
        "QuestionVersion": "2",
        "QuestionId": 999,
        "IsAnsweredInRetake": False,
        "QuizQuestionId": "qq_999",
        "QuestionModifiedDate": "2026-01-01T00:00:00",
        "StudyLanguage": "en",
        "SupportingLanguages": None,
        "QuestionPathExtension": "ext",
        "QuestionRootPath": "https://cdn.example.com/q/123",
        "VersionContentPath": "VersionContent.xml",
    })
    q.sdp_session = sdp_session
    q.quiz_session = quiz_session
    return q


def test_mc_subparts_and_selection():
    q = _make_question()

    # Full credit mode: single ElementData inside SubpartsData (never PartData)
    mc_full = MultipleChoiceComponent.from_dict(_make_mc_data("full", weight="2.5"), parent_question=q)
    assert mc_full.weight == 2.5
    assert mc_full.answering_time == 30.5
    assert mc_full.correct_answer_indexes == {1, 2}
    assert mc_full.supports_values is True

    # Iterable selection works for lists, generators, and Choice objects
    mc_full.select([])
    assert mc_full.selected_indexes == set()
    mc_full.select(iter([1, 2]))
    assert mc_full.selected_indexes == {1, 2}

    res_full = mc_full.result
    assert isinstance(res_full.component_data, SubpartsData)
    assert res_full.is_correct == 1
    assert res_full.component_data.get("earned_weight_at_original", detailed=True) == [2.5]

    mc_full.clear()
    mc_full.select([mc_full.choices[0], mc_full.choices[1]])
    assert mc_full.selected_indexes == {0, 1}
    assert mc_full.result.is_correct == 0

    # Partial credit mode: emits an ElementData per answer key in P_AnswersList
    mc_partial = MultipleChoiceComponent.from_dict(_make_mc_data("partial"), parent_question=q)
    mc_partial.select([1])
    res_partial = mc_partial.result
    assert isinstance(res_partial.component_data, SubpartsData)
    assert res_partial.component_data.get("correct_as_num", detailed=True) == [1, 0]
    assert res_partial.component_data.get("total_earned_weight", detailed=True) == [1.0, 0.0]
    assert mc_partial.max_weight == 3.0


def test_content_block_and_question_submission():
    q = _make_question()
    cb_list = ContentBlockComponent.from_dict(
        _make_cb_data([{"id": "tab_1", "Content": "<p>Prompt</p>"}]),
        parent_question=q,
    )
    cb_str = ContentBlockComponent.from_dict(_make_cb_data("<p>Plain</p>"), parent_question=q)
    cb_missing = ContentBlockComponent.from_dict(_make_cb_data(), parent_question=q)
    assert cb_list.result is None
    assert "Prompt" in cb_list.to_html()
    assert "Plain" in cb_str.to_html()
    assert cb_missing.to_html() == ""

    mc = component_factory(_make_mc_data("partial"), parent_question=q, student_answer=None)
    mc.select([1])
    q.components = QuerySet([cb_list, mc])
    q._loaded = True

    sa = q.get_student_answer()
    # ContentBlock counted in NumberOfParts, excluded from PartsResults
    assert sa.component_count == 2
    assert len(sa.component_results) == 1
    assert sa.is_half_answered is False
    assert sa.is_partially_answered is True

    q.answer_question(questionTime=12.5, spentTime=4)
    q.sdp_session.post_json.assert_called_once()
    url, kwargs = q.sdp_session.post_json.call_args[0][0], q.sdp_session.post_json.call_args[1]
    payload = kwargs["json"]
    assert url == "https://sdpsessionplayer.sabis.net/api/quizzes?"
    assert payload["QuestionGrade"] == 1.0
    assert payload["TotalGrade"] == 3.0
    assert payload["PartiallyAnswered"] is True
    assert payload["QuestionTotalTime"] == 12.5
    assert payload["QuestionAttachmentInfo"] == []
    assert json.loads(payload["StudentAnswer"])["NumberOfParts"] == 2

    # Unanswered question calls resetQuestion?
    q.sdp_session.post_json.reset_mock()
    mc.clear()
    q.answer_question(questionTime=5, spentTime=2)
    reset_url = q.sdp_session.post_json.call_args[0][0]
    reset_payload = q.sdp_session.post_json.call_args[1]["json"]
    assert reset_url == "https://sdpsessionplayer.sabis.net/api/quizzes/resetQuestion?"
    assert reset_payload["QuizQuestionId"] == 999

    # image_url_handler uses forward slashes
    assert q.image_url_handler("pic.png") == "https://cdn.example.com/q/123/Images/Library/pic.png?q_key"
    assert "Prompt" in q.to_markdown()
    assert "Pick one" in q.to_markdown()


def test_decode_versions_xml_booleans_and_get_current_version():
    xml = b"""\xef\xbb\xbf<Question>
      <QuestionHeader>
        <qh_Description>Sample Question</qh_Description>
        <qh_QuestionType>1</qh_QuestionType>
      </QuestionHeader>
      <Version>
        <v_VersionNumber>2</v_VersionNumber>
        <v_VersionTitle>V2</v_VersionTitle>
        <v_VersionDirection>ltr</v_VersionDirection>
        <v_PartsDependent>false</v_PartsDependent>
        <v_StepByStep>True</v_StepByStep>
      </Version>
    </Question>"""

    desc, qtype, versions = decode_versions_xml(xml)
    assert desc == "Sample Question"
    assert qtype == 1
    assert len(versions) == 1
    v = versions[0]
    assert v.number == 2
    assert v.parts_dependent is False
    assert v.step_by_step is True
    assert v.folder_id == "QuestionFiles"

    q = _make_question()
    q.versions = versions
    assert q.get_current_version() == v
