from __future__ import annotations

from datetime import datetime
from pydantic import Field, SkipValidation, model_validator
from typing import TYPE_CHECKING, Annotated, Any

from ..oop import QuerySet, wire, NulledDatetime, SABISBaseModel
from ..universal_info import Subject, Week
from ..exceptions import QuizPermissionError
from .session import QuizSession

if TYPE_CHECKING:
    from ..menu import Category

    CategoryT = Category
else:
    CategoryT = Any

class Section(SABISBaseModel):
    code: str = wire('SectionNumber')
    name: str | None = wire('Description', None)

    # back-reference: set before register() (the key needs it), never serialized
    parent_chapter: Annotated[Chapter | None, SkipValidation] = Field(None, repr=False, exclude=True)

class Chapter(SABISBaseModel):
    code: str = wire('ChapterNumber')
    name: str | None = wire('Description', None)
    sections: QuerySet[Section] = wire('Sections')

    # back-reference: set before register() (the key needs it), never serialized
    parent_book: Annotated[QuizBook | None, SkipValidation] = Field(None, repr=False, exclude=True)


class QuizBook(SABISBaseModel):
    code: str = wire('BookNumber')
    name: str | None = wire('Description', None)
    chapters: QuerySet[Chapter] = wire('Chapters')

    @model_validator(mode="after")
    def _wire_parents(self) -> Self:
        for chapter in self.chapters:
            chapter.parent_book = self
            for section in chapter.sections:
                section.parent_chapter = chapter
        return self

class Quiz(SABISBaseModel):
    name: str = wire('Description')
    id: str = wire('QuizId')

    question_count: int = wire('NumberOfQuestions')

    uploaded_date: datetime = wire('UploadedDate')
    start_date: NulledDatetime = wire('StartDate')
    end_date: NulledDatetime = wire('EndDate')
    submit_date: NulledDatetime = wire('SubmitDate')

    quiz_books: QuerySet[QuizBook] = wire('QuizBooks')

    subject: Subject = wire('Subject')
    parent_category: CategoryT = wire('Category')
    week: Week|None = wire('Week')

    session_quiz_id: str|None = wire('SessionQuizId', None)
    level_section_id: str = wire('QuizLevelSectionId')

    is_unfinished: bool = wire("IsUnfinished")
    is_deleted: bool = wire("IsDeleted")
    has_ended: bool = wire("HasEnded")


    @classmethod
    def from_dict(cls, data: dict, subject: Subject, category: CategoryT):
        data_copy = data.copy()

        details = data_copy.pop('TermsDetails')
        if len(details) == 0:
            week = None
        else:
            week = details[0]

        data_copy['Week'] = week
        data_copy['Subject'] = subject
        data_copy['Category'] = category
        return cls.model_validate(data_copy)

    def start(self, check_startable = True) -> QuizSession:
        if not self.is_resumable and check_startable:
            raise QuizPermissionError("Quiz is not startable!")
        return self.parent_category.start_quiz(self)

    def resume(self, check_resumable = True) -> QuizSession:
        if not self.is_resumable and check_resumable:
            raise QuizPermissionError("Quiz is not resumable!")
        return self.parent_category.resume_quiz(self)

    @property
    def is_resumable(self) -> bool:
        return self.is_unfinished and not self.is_deleted and not self.has_ended

    @property
    def is_startable(self) -> bool:
        return not self.is_deleted and not self.has_ended
