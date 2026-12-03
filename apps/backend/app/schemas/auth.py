import uuid
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


UserRole = Literal["admin", "teacher", "student", "parent"]


class UserSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    phone: Optional[str] = None
    role: UserRole
    is_active: bool
    profile_id: Optional[uuid.UUID] = None
