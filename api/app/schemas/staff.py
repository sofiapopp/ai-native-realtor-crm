from pydantic import BaseModel, ConfigDict

from app.schemas.common import PaginationResponse


from pydantic import BaseModel, ConfigDict

from app.schemas.client import PaginationResponse


class StaffDirectoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: int


class StaffDirectoryListResponse(BaseModel):
    items: list[StaffDirectoryResponse]
    pagination: PaginationResponse