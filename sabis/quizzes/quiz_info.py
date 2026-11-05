from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ..orm import QuerySet
from ..universal_info import IdentityRegistry
from ..utils import require_not_empty_dict, wire


class Section(BaseModel, IdentityRegistry):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    code: str = wire('SectionNumber')
    name: str | None = wire('Description', None)

    # back-reference: set before register() (the key needs it), never serialized
    parent_chapter: Chapter | None = Field(None, repr=False, exclude=True)

    @classmethod
    def get_identifier(cls, instance: Section) -> Any:
        # no chapter yet -> None -> the mixin leaves it unregistered
        return (Chapter.get_identifier(instance.parent_chapter), instance.code) if instance.parent_chapter else None

    @classmethod
    def from_dict(cls, data: dict, chapter: Chapter) -> Section:
        require_not_empty_dict(data, cls)
        section = cls.model_validate(data)
        section.parent_chapter = chapter
        return cls.register(section)


class Chapter(BaseModel, IdentityRegistry):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    code: str = wire('ChapterNumber')
    name: str | None = wire('Description', None)
    sections: QuerySet[Section] = wire('Sections')

    # back-reference: set before register() (the key needs it), never serialized
    parent_book: QuizBook | None = Field(None, repr=False, exclude=True)

    @classmethod
    def get_identifier(cls, instance: Chapter) -> Any:
        # no book yet -> None -> the mixin leaves it unregistered
        return (instance.parent_book.code, instance.code) if instance.parent_book else None

    @classmethod
    def from_dict(cls, data: dict, book: QuizBook) -> Chapter:
        require_not_empty_dict(data, cls)
        chapter = cls.model_validate(data)
        chapter.parent_book = book
        canonical = cls.register(chapter)
        for section in chapter.sections:    # fresh sections, canonical parent
            section.parent_chapter = canonical
            Section.register(section)
        return canonical


class QuizBook(BaseModel, IdentityRegistry):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    code: str = wire('BookNumber')
    name: str | None = wire('Description', None)
    chapters: QuerySet[Chapter] = wire('Chapters')

    @classmethod
    def get_identifier(cls, instance: QuizBook) -> Any:
        return instance.code

    @classmethod
    def from_dict(cls, data: dict) -> QuizBook:
        require_not_empty_dict(data, cls)
        fresh = cls.model_validate(data)
        book = cls.register(fresh)
        for chapter in fresh.chapters:      # fresh copy: its data must reach the registry
            chapter.parent_book = book
            canonical = Chapter.register(chapter)
            for section in chapter.sections:
                section.parent_chapter = canonical
                Section.register(section)
        return book

class Quiz(BaseModel):
    name: str = wire('Description')
