from __future__ import annotations
from typing import Any

from pydantic import Field

from ..oop import QuerySet, wire, SABISBaseModel
from ..universal_info import Subject, Week
from ..quizzes import Quiz
from .document import Document

class Category(SABISBaseModel):
    id: int = wire("CategoryId")
    name: str = wire("CategoryDescription")
    sdp_session: Any = Field(repr=False, exclude=True)
    parent_menu: Menu = Field(repr=False, exclude=True)

    def get_documents(self) -> QuerySet[Document]:
        DOC_URL = "https://sdpres.sabis.net/api/download/getdownloads/-1/{}?term=-1&categoryId={}&accountId={}&menuId={}"
        DOC_URL = DOC_URL.format(self.id, self.id, self.sdp_session.sdp_data.identifier.account_id, self.parent_menu.id)

        documents_json = self.sdp_session._get_request_with_scid(DOC_URL)

        documents = []
        for document in documents_json:
            documents.append(Document.from_dict(document, parent_category=self, sdp_session=self.sdp_session))

        return QuerySet(documents)

    @property
    def supports_documents(self) -> bool:
        return CATEGORY_TABLE.get(self.id, (Category, False))[1]

    @property
    def supports_quizzes(self) -> bool:
        return False

    def _get_any_quiz_url(self, URL: str) -> QuerySet[Quiz]:
        quiz_json = self.sdp_session._get_request_with_scid(URL)

        quizzes = []
        for subjected_quizzes in quiz_json:
            name, code = subjected_quizzes['SubjectName'], subjected_quizzes['SubjectCode']
            subject = Subject(name = name, code = code)

            for quiz in subjected_quizzes['Quizzes']:
                if quiz.get('Order', -1) == -1:
                    continue

                quiz_model = Quiz.from_dict(quiz, subject)
                quizzes.append(quiz_model)

        return QuerySet(quizzes)

class ExamDocQuizCategory(Category):
    @property
    def supports_quizzes(self) -> bool:
        return True

    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week|None = None) -> QuerySet[Quiz]:
        if isinstance(weeks, Week):
            weeks = [weeks]
        elif weeks is None:
            weeks = self.sdp_session.get_all_weeks()

        week_nums, term_nums = [], []
        for week in weeks:
            week_str, term_str = str(week.week_number), str(week.term_number)
            if week_str not in week_nums:
                week_nums.append(week_str)

            if term_str not in term_nums:
                term_nums.append(term_str)

        weeks_str = ','.join(week_nums)
        terms_str = ','.join(term_nums)

        QUIZ_URL = "https://sdpsessionplayer.sabis.net/api/quizzes/quiz-list?term={}&week={}&accountId={}"
        QUIZ_URL = QUIZ_URL.format(terms_str, weeks_str, self.sdp_session.sdp_data.identifier.account_id)

        return self._get_any_quiz_url(QUIZ_URL)

class CoursePracticeCategory(Category):
    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week|None = None) -> QuerySet[Quiz]:
        URL = f'https://sdpsessionplayer.sabis.net/api/quizzes/periodic-quiz-list?accountId={self.sdp_session.sdp_data.identifier.account_id}'
        results =  self._get_any_quiz_url(URL)

        if isinstance(weeks, Week):
            return results.filter(week = weeks)
        elif weeks is None:
            return results
        return results.filter(week__in = weeks)



CATEGORY_TABLE = {
    41: (Category, True), # General Information > School Forms
    42: (Category, True), # General Information > Information Technology
    43: (Category, True), # Schedules > Exam Schedules
    44: (Category, True), # Schedules > Other Schedules & Timetables
    45: (ExamDocQuizCategory, True),
    46: (Category, True),
    56 : (CoursePracticeCategory, False),

}
