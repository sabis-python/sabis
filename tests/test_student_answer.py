from sabis.quizzes.student_answer import ComponentResults, ElementData, StudentAnswer, SubpartsData


TEST_OBJ = {"Correct":1,"PartsCorrection":[1],"PartsWeight":[1],"PartsWeightCalculated":[0.6],"PartsPhaseWeight":[0.6],"PartsDetailedCorrection":[[1]],"PartsDetailedWeight":[[1]],"RetakesWeight":[{"retakeNumber":0,"retakePercentage":100,"DetailedWeightCalculated":[[0]]},{"retakeNumber":1,"retakePercentage":60,"DetailedWeightCalculated":[[0.6]]}],"PartsDetailedWeightCalculated":[[0.6]],"PartsDetailedPhaseWeight":[[0.6]],"DisabledPartsDetailed":[[0]],"PartsTypeCode":[["MC"]],"Feedback":"<font color=Green> Correct Answer(s)!<span class='checkmark'>✔</span></font>","QuestionAnswered":True,"HalfAnswered":False,"PartsResults":{
    "mc_el_MultipleChoice901711":{
        "Correct":1,"Submitted":False,"LoadedPart":"mc_el_MultipleChoice901711","StudentAnswer":{"studentSelection":[2],"OrderedChoices":[0,1,4,2,3]},"Answered":True,"VisitedRetakes":[],"RetakeListIteration":1,"RetakeStudentAnswer":[4],"Index":0,"PartRetakeIndex":-1,"ComponentType":"MultipleChoice"
    }
},"NumberOfParts":2,"TotalCorrectAnswersWeight":1,"TotalCorrectAnswersWeightCalculated":0.6,"_Number":"1899152335"}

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
