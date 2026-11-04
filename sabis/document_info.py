from __future__ import annotations

from pathlib import Path
from typing import Any

import requests, shutil
from pydantic import BaseModel, ConfigDict, Field

from .orm import QuerySet
from .universal_info import Subject, SubjectData, WeekData, Week
from .utils import wire

UNITS = {
    "K": 1024,
    "M": 1024 * 1024,
    "G": 1024 * 1024 * 1024,
}


def require_not_empty_dict(data: Any, cls: type) -> None:
    if not data:
        raise ValueError(f"Input Dictionary to {cls.__name__} must not be blank!")


class Menu(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", validate_assignment=True)

    id: int = wire("MenuItemId")
    name: str = wire("MenuItemDescription")
    url: str = wire("ComponentURL")
    is_active: bool = wire("IsActive")
    # SDPSession; typed Any to avoid a circular import (same as the original file)
    sdp_session: Any = Field(repr=False, exclude=True)
    extra_item_info: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)
    extra_info: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict, session: Any) -> Menu:
        require_not_empty_dict(data, cls)
        data_copy = dict(data)
        inner = dict(data_copy.pop("Item") or {})

        return cls(
            id = inner.pop('MenuItemId'),
            name = inner.pop('MenuItemDescription'),
            url = inner.pop('ComponentURL'),

            is_active = data_copy.pop('IsActive'),
            extra_item_info = inner,
            extra_info = data_copy,
            sdp_session = session,
        )

    def get_categories(self) -> QuerySet[Category]:
        CAT_URL = f"https://sdpres.sabis.net/api/document?menuId={self.id}"

        categories = []
        categories_json = self.sdp_session._get_request_with_scid(CAT_URL)
        for category in categories_json:
            categories.append(Category.from_dict(category, session = self.sdp_session, parent_menu = self))

        return QuerySet(categories)


class Category(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", validate_assignment=True)

    id: int = wire("CategoryId")
    name: str = wire("CategoryDescription")
    sdp_session: Any = Field(repr=False, exclude=True)
    parent_menu: Menu = Field(repr=False, exclude=True)
    extra_info: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict, session: Any, parent_menu: Menu) -> Category:
        require_not_empty_dict(data, cls)
        data_copy = dict(data)
        extras = {key: data_copy.pop(key) for key in data_copy if key not in ("CategoryId", "CategoryDescription")}

        return cls(
            id = data_copy.pop('CategoryId'),
            name = data_copy.pop('CategoryDescription'),
            extra_info = data_copy,
            parent_menu = parent_menu,
            sdp_session = session,
            extra_info = extras
        )

    def get_documents(self) -> QuerySet:
        DOC_URL = "https://sdpres.sabis.net/api/download/getdownloads/-1/{}?term=-1&categoryId={}&accountId={}&menuId={}"
        DOC_URL = DOC_URL.format(self.id, self.id, self.sdp_session.sdp_data.identifier.account_id, self.parent_menu.id)

        documents_json = self.sdp_session._get_request_with_scid(DOC_URL)

        documents = []
        for document in documents_json:
            documents.append(Document.from_dict(document, parent_category=self, session=self.sdp_session))

        return QuerySet(documents)


class Document(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", validate_assignment=True)

    document_school_id: int = wire("DocumentSchoolLinkId")
    download_document_id: int = wire("DownloadDocumentId")
    name: str = wire("Name")
    is_read: bool = wire("IsRead")
    size: int  # bytes (computed from Size * SizeUnit)
    week: WeekData = Field(repr=False, exclude=True)
    subject: SubjectData = Field(repr = False, exclude = True)
    sdp_session: Any = Field(repr=False, exclude=True)
    parent_category: Category | None = Field(None, repr=False, exclude=True)
    extra_info: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict, session: Any, parent_category: Category) -> Document:
        require_not_empty_dict(data, cls)
        data_copy = dict(data)

        size_unit = data_copy.pop('SizeUnit')
        data_copy['size'] = data_copy.pop('Size') * UNITS.get(size_unit, 1)

        week_raw = data_copy.pop("TermWeek", None)
        if week_raw is not None:
            data_copy["week"] = Week.from_doc_dict(week_raw)


        data_copy['subject'] = Subject.from_document_dict(data_copy.pop('SubSubject').pop('Subject'))
        known = {"DocumentSchoolLinkId", "DownloadDocumentId", "Name", "IsRead",
                 "Size", "SizeUnit", "TermWeek", "size", "week"}
        data_copy["extra_info"] = {key: data_copy.pop(key) for key in data_copy if key not in known}

        data_copy["parent_category"] = parent_category
        data_copy["sdp_session"] = session
        return cls.model_validate(data_copy)

    @property
    def download_url(self) -> str:
        DOWNLOAD_URL = "https://sdpres.sabis.net/api/download/read/{}?documentSchoolDestinationId={}&schoolId={}&userAccountId={}"

        return DOWNLOAD_URL.format(
            self.download_document_id, self.document_school_id,
            self.sdp_session.sdp_data.school.id, self.sdp_session.sdp_data.identifier.account_id
        )

    def download_document(self, path: str | Path):
        if isinstance(path, str):
            checked_path = Path(path)
        elif isinstance(path, Path):
            checked_path = path

        file_path = checked_path / self.name if checked_path.is_dir() else checked_path
        with (
            file_path.open('wb') as fhandle,
            requests.get(self.download_url, cookies = self.sdp_session.cookies_jar, stream = True) as response
        ):
            shutil.copyfileobj(response.raw, fhandle)
