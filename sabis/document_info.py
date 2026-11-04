from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests, shutil
from .orm import QuerySet
from .universal_info import WeekData, Week, Subject, SubjectData

UNITS = {
    "K": 1024,
    "M": 1024 * 1024,
    "G": 1024 * 1024 * 1024,
}


@dataclass
class Menu:
    id: int
    name: str
    url: str

    is_active: bool
    sdp_session: SDPSession = field(repr = False)
    extra_item_info: dict[str, Any] = field(default_factory = dict, repr = False)
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict, session: SDPSession):
        if not data:
            raise ValueError("Input Dictionary to MenuItem must not be blank!")

        data_copy: dict = data.copy()
        inner: dict = data_copy.pop('Item').copy()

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


@dataclass
class Category:
    id: int
    name: str
    sdp_session: SDPSession = field(repr = False)

    parent_menu: Menu
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict, session: SDPSession, parent_menu: Menu):
        if not data:
            raise ValueError("Input Dictionary to MenuItem must not be blank!")

        data_copy = data.copy()

        return cls(
            id = data_copy.pop('CategoryId'),
            name = data_copy.pop('CategoryDescription'),
            extra_info = data_copy,
            parent_menu = parent_menu,
            sdp_session = session
        )

    def get_documents(self) -> QuerySet[Document]:
        DOC_URL = f"https://sdpres.sabis.net/api/download/getdownloads/-1/{self.id}?term=-1&categoryId={self.id}&accountId={self.sdp_session.sdp_data.identifier.account_id}&menuId={self.parent_menu.id}"

        documents = []
        documents_json = self.sdp_session._get_request_with_scid(DOC_URL)

        for document in documents_json:
            documents.append(Document.from_dict(document, parent_category=self, session=self.sdp_session))

        return QuerySet(documents)

@dataclass
class Document:
    document_school_id: int
    download_document_id: int
    name: str

    is_read: bool
    size: int # bytes

    week: WeekData
    subject: SubjectData
    sdp_session: SDPSession = field(repr = False)
    parent_category: Category|None = None
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict, session: SDPSession, parent_category: Category):
        if not data:
            raise ValueError("Input Dictionary to MenuItem must not be blank!")

        data_copy = data.copy()

        size_unit = data_copy.pop('SizeUnit')
        size = data_copy.pop('Size') * UNITS.get(size_unit, 1)

        return cls(
            document_school_id = data_copy.pop('DocumentSchoolLinkId'),
            download_document_id = data_copy.pop('DownloadDocumentId'),
            name = data_copy.pop('Name'),
            is_read = data_copy.pop('IsRead'),
            size = size,
            week = Week.from_doc_dict(data_copy.pop('TermWeek')),
            subject = Subject.from_document_dict(data_copy.pop('SubSubject').pop('Subject')),
            extra_info = data_copy,
            parent_category = parent_category,
            sdp_session = session
        )

    @property
    def download_url(self) -> str:
        return f"https://sdpres.sabis.net/api/download/read/{self.download_document_id}?" \
                f"documentSchoolDestinationId={self.document_school_id}&schoolId={self.sdp_session.sdp_data.school.id}&userAccountId={self.sdp_session.sdp_data.identifier.account_id}"

    def download_document(self, path: str|Path):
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
