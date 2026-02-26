from pydantic import BaseModel, Field

from database_models.contact_us import ContactUs


class ContactUsDto(BaseModel):
    id: str = Field(None)
    name: str = Field(..., min_length=1, max_length=255, description=" name can't be Null/Empty")
    email: str = Field(..., min_length=1, max_length=255, description="email can't be Null/Empty")
    phone_number: str = Field(..., min_length=10, max_length=20, description="phone number should be 10 digits long")
    country_code: str = Field(..., min_length=1, description="country code can't be Null/Empty")
    message: str = Field(..., min_length=1, description="message can't be Null/Empty")
    privacy_policy_selected: bool = False
    created_at: str = Field(None)


def contact_us_to_dto(contact_us: ContactUs):
    dto = ContactUsDto(
        id=contact_us.id,
        name=contact_us.name,
        email=contact_us.email,
        phone_number=contact_us.phone_number,
        country_code=contact_us.country_code,
        message=contact_us.message,
        privacy_policy_selected=contact_us.privacy_policy_selected,
        created_at=str(contact_us.created_at)
    )
    return dto.model_dump(exclude_none=True)
