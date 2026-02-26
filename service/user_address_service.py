from typing import Optional, Any

from fastapi import Depends
from sqlalchemy.orm import Session
from database_models.app_user import AppUser
from database_models.user_address import UserAddress
from db_connection.connection import get_db
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException
from schemas.generic_response import GenericResponse
from schemas.user_address_dto import UserAddressRequestDto, address_to_dto

user_not_found = 'User not found'


def find_user_by_email(email: str, db: Session):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == email).first()
    if db_user:
        return db_user
    else:
        raise IdNotFoundException(user_not_found)


def set_default(dto: UserAddressRequestDto, db_user_id: str, db: Session = Depends(get_db)):
    if dto.default:
        db_address = db.query(UserAddress).filter(UserAddress.user_id == db_user_id).all()
        for address in db_address:
            address.default = False
            db.commit()


async def save_address(dto: UserAddressRequestDto, user_name: str, db: Session = Depends(get_db)):
    db_user = find_user_by_email(user_name, db)
    msg = "User Address added successfully"
    set_default(dto, db_user.id, db)
    if dto.id:
        db_address = db.query(UserAddress).filter(UserAddress.id == dto.id).first()
        if not db_address:
            raise IdNotFoundException("Address not found")
        if db_address:
            db_address.name = dto.name
            db_address.phone_number = dto.phone_number
            db_address.state = dto.state
            db_address.city = dto.city
            db_address.pincode = dto.pincode
            db_address.address = dto.address
            db_address.default = dto.default
            msg = 'User Address updated successfully'
    else:
        db_address = UserAddress(
            name=dto.name,
            phone_number=dto.phone_number,
            state=dto.state,
            city=dto.city,
            pincode=dto.pincode,
            address=dto.address,
            default=dto.default,
            user_id=db_user.id)
        db.add(db_address)
    db.commit()
    return GenericResponse(code=200, message=msg, payload=address_to_dto(db_address))


async def get_my_address(user_name: str, db: Session = Depends(get_db)):
    db_user_id: str = find_user_by_email(user_name, db).id
    addresses: Any = db.query(UserAddress).filter(UserAddress.user_id == db_user_id).order_by(
        UserAddress.created_at.desc()).all()
    dtos = []
    if addresses:
        for address in addresses:
            if address.is_active:
                dtos.append(address)
            else:
                db.delete(address)
    return GenericResponse(code=200, payload=dtos)


async def delete_address(address_id: str, user_name: str, db: Session = Depends(get_db)):
    db_user_id: str = find_user_by_email(user_name, db).id
    db_address = db.query(UserAddress).filter(UserAddress.id == address_id).first()
    if not db_address:
        raise IdNotFoundException('Address not found')
    if db_user_id != db_address.user_id:
        raise InvalidRequestException(detail="You are not authorized to delete this address")
    try:
        db.delete(db_address)
        db.commit()
        return GenericResponse(code=200, message='Address deleted successfully')

    except Exception:
        db.rollback()
        raise InvalidRequestException(detail="Cannot delete address because it is referenced in orders")


async def update_address_default(address_id: str, db: Session = Depends(get_db)):
    db_address: Optional[UserAddress] = db.query(UserAddress).filter(UserAddress.id == address_id).first()
    if not db_address:
        raise IdNotFoundException('Address not found')
    default_address = db_address.default
    if default_address:
        raise InvalidRequestException('This address is already default')
    elif not default_address:
        db_address_user_id: str = db_address.user_id
        db_address_all = db.query(UserAddress).filter(UserAddress.user_id == db_address_user_id).all()
        for address in db_address_all:
            address.default = False
            db.commit()
    db_address.default = True
    db.commit()

    return GenericResponse(code=200, message='Address updated successfully', payload=address_to_dto(db_address))
