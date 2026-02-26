from typing import Optional

from pydantic import BaseModel, Field

from database_models.app_user import AppUser


class AppUserRequestDto(BaseModel):
    id: str = Field(None)
    role: str = Field(None)
    name: str = Field(None)
    email: str = Field(..., min_length=1, max_length=255, description="email can't be Null/Empty")
    password: str = Field(..., min_length=8, description="password should be at least 8 characters long")
    phone_number: str = Field(None)
    country_code: str = Field(None)
    session_token: str = Field(None)


class UserInformation:
    def __init__(self, username: str, role: str):
        self.username = username
        self.role = role


class AppUserResponsetDto(BaseModel):
    id:  Optional[str] = Field(None)
    role:  Optional[str] = Field(None)
    name:  Optional[str] = Field(None)
    email:  Optional[str] = Field(None)
    phone_number: Optional[str] = Field(None)
    country_code: Optional[str] = Field(None)
    is_first_login:Optional[bool] = Field(None)


def app_user_to_dto(user: AppUser):
    dto = AppUserResponsetDto(
        id=user.id,
        role=user.role,
        name=user.name,
        email=user.email,
        phone_number=user.phone_number,
        country_code=user.country_code,
        is_first_login=user.is_first_login
    )
    return dto.model_dump(exclude_none=True)


class ResetPasswordDto(BaseModel):
    id: str = Field(None)
    email: str = Field(None)
    new_password: str = Field(None)
    confirm_password: str = Field(None)
    url: str = Field(None)
    reset_uuid: str = Field(None)