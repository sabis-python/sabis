from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Annotated

import shutil
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, computed_field

from .orm import QuerySet
from .universal_info import Subject, Week
from .utils import wire, require_not_empty_dict
from .quizzes import Quiz

UNITS = {
    "K": 1024,
    "M": 1024 * 1024,
    "G": 1024 * 1024 * 1024,
}

class Menu(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    id: int = wire("MenuItemId")
    name: str = wire("MenuItemDescription")
    url: str = wire("ComponentURL")
    is_active: bool = wire("IsActive")
    # SDPSession; typed Any to avoid a circular import (same as the original file)
    sdp_session: Any = Field(repr=False, exclude=True)

    @classmethod
    def from_dict(cls, data: dict, session: Any) -> Menu:
        require_not_empty_dict(data, cls)
        data_copy = dict(data)
        inner = dict(data_copy.pop("Item") or {})

        return cls(
            **inner,  # wire keys + inner unknowns kept as extras
            is_active=data_copy.pop("IsActive"),
            sdp_session=session,
            **data_copy,  # top-level unknowns kept as extras
        )

    def get_categories(self) -> QuerySet[Category]:
        CAT_URL = f"https://sdpres.sabis.net/api/document?menuId={self.id}"

        categories = []
        categories_json = self.sdp_session._get_request_with_scid(CAT_URL)
        for category in categories_json:
            categories.append(Category.from_dict(category, session = self.sdp_session, parent_menu = self))

        return QuerySet(categories)


class Category(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    id: int = wire("CategoryId")
    name: str = wire("CategoryDescription")
    sdp_session: Any = Field(repr=False, exclude=True)
    parent_menu: Menu = Field(repr=False, exclude=True)

    @classmethod
    def from_dict(cls, data: dict, session: Any, parent_menu: Menu) -> Category:
        require_not_empty_dict(data, cls)
        return cls(**data, sdp_session=session, parent_menu=parent_menu)

    def get_documents(self) -> QuerySet[Document]:
        DOC_URL = "https://sdpres.sabis.net/api/download/getdownloads/-1/{}?term=-1&categoryId={}&accountId={}&menuId={}"
        DOC_URL = DOC_URL.format(self.id, self.id, self.sdp_session.sdp_data.identifier.account_id, self.parent_menu.id)

        documents_json = self.sdp_session._get_request_with_scid(DOC_URL)

        documents = []
        for document in documents_json:
            documents.append(Document.from_dict(document, parent_category=self, session=self.sdp_session))

        return QuerySet(documents)

    def get_quizzes(self, weeks: list[Week]|QuerySet[Week]|Week) -> QuerySet[Quiz]:
        if isinstance(weeks, Week):
            weeks = [weeks]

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

        quiz_json = self.sdp_session._get_request_with_scid(QUIZ_URL)

        quizzes = []
        for subjected_quizzes in quiz_json:
            name, code = subjected_quizzes['SubjectName'], subjected_quizzes['SubjectCode']
            subject  = Subject(name = name, code = code)

            for quiz in subjected_quizzes['Quizzes']:
                if quiz.get('Order', -1) == -1:
                    continue

                quiz_model = Quiz.from_dict(quiz, subject)
                quizzes.append(quiz_model)

        return QuerySet(quizzes)

#=================================================== Document Clas =========================++++++#

class Document(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    document_school_id: int = wire("DocumentSchoolLinkId")
    download_document_id: int = wire("DownloadDocumentId")
    name: str = wire("Name")
    is_read: bool = wire("IsRead")
    raw_size: int = wire("Size")
    size_unit: str = wire("SizeUnit")
    week: Annotated[Week, BeforeValidator(Week.from_dict)] = wire("TermWeek")
    subject: Annotated[Subject | None, BeforeValidator(Subject.from_document_dict)] = wire("SubSubject", None)
    upload_date: datetime|None = wire("UploadedDate", None)
    sdp_session: Any = Field(repr=False, exclude=True)
    parent_category: Category | None = Field(None, repr=False, exclude=True)

    @computed_field
    def size(self) -> int:
        """Size in bytes, computed from the raw Size * SizeUnit the API delivers."""
        prefix = self.size_unit[:-1]
        return self.raw_size * UNITS.get(prefix, 1)

    @classmethod
    def from_dict(cls, data: dict, session: Any, parent_category: Category) -> Document:
        require_not_empty_dict(data, cls)
        return cls(**data, sdp_session=session, parent_category=parent_category)

    @property
    def download_url(self) -> str:
        DOWNLOAD_URL = "https://sdpres.sabis.net/api/download/read/{}?documentSchoolDestinationId={}&schoolId={}&userAccountId={}"

        return DOWNLOAD_URL.format(
            self.download_document_id, self.document_school_id,
            self.sdp_session.sdp_data.school.id, self.sdp_session.sdp_data.identifier.account_id
        )

    def download_document(self, path: str | Path):
        checked_path = Path(path)

        file_path = checked_path / self.name if checked_path.is_dir() else checked_path
        with (
            file_path.open('wb') as fhandle,
            self.sdp_session.session.get(self.download_url, stream = True) as response
        ):
            shutil.copyfileobj(response.raw, fhandle)
