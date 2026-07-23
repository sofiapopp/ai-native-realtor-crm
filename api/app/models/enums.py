from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    REALTOR = "realtor"


class UserStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ClientStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class PropertyType(StrEnum):
    APARTMENT = "apartment"
    HOUSE = "house"
    OFFICE = "office"
    COMMERCIAL = "commercial"


class ListingType(StrEnum):
    SALE = "sale"
    RENT = "rent"


class PropertyStatus(StrEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    SOLD = "sold"
    RENTED = "rented"
    INACTIVE = "inactive"


class InquiryType(StrEnum):
    QUESTION = "question"
    SALE = "sale"
    RENT = "rent"
    VIEWING_REQUEST = "viewing_request"


class InquiryStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    VIEWING_SCHEDULED = "viewing_scheduled"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class ViewingStatus(StrEnum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"