from __future__ import annotations
import json
from pathlib import Path
from typing import Annotated
from urllib.parse import urljoin

from ..oop import wire, SABISBaseModel, NulledDatetime, QuerySet, SDPSessionT, QuizT
from pydantic import BeforeValidator, Field
from .decoder import decode_versions_xml, Version, decode_content_xml
from .components import Component
from .student_answer import StudentAnswer

class Question(SABISBaseModel):
    number: str = wire('QuestionNumber')
    version: str = wire('QuestionVersion')
    id: int = wire('QuestionId')
    is_retake: bool = wire('IsAnsweredInRetake')

    quiz_question_id: str = wire('QuizQuestionId')
    modified_date: NulledDatetime = wire('QuestionModifiedDate')
    study_language: str= wire('StudyLanguage')
    supporting_languages: str|None = wire('SupportingLanguages')
    path_extension: str = wire('QuestionPathExtension')

    sdp_session: SDPSessionT|None = Field(repr = False, default = None)
    quiz_session: QuizT|None = Field(repr = False, default = None)

    url_root_path: str|None = wire('QuestionRootPath', None)
    content_path: str|None = wire('VersionContentPath', None)

    description: str|None = None
    type: int|None = None
    versions: QuerySet[Version]|None = None
    components: QuerySet[Component]|None = None
    student_answer: StudentAnswer|None = wire('ParsedStudentAnswer', None)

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
        student_answer = response['PlayerParams']['ParsedStudentAnswer']

        if student_answer is not None:
            self.student_answer = StudentAnswer.from_json(student_answer)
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


    def get_student_answer(self) -> StudentAnswer:
        """Build the StudentAnswer payload the SDP server stores for this question.
        """
        return StudentAnswer(
            component_count = len(self.components),
            question_number = self.number,
            component_results = [component.result for component in self.components]
        )

    def answer_question(self, questionTime: int, spentTime: int = 0):
        answer = self.get_student_answer()
        self.student_answer = answer
        # Grades derived from the correction result instead of hardcoded
        # placeholders. QuestionGrade is the achieved fraction of the question's
        # total weight; pass explicit values if the server expects another scale.
        total_grade = answer.total_answers_weight
        achieved_grade = answer.current_answers_weight
        question_grade = round(achieved_grade / total_grade, 4) if total_grade else 0

        self.sdp_session.post_json(
            "https://sdpsessionplayer.sabis.net/api/quizzes?",
            json = {
            "AccountId": self.sdp_session.sdp_data.identifier.account_id,
            "Answered": answer.is_question_answered,
            "HalfAnswered": answer.is_half_answered,
            "PartiallyAnswered": answer.is_half_answered,
            "PrepListId": -1,
            "QuestionGrade": question_grade,
            "QuestionId": self.id,
            "QuestionModifiedDate": self.modified_date.isoformat("T", "milliseconds"),
            "QuestionNumber": self.number,
            "QuestionSavedTime": 0,
            "QuestionSpentTime": spentTime,
            "QuestionTotalTime": questionTime,
            "QuestionVersion": self.version,
            "QuizId": self.quiz_session.quiz.id,
            "QuizSessionStatus": self.quiz_session.session_status,
            "Result": int(answer.is_correct),
            "SelectedQuizSessionId": self.quiz_session.id,
            "SessionAccessKey": self.quiz_session.access_key,
            "SessionType": self.quiz_session.session_type,
            "StudentAnswer": json.dumps(answer.to_dict()),
            "TotalGrade": total_grade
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
