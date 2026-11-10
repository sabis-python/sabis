from __future__ import annotations
from pydantic import Field

from ..oop import QuerySet, wire, SABISBaseModel, SDPSessionT
from .category import Category

class Menu(SABISBaseModel):
    id: int = wire("MenuItemId")
    name: str = wire("MenuItemDescription")
    url: str = wire("ComponentURL")
    is_active: bool = wire("IsActive")
    # SDPSession; typed Any to avoid a circular import (same as the original file)
    sdp_session: SDPSessionT = Field(repr=False, exclude=True)

    @classmethod
    def from_dict(cls, data: dict, session: SDPSessionT) -> Menu:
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
        categories_json = self.sdp_session.get_json(CAT_URL)
        for category in categories_json:
            categories.append(Category.from_dict(category, sdp_session = self.sdp_session, parent_menu = self))

        return QuerySet(categories)
