from __future__ import annotations
from pydantic import Field

from ..oop import QuerySet, wire, SABISBaseModel, SDPSessionT, MenuT
from ..universal_info import Subject, Week
from ..quizzes import Quiz, QuizSession
from .document import Document

class Category(SABISBaseModel):
    id: int = wire("CategoryId")
    name: str = wire("CategoryDescription")
    sdp_session: SDPSessionT = Field(repr=False, exclude=True)
    parent_menu: MenuT = Field(repr=False, exclude=True)

    @classmethod
    def from_dict(cls, data: dict, sdp_session: SDPSessionT, parent_menu: MenuT) -> Category:
        subtype, is_document_supporting = CATEGORY_TABLE.get(data["CategoryId"], (cls, False)) # unknown id -> base class, degrades gracefully
        return subtype(**data, sdp_session=sdp_session, parent_menu=parent_menu)

    def get_documents(self) -> QuerySet[Document]:
        DOC_URL = "https://sdpres.sabis.net/api/download/getdownloads/-1/{}?term=-1&categoryId={}&accountId={}&menuId={}"
        DOC_URL = DOC_URL.format(self.id, self.id, self.sdp_session.sdp_data.identifier.account_id, self.parent_menu.id)

        documents_json = self.sdp_session.get_json(DOC_URL)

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
        quiz_json = self.sdp_session.get_json(URL)

        quizzes = []
        for subjected_quizzes in quiz_json:
            name, code = subjected_quizzes['SubjectName'], subjected_quizzes['SubjectCode']
            subject = Subject(name = name, code = code)

            for quiz in subjected_quizzes['Quizzes']:
                if quiz.get('Order', -1) == -1:
                    continue

                quiz_model = Quiz.from_dict(quiz, subject, self)
                quizzes.append(quiz_model)

        return QuerySet(quizzes)

    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week|None = None) -> QuerySet[Quiz]:
        raise NotImplementedError("To be overriden.")

    def check_is_quiz_locked(self, quiz_id: str):
        is_locked = self.sdp_session.get_json(
            f"https://sdpsessionplayer.sabis.net/api/quizzes/session-lock-status?quizId={quiz_id}"
        )

        if is_locked:
            raise ValueError("Failed to resume: Locked!")

    def check_is_quiz_time_finished(self, quiz_id: str, session_id: str):
        is_time_finished = self.sdp_session.post_json(
            "https://sdpsessionplayer.sabis.net/api/quizzes/sessions/is-time-passed",
            params = {
                "quizId":quiz_id,
                "quizSessionId":session_id,
                "quizCourseId":None,
                "quizCourseGroupId":None
            },
        )

        if is_time_finished:
            raise ValueError("Failed to resume: Time finished!")

    def is_quiz_attemptable(self, quiz: Quiz) -> tuple[bool, str]:
        raise NotImplementedError("To be overriden")

    def check_is_attemptable(self, quiz: Quiz):
        attemptable, session_id = self.is_quiz_attemptable(quiz)
        if not attemptable:
            raise ValueError("Failed to start")

        return attemptable, session_id

class ExamDocQuizCategory(Category):
    @property
    def supports_quizzes(self) -> bool:
        return True

    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week|None = None) -> QuerySet[Quiz]:
        if isinstance(weeks, Week):
            weeks = [weeks]
        elif weeks is None:
            weeks = self.sdp_session.get_term_weeks()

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

    def is_quiz_attemptable(self, quiz: Quiz) -> tuple[bool, str]:
        URL = "https://sdpres.sabis.net/api/onlineQuiz/canAttemptAMSQuiz?accountId={}&quizId={}"
        URL = URL.format(self.sdp_session.sdp_data.identifier.account_id, quiz.id)

        session_data = self.sdp_session.get_json(URL)[0]
        quiz_id = session_data.get('SessionQuizId')
        return (quiz_id != "BC3djp%2F56bY%3D", quiz_id)

    def start_quiz(self, quiz: Quiz) -> QuizSession:
        self.check_is_attemptable(quiz)

        START_URL = "https://sdpsessionplayer.sabis.net/api/quizzes/quizSession?"
        response = self.sdp_session.post_json(
            START_URL,
            json = {
                "quizId":quiz.id,
                "quizLevelSectionId":quiz.level_section_id,
                "AccountId":self.sdp_session.sdp_data.identifier.account_id,
                "quizCourseId":None,
                "quizCourseGroupId":None
            }
        )

        response['SDPSession'] = self.sdp_session
        response['Quiz'] = quiz
        return QuizSession.from_dict(response)

    def resume_quiz(self, quiz: Quiz):
        _, session_id = self.check_is_attemptable(quiz)
        self.check_is_quiz_locked(quiz.id)
        self.check_is_quiz_time_finished(quiz.id, session_id)

        data = {
            'SessionId': session_id,
            'SDPSession': self.sdp_session,
            'Quiz': quiz
        }
        return QuizSession.from_dict(data)

COURSE_PRACTICE_SESSION_TYPE =  3
class CoursePracticeCategory(Category):
    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week|None = None) -> QuerySet[Quiz]:
        URL = f'https://sdpsessionplayer.sabis.net/api/quizzes/periodic-quiz-list?accountId={self.sdp_session.sdp_data.identifier.account_id}'
        results =  self._get_any_quiz_url(URL)

        if isinstance(weeks, Week):
            return results.filter(week = weeks)
        elif weeks is None:
            return results
        return results.filter(week__in = weeks)

    def is_quiz_attemptable(self, quiz: Quiz) -> tuple[bool, str]:
        URL = "https://sdpres.sabis.net/api/onlineQuiz/canAttemptPeriodicQuiz?accountId={}&quizId={}"
        URL = URL.format(self.sdp_session.sdp_data.identifier.account_id, quiz.id)

        session_data = self.sdp_session.get_json(URL)[0]
        quiz_id = session_data.get('SessionQuizId')
        return (quiz_id != "BC3djp%2F56bY%3D", quiz_id)

    def start_quiz(self, quiz: Quiz):
        self.check_is_attemptable(quiz)
        practice_items = [section.to_dict() for book in quiz.quiz_books for chapter in book.chapters for section in chapter.sections]

        START_URL = "https://sdpsessionplayer.sabis.net/api/quizzes/practiceSession?"
        response = self.sdp_session.post_json(
            START_URL,
            json = {
                "quizId":quiz.id,
                "practiceItems": practice_items
            }
        )

        response['SDPSession'] = self.sdp_session
        response['Quiz'] = quiz
        response['SessionType'] = COURSE_PRACTICE_SESSION_TYPE

        return QuizSession.from_dict(response)

    def resume_quiz(self, quiz: Quiz):
        _, session_id = self.check_is_attemptable(quiz)
        self.check_is_quiz_locked(quiz.id)
        self.check_is_quiz_time_finished(quiz.id, session_id)

        data = {
            'SessionId': session_id,
            'SDPSession': self.sdp_session,
            'Quiz': quiz,
            'SessionType': COURSE_PRACTICE_SESSION_TYPE
        }
        return QuizSession.from_dict(data)


CATEGORY_TABLE = {
    41: (Category, True), # General Information > School Forms
    42: (Category, True), # General Information > Information Technology
    43: (Category, True), # Schedules > Exam Schedules
    44: (Category, True), # Schedules > Other Schedules & Timetables
    45: (ExamDocQuizCategory, True),
    46: (Category, True),
    56 : (CoursePracticeCategory, False),
}

CATEGORIES = (category for category, _ in CATEGORY_TABLE.values())
