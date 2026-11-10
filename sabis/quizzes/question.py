from __future__ import annotations
from pathlib import Path
from typing import Any, Self
from urllib.parse import urlparse, urljoin

from ..oop import wire, SABISBaseModel, NulledDatetime, QuerySet
from pydantic import Field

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

    sdp_session: Any = Field(repr = False, default = None)
    quiz_session: Any = Field(repr = False, default = None)

    url_root_path: str|None = wire('QuestionRootPath', None)
    content_path: str|None = wire('VersionContentPath', None)
    components: QuerySet = QuerySet([])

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

        response = self.sdp_session._get_request_with_scid(URL, params = params)
        return response

    @classmethod
    def from_dict(cls, data: dict[str, Any], **kwargs) -> Self:
        """Session payload + one live questions fetch, merged once, built once."""
        obj = super().from_dict(data, **kwargs)
        file_path = obj.get_file_paths()   # the only network call
        return cls.model_validate({**file_path, **data, **kwargs})

    @property
    def content_url(self) -> str:
        return f'{self.url_root_path}/{self.content_path}?{self.quiz_session.question_access_key}'

    @property
    def settings_url(self) -> str:
        return f'{self.url_root_path}/VersionSettings.xml?{self.quiz_session.question_access_key}'

    def image_url_handler(self, url: str) -> str:
        if url.startswith('data'):
            return url

        parsed_input_url = Path(urlparse(url.replace('\\', '/')).path)
        image_path = str(Path('Images/Library') / parsed_input_url.name)
        return urljoin(self.content_url, image_path) + f'?{self.quiz_session.question_access_key}'

    def get_components(self):
