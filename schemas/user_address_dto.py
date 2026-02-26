from pydantic import BaseModel, Field

from database_models.user_address import UserAddress


class UserAddressRequestDto(BaseModel):
    id: str = Field(None)
    name: str = Field(..., min_length=1, description="name can't be Null/Empty")
    phone_number: str = Field(..., min_length=1, description="phone_number can't be Null/Empty")
    state: str = Field(..., min_length=1, description="state can't be Null'")
    city: str = Field(..., min_length=1, description="city can't be Null'")
    pincode: str = Field(..., min_length=1, description="pincode can't be Null'")
    address: str = Field(..., min_length=1, description="address can't be Null'")
    default: bool = Field(False)
    email: str = Field(None)


def address_to_dto(address: UserAddress):
    email = None
    if address.user:
        email = address.user.email
    dto = UserAddressRequestDto(
        id=address.id,
        name=address.name,
        phone_number=address.phone_number,
        state=address.state,
        city=address.city,
        pincode=address.pincode,
        address=address.address,
        default=address.default,
        email=email
    )
    return dto.model_dump(exclude_none=True)
