from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from sabis.quizzes.components.response import ComponentResponse, PartResponse

from ..oop import wire, SABISBaseModel, NulledDatetime, QuerySet, SDPSessionT, QuizT
from pydantic import Field
from .decoder import decode_versions_xml, Version, decode_content_xml
from .components import Component

class Question(SABISBaseModel):
    number: str = wire('QuestionNumber')
    version: str = wire('QuestionVersion')
    id: str = wire('QuestionId')
    is_retake: bool = wire('IsAnsweredInRetake')

    quiz_question_id: str = wire('QuizQuestionId')
    modified_date: NulledDatetime = wire('QuestionModifiedDate')
    study_language: str= wire('StudyLanguage')
    supporting_languages: str = wire('SupportingLanguages')
    path_extension: str = wire('QuestionPathExtension')

    sdp_session: SDPSessionT|None = Field(repr = False, default = None)
    quiz_session: QuizT|None = Field(repr = False, default = None)

    url_root_path: str|None = wire('QuestionRootPath', None)
    content_path: str|None = wire('VersionContentPath', None)

    description: str|None = None
    type: int|None = None
    versions: QuerySet[Version]|None = None
    components: QuerySet[Component]|None = None

    _loaded: bool = False

    def get_file_paths(self):
        URL = "https://sdpsessionplayer.sabis.net/api/quizzes/filePath"
        params = {
            "quizId": self.quiz_session.quiz.id,
            "prepListId": -1,
            "sessionType": self.quiz_session.session_type,
            "quizSessionStatus": self.quiz_session.session_status,
            "quizSessionId": self.quiz_session.id,
            "questionNumber": self.number,
            "questionVersion": self.version,
            "retakeQuestionLoaded": self.is_retake,
            "pathExtension": self.path_extension,
            "modifiedDate": self.modified_date.isoformat("T", "milliseconds"),
            "sessionAccessKey": self.quiz_session.access_key,
            "studyLanguage": self.study_language,
            "supportingLanguages": self.supporting_languages,
        }

        response = self.sdp_session.get_json(URL, params = params)
        self.update_with_data(response)
        return response

    def load(self) -> None:
        if self._loaded:
            return

        self.get_file_paths()
        self.get_current_version()
        self._loaded = True

    @property
    def content_url(self) -> str:
        return f'{self.url_root_path}/{self.content_path}?{self.quiz_session.question_access_key}'

    @property
    def settings_url(self) -> str:
        return f'{self.url_root_path}/VersionSettings.xml?{self.quiz_session.question_access_key}'

    def image_url_handler(self, name: str) -> str:
        image_path = str(Path('Images/Library') / name)
        return urljoin(self.content_url, image_path) + f'?{self.quiz_session.question_access_key}'

    def get_metadata(self):
        content = self.sdp_session.session.get(self.settings_url).content
        description, type, versions = decode_versions_xml(content)
        self.description = description
        self.type = type
        self.versions = versions

        return {"description": description, "type": type, "versions": versions}

    def get_student_answer(self) -> dict[Any, Any]:
        component_responses: list[ComponentResponse] = []
        detailed_parts_results: list[PartResponse|list[PartResponse]] = []
        parts_results: list[PartResponse] = []
        for component in self.components:
            if 'component_result' in dir(component):
                result: ComponentResponse = component.component_result
                component_responses.append(result)

                detailed_parts_results.append(result.part_evaluation)
                if isinstance(result.part_evaluation, list):
                    parts_results += (result.part_evaluation)
                else:
                    parts_results.append(result.part_evaluation)

        detailed_parts_weight = []
        detailed_parts_correct = []
        disabled_parts = []
        type_codes = []
        for detailed_part in detailed_parts_results:
            if not isinstance(detailed_part, list):
                detailed_parts_weight.append(detailed_part.weight)
                detailed_parts_correct.append(int(detailed_part.correct))
                disabled_parts.append(int(detailed_part.disable))
                type_codes.append(detailed_part.type_code)
                continue

            parts_weight = [part.weight for part in detailed_part]
            parts_correct = [int(part.correct) for part in detailed_part]
            parts_disabled = [int(part.disable) for part in detailed_part]
            internal_type_codes = [part.type_code for part in detailed_part]

            detailed_parts_weight.append(parts_weight)
            detailed_parts_correct.append(parts_correct)
            disabled_parts.append(parts_disabled)
            type_codes.append(internal_type_codes)

        correct = all(part.correct for part in parts_results)
        WRONG_FEEDBACK = "<font color=Red>Incorrect Answer(s)! <span class='wrongMark'>✘</span></font>"
        CORRECT_FEEDBACK = "<font color=Green> Correct Answer(s)!<span class='checkmark'>✔</span></font>"

        feedback = CORRECT_FEEDBACK if correct else WRONG_FEEDBACK

        return {
            "Correct": int(correct),
            "PartsCorrection": [int(part.correct) for part in parts_results],
            "PartsWeight": [part.weight for part in parts_results],
            "RetakesWeight": [{ "retakeNumber": 0, "retakePercentage": 100, "DetailedWeightCalculated": detailed_parts_weight }],
            "PartsDetailedWeightCalculated": detailed_parts_weight,
            "PartsDetailedPhaseWeight": detailed_parts_weight,
            "DisabledPartsDetailed": disabled_parts,
            "PartsTypeCode": type_codes,
            "Feedback": feedback,
            "QuestionAnswered": True,
            "HalfAnswered": False,
            "NumberOfParts": len(self.components),
            "PartsResults": {component.html_id: component.component_result.student_answer for component in self.components if hasattr(component, 'component_result')},
            "TotalCorrectAnswersWeight": sum(parts_weight),
            "TotalCorrectAnswersWeightCalculated": sum(parts_weight),
            "_Number": self.number
        }

    def answer_question(self, questionTime: int, spentTime: int = 0):
        answer = self.get_student_answer()
        partially_answered = sum(answer['PartsCorrection']) != 0

        print(answer)
        self.sdp_session.post_json(
            "https://sdpsessionplayer.sabis.net/api/quizzes?",
            json = {
            "AccountId": self.sdp_session.sdp_data.identifier.account_id,
            "Answered": answer['QuestionAnswered'],
            "HalfAnswered": answer['HalfAnswered'],
            "PartiallyAnswered": partially_answered,
            "PrepListId": -1,
            "QuestionGrade": 0.5,
            "QuestionId": self.id,
            "QuestionModifiedDate": self.modified_date.isoformat("T", "milliseconds"),
            "QuestionNumber": self.number,
            "QuestionSavedTime": 0,
            "QuestionSpentTime": spentTime,
            "QuestionTotalTime": questionTime,
            "QuestionVersion": self.version,
            "QuizId": self.quiz_session.quiz.id,
            "QuizSessionStatus": self.quiz_session.session_status,
            "Result": answer["Correct"],
            "SelectedQuizSessionId": self.quiz_session.id,
            "SessionAccessKey": self.quiz_session.access_key,
            "SessionType": self.quiz_session.session_type,
            "StudentAnswer": json.dumps(answer),
            "TotalGrade": 1
            }
        )


    def get_components(self) -> QuerySet[Component]:
        content = self.sdp_session.session.get(self.content_url).content
        self.components = decode_content_xml(content, self)
        return self.components

    def to_markdown(self, show_answer_key: bool = True) -> str:
        if not self.components:
            self.get_components()

        markdown = ''
        for component in self.components:
            if component.supports_values:
                markdown += component.to_markdown(show_answer_key)

        return markdown

    def to_html(self, show_answer_key: bool = True) -> str:
        if not self.components:
            self.get_components()

        markdown = ''
        for component in self.components:
            if component.supports_values:
                markdown += component.to_html(show_answer_key)

        return markdown


    def get_current_version(self):
        if not self.versions:
            self.get_metadata()

        return self.versions.get(number = self.version)
