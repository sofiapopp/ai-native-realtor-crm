from app.schemas.client import (
    ClientCreate,
    ClientListResponse,
    ClientResponse,
    ClientUpdate,
)
from app.schemas.common import PaginationResponse
from app.schemas.auth import LoginRequest, TokenResponse

from app.schemas.property import (
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertyUpdate,
)

from app.schemas.user import (
    UserCreate,
    UserListResponse,
    UserResponse,
    UserUpdate,
)

from app.schemas.staff import (
    StaffDirectoryListResponse,
    StaffDirectoryResponse,
)

from app.schemas.user_details import (
    UserDetailsCreate,
    UserDetailsResponse,
    UserDetailsUpdate,
)

from app.schemas.inquiry import (
    InquiryCreate,
    InquiryListResponse,
    InquiryResponse,
    InquiryUpdate,
)

from app.schemas.viewing import (
    ViewingCreate,
    ViewingListResponse,
    ViewingResponse,
    ViewingUpdate,
)

__all__ = [
    "ClientCreate",
    "ClientUpdate",
    "ClientResponse",
    "ClientListResponse",

    "PaginationResponse",

    "LoginRequest",
    "TokenResponse",

    "PropertyCreate",
    "PropertyListResponse",
    "PropertyResponse",
    "PropertyUpdate",

    "UserCreate",
    "UserListResponse",
    "UserResponse",
    "UserUpdate",

    "StaffDirectoryListResponse",
    "StaffDirectoryResponse",

    "UserDetailsCreate",
    "UserDetailsResponse",
    "UserDetailsUpdate",

    "InquiryCreate",
    "InquiryListResponse",
    "InquiryResponse",
    "InquiryUpdate",

    "ViewingCreate",
    "ViewingListResponse",
    "ViewingResponse",
    "ViewingUpdate",
]