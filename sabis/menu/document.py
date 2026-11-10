from __future__ import annotations
from pathlib import Path
from typing import Any, Annotated, TYPE_CHECKING

import shutil
from pydantic import BeforeValidator, Field, computed_field

from ..oop import NulledDatetime, wire, SABISBaseModel
from ..universal_info import Subject, Week

if TYPE_CHECKING:
    from ..sdp import SDPSession
    from .category import Category

    SDPSessionT = SDPSession
    CategoryT = Category
else:
    SDPSessionT = Any
    CategoryT = Any

UNITS = {
    "K": 1024,
    "M": 1024 * 1024,
    "G": 1024 * 1024 * 1024,
}


class Document(SABISBaseModel):
    document_school_id: int = wire("DocumentSchoolLinkId")
    download_document_id: int = wire("DownloadDocumentId")
    name: str = wire("Name")
    is_read: bool = wire("IsRead")
    raw_size: int = wire("Size")
    size_unit: str = wire("SizeUnit")
    week: Week = wire("TermWeek")
    subject: Annotated[Subject | None, BeforeValidator(Subject.from_document_dict)] = wire("SubSubject", None)
    upload_date: NulledDatetime = wire("UploadedDate", None)
    sdp_session: SDPSessionT = Field(repr=False, exclude=True)
    parent_category: CategoryT | None = Field(None, repr=False, exclude=True)

    @computed_field
    def size(self) -> int:
        """Size in bytes, computed from the raw Size * SizeUnit the API delivers."""
        prefix = self.size_unit[:-1]
        return self.raw_size * UNITS.get(prefix, 1)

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
