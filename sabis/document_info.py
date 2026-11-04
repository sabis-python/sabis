from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from .orm import QuerySet

@dataclass
class Week:
    term_number: int
    week_number: int

    start: datetime|None = None
    end: datetime|None = None

    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            raise ValueError("Input Dictionary to Week must not be blank!")

        data_copy: dict = data.copy()

        return cls(
            start = datetime.fromisoformat(data_copy.pop('From')),
            end = datetime.fromisoformat(data_copy.pop('To')),
            term_number = data_copy.pop("Term"),
            week_number = data_copy.pop("TermWeek"),
            extra_info = data_copy
        )

    def __repr__(self):
        return f"Term {self.term_number} Week {self.week_number}"

@dataclass
class Menu:
    id: int
    name: str
    url: str

    is_active: bool
    sdp_session: "SDPSession" = field(repr = False)
    extra_item_info: dict[str, Any] = field(default_factory = dict, repr = False)
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict, session: "SDPSession"):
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

    def get_categories(self):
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
    sdp_session: "SDPSession" = field(repr = False)

    parent_menu: Menu|None = None
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict, session: "SDPSession", parent_menu: Menu|None = None):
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


@dataclass
class Document:
    document_school_id: int
    download_document_id: int
    name: str

    is_read: bool
    size: int # bytes

    sdp_session: "SDPSession" = field(repr = False)
    parent_category: Category|None = None
    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)
