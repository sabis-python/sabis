from sabis.quizzes.student_answer import (
    CORRECT_FEEDBACK,
    WRONG_FEEDBACK,
    ComponentResults,
    ElementData,
    StudentAnswer,
    SubpartsData,
)


TEST_OBJ = {"Correct":1,"PartsCorrection":[1],"PartsWeight":[1],"PartsWeightCalculated":[0.6],"PartsPhaseWeight":[0.6],"PartsDetailedCorrection":[[1]],"PartsDetailedWeight":[[1]],"RetakesWeight":[{"retakeNumber":0,"retakePercentage":100,"DetailedWeightCalculated":[[0]]},{"retakeNumber":1,"retakePercentage":60,"DetailedWeightCalculated":[[0.6]]}],"PartsDetailedWeightCalculated":[[0.6]],"PartsDetailedPhaseWeight":[[0.6]],"DisabledPartsDetailed":[[0]],"PartsTypeCode":[["MC"]],"Feedback":"<font color=Green> Correct Answer(s)!<span class='checkmark'>✔</span></font>","QuestionAnswered":True,"HalfAnswered":False,"PartsResults":{
    "mc_el_MultipleChoice901711":{
        "Correct":1,"Submitted":False,"LoadedPart":"mc_el_MultipleChoice901711","StudentAnswer":{"studentSelection":[2],"OrderedChoices":[0,1,4,2,3]},"Answered":True,"VisitedRetakes":[],"RetakeListIteration":1,"RetakeStudentAnswer":[4],"Index":0,"PartRetakeIndex":-1,"ComponentType":"MultipleChoice"
    }
},"NumberOfParts":2,"TotalCorrectAnswersWeight":1,"TotalCorrectAnswersWeightCalculated":0.6,"_Number":"1899152335"}


def _make_mc_result(component_id: str, correct: bool, answered: bool, submitted: bool = False) -> ComponentResults:
    return ComponentResults(
        component_id=component_id,
        component_type="MultipleChoice",
        is_submitted=submitted,
        student_answer={"studentSelection": [0] if answered else [], "OrderedChoices": [0, 1]},
        is_answered=answered,
        is_correct=int(correct),
        component_data=SubpartsData([
            ElementData(
                correct=correct,
                current_earned_weight=1.0 if correct else 0.0,
                earned_weight_at_original=1.0 if correct else 0.0,
                total_earned_weight=1.0 if correct else 0.0,
                disabled=submitted,
                type_code="MC",
            )
        ]),
    )


def test_serialization():
    obj = ComponentResults(
        component_id = "mc_el_MultipleChoice901711",
        component_type = "MultipleChoice",
        is_submitted = False,
        student_answer = {"studentSelection":[2],"OrderedChoices":[0,1,4,2,3]},
        retake_list_iteration = 1,
        retake_student_answer = [4],
        is_answered = True,
        is_correct = True,

        component_data = SubpartsData([ElementData(
            correct = True,
            current_earned_weight = 0.6,
            earned_weight_at_original = 1,
            total_earned_weight = 0.6,
            disabled = False,
            type_code = "MC"
        )])
    )

    assert obj.to_dict(index = 0) == TEST_OBJ['PartsResults']['mc_el_MultipleChoice901711']

    student_answer = StudentAnswer(
        component_count = 2,
        question_number = "1899152335",
        component_results = [obj],
        retakes_weight = [{"retakeNumber":0,"retakePercentage":100,"DetailedWeightCalculated":[[0]]},{"retakeNumber":1,"retakePercentage":60,"DetailedWeightCalculated":[[0.6]]}]
    )

    assert student_answer.to_dict() == TEST_OBJ


def test_validation():
    obj = StudentAnswer.from_dict(TEST_OBJ)

    assert TEST_OBJ == obj.to_dict()


def test_empty_and_partial_states():
    assert SubpartsData([]).get("correct", detailed=False) is False

    empty = StudentAnswer(component_count=0, question_number="1", component_results=[])
    assert empty.is_correct is False
    assert empty.is_question_answered is False
    assert empty.is_half_answered is False
    assert empty.feedback == WRONG_FEEDBACK

    # Two parts: both correct -> single CORRECT_FEEDBACK
    both_right = StudentAnswer(
        component_count=2,
        question_number="2",
        component_results=[_make_mc_result("p1", True, True), _make_mc_result("p2", True, True)],
    )
    assert both_right.is_correct is True
    assert both_right.is_half_answered is False
    assert both_right.is_partially_answered is False
    assert both_right.feedback == CORRECT_FEEDBACK

    # Two parts: both wrong -> single WRONG_FEEDBACK
    both_wrong = StudentAnswer(
        component_count=2,
        question_number="3",
        component_results=[_make_mc_result("p1", False, True), _make_mc_result("p2", False, True)],
    )
    assert both_wrong.is_correct is False
    assert both_wrong.is_partially_answered is False
    assert both_wrong.feedback == WRONG_FEEDBACK

    # Two parts: one right, one wrong (both answered) -> not HalfAnswered, IS PartiallyAnswered
    mixed = StudentAnswer(
        component_count=2,
        question_number="4",
        component_results=[_make_mc_result("p1", True, True), _make_mc_result("p2", False, True)],
    )
    assert mixed.is_half_answered is False
    assert mixed.is_partially_answered is True
    assert mixed.feedback == f"{CORRECT_FEEDBACK}<br/>{WRONG_FEEDBACK}"
    assert "PartiallyAnswered" not in mixed.to_dict()

    # Two parts: one answered, one unanswered -> HalfAnswered and PartiallyAnswered
    half = StudentAnswer(
        component_count=2,
        question_number="5",
        component_results=[_make_mc_result("p1", True, True), _make_mc_result("p2", False, False)],
    )
    assert half.is_half_answered is True
    assert half.is_partially_answered is True

    # Retake: submitted part is disabled and excluded from HalfAnswered count
    retake = StudentAnswer(
        component_count=2,
        question_number="6",
        component_results=[
            _make_mc_result("p1", True, True, submitted=True),
            _make_mc_result("p2", True, True, submitted=False),
        ],
    )
    assert retake.is_question_answered is True
    assert retake.is_half_answered is False
