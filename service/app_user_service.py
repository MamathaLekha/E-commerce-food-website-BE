from datetime import datetime, timedelta
from typing import Optional, Any
from uuid import uuid4

from fastapi.security import OAuth2PasswordRequestForm

from fastapi import Depends
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database_models.app_user import AppUser
from database_models.user_management.cart import CartItem, TemporaryCart, Cart
from db_connection.connection import get_db
from enums.user_role import AppUserRole
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException
from properties.dotenv import config
from schemas.app_user_dto import AppUserRequestDto, app_user_to_dto, ResetPasswordDto
from schemas.generic_response import GenericResponse
from security.jwt_role_security import create_token
from service.mail_service import send_email

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
user_not_found = 'User not found'
invalid_password = "Invalid password"
TOKEN_EXPIRE_TIME = int(config['TOKEN_EXPIRE_TIME'])


def find_user_by_email(email: str, db: Session):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == email).first()
    if db_user:
        return db_user
    else:
        raise IdNotFoundException(user_not_found)


def find_user_by_phone_number_with_code(phone_number: str, db: Session):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.phone_number_country_code == phone_number).first()
    if db_user:
        return db_user
    else:
        raise IdNotFoundException(user_not_found)


def unique_user_email(dto: AppUserRequestDto, db: Session):
    db_user: Optional[AppUser] = db.query(AppUser).filter(AppUser.email == dto.email).first()
    if db_user and (dto.id is None or db_user.id != dto.id) and db_user.password:
        raise InvalidRequestException("email already exists")


async def get_user_list_by_email(email: str, db: Session):
    db_user_list = db.query(AppUser).where(AppUser.email == email).all()
    return db_user_list


async def save_app_user(dto: AppUserRequestDto, db: Session = Depends(get_db)):
    unique_user_email(dto, db)
    phone_number_country_code = None
    hashed_password = pwd_context.hash(dto.password)
    role = AppUserRole.CUSTOMER
    db_user = db.query(AppUser).filter(AppUser.email == dto.email, AppUser.is_active == False).first()

    if dto.role:
        role = dto.role
    if dto.phone_number:
        if not dto.country_code:
            raise InvalidRequestException("country_code is required")
        else:
            phone_number_country_code = dto.country_code + " " + dto.phone_number

    if dto.id:
        db_user: Optional[AppUser] = db.query(AppUser).filter(AppUser.id == dto.id).first()
        if not db_user:
            raise IdNotFoundException(user_not_found)
        db_user.name = dto.name
        db_user.email = dto.email
        db_user.phone_number_country_code = phone_number_country_code
        db_user.phone_number = dto.phone_number,
        db_user.country_code = dto.country_code
        db_user.password = hashed_password
        db_user.updated_at = datetime.now()
        db.commit()
        db.refresh(db_user)
        return GenericResponse(code=200, message="App user updated successfully", payload=app_user_to_dto(db_user))
    elif db_user:
        db_user.password = hashed_password
        db_user.name = dto.name
        db_user.is_active = True
        db.commit()
        return login_after_new_account(db_user.email, db_user.password, db)

    else:
        db_user = AppUser(role=role,
                          name=dto.name,
                          email=dto.email,
                          phone_number_country_code=phone_number_country_code,
                          phone_number=dto.phone_number,
                          country_code=dto.country_code,
                          password=hashed_password,
                          is_login=False,
                          is_active=True,
                          is_first_login=None
                          )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        if dto.session_token:
            save_session_cart_items_to_user_cart(db_user.id, dto.session_token, db)
        return login_after_new_account(db_user.email, db_user.password, db)


def login_after_new_account(user_name: str, password: str, db: Session = Depends(get_db)):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.phone_number_country_code == user_name).first()
    if not db_user:
        db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == user_name).first()
        if not db_user:
            raise IdNotFoundException(user_not_found)
    if db_user.password != password:
        raise InvalidRequestException(detail=invalid_password)
    db_user.is_login = True
    db.commit()
    access_token = create_token({"username": user_name, "role": db_user.role},
                                expires_delta=timedelta(hours=TOKEN_EXPIRE_TIME))
    return {"code": 200, "message": "Registered & Login Successfully ", "access_token": access_token,
            "payload": app_user_to_dto(db_user)}


async def delete_user(user_id: str, db: Session = Depends(get_db)):
    db_user = db.query(AppUser).filter(AppUser.id == user_id).first()
    if not db_user:
        raise IdNotFoundException(user_not_found)
    db.delete(db_user)
    db.commit()
    return GenericResponse(code=200, message="User deleted successfully", payload=None)


async def get_all_users(db: Session = Depends(get_db)):
    users: Any = db.query(AppUser).all()
    dtos = []
    for user in users:
        dtos.append(app_user_to_dto(user))
    return GenericResponse(code=200, payload=dtos)


async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user_name = form_data.username
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.phone_number_country_code == user_name).first()
    if not db_user:
        db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == user_name).first()
        if not db_user:
            raise IdNotFoundException(user_not_found)
    if not pwd_context.verify(form_data.password, db_user.password):
        raise InvalidRequestException(detail=invalid_password)
    db_user.is_login = True
    db.commit()

    access_token = create_token({"username": user_name, "role": db_user.role},
                                expires_delta=timedelta(hours=TOKEN_EXPIRE_TIME))
    return {"code": 200, "access_token": access_token, "payload": app_user_to_dto(db_user)}


async def login_and_session_token(user_name: str, password, session_token: str, db: Session = Depends(get_db)):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.phone_number_country_code == user_name).first()
    if not db_user:
        db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == user_name).first()
        if db_user and db_user.is_active == False:
            raise IdNotFoundException(user_not_found)
        if not db_user:
            raise IdNotFoundException(user_not_found)
    if not pwd_context.verify(password, db_user.password):
        raise InvalidRequestException(detail=invalid_password)
    if db_user.is_first_login is None:
        db_user.is_first_login = True
    else:
        db_user.is_first_login = False

    db_user.is_login = True
    db.commit()
    save_session_cart_items_to_user_cart(db_user.id, session_token, db)
    access_token = create_token({"username": user_name, "role": db_user.role},
                                expires_delta=timedelta(hours=TOKEN_EXPIRE_TIME))
    return {"code": 200, "access_token": access_token, "payload": app_user_to_dto(db_user)}


async def logout(username: str, db: Session = Depends(get_db)):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.phone_number_country_code == username).first()
    if not db_user:
        db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.email == username).first()
        if not db_user:
            raise IdNotFoundException(user_not_found)
    db_user.is_login = False
    db.commit()
    return GenericResponse(code=200, message="User logged out successfully", payload=None)


async def forget_password(dto: ResetPasswordDto, db: Session = Depends(get_db)):
    db_user = find_user_by_email(dto.email, db)
    subject = 'Password Reset Request'
    reset_uuid = str(uuid4())
    reset_link = f'{dto.url}/login/signup/{db_user.id}?reset_uuid={reset_uuid}'

    body = f'''<html>
      <body>
        <p>Dear User,</p>
        <p>We received a request to reset your password. Click the link below to choose a new password:</p>
        <p><a href="{reset_link}">Reset Password</a></p>
        <p>If you did not request a password reset, please ignore this email or contact support if you have questions.</p>
        <p>Thanks,<br>The Example Team</p>
      </body>
    </html>'''

    message = send_email(dto.email, subject, body)
    db_user.reset_uuid = reset_uuid
    db_user.uuid_used = False
    db.commit()
    return GenericResponse(code=200, message=message, payload=None)


async def rest_password(dto: ResetPasswordDto, db: Session = Depends(get_db)):
    db_user: Optional[AppUser] = db.query(AppUser).where(AppUser.id == dto.id).first()
    if not db_user:
        raise IdNotFoundException(user_not_found)
    if db_user.reset_uuid and db_user.reset_uuid != dto.reset_uuid:
        raise InvalidRequestException("Invalid reset UUID")
    if db_user.uuid_used:
        raise InvalidRequestException("Reset link has already been used")
    if not dto.new_password:
        raise InvalidRequestException("Password required")
    if not dto.confirm_password:
        raise InvalidRequestException("Password required")
    # if pwd_context.verify(dto.new_password, db_user.password):
    #     raise InvalidRequestException("New password cannot be the same as the previous one")
    if dto.new_password != dto.confirm_password:
        raise InvalidRequestException("Passwords do not match")
    hashed_password = pwd_context.hash(dto.new_password)
    db_user.password = hashed_password
    db_user.uuid_used = True
    db.commit()
    return GenericResponse(code=200, message="Password reset successfully", payload=None)


def save_session_cart_items_to_user_cart(db_user_id: str, session_token: str, db: Session = Depends(get_db)):
    temp_cart = db.query(TemporaryCart).filter(TemporaryCart.session_token == session_token).first()
    if temp_cart:
        temp_id: str = temp_cart.id
        db_cart_items = db.query(CartItem).filter(CartItem.temporary_cart_id == temp_id).all()
        if db_cart_items:
            db_user_cart = db.query(Cart).filter(Cart.user_id == db_user_id).first()
            if not db_user_cart:
                db_user_cart = Cart(user_id=db_user_id)
                db.add(db_user_cart)
                db.commit()
            for item in db_cart_items:
                db_item = db.query(CartItem).filter(CartItem.sku_id == item.sku_id,
                                                    CartItem.cart_id == db_user_cart.id).first()
                if db_item:
                    db_item.quantity += item.quantity
                    db_item.price += item.price
                    db.commit()
                    db.delete(item)
                else:
                    item.temporary_cart_id = None
                    item.cart_id = db_user_cart.id
                    db.commit()
            update_cart_price(db, db_user_cart)
            temp_cart.total_items = 0
            temp_cart.total_price = 0
            db.commit()


def update_cart_price(db, db_user_cart):
    db_items_list = db.query(CartItem).filter(CartItem.cart_id == db_user_cart.id).all()
    quantity = 0
    total_price = 0
    for item in db_items_list:
        quantity += item.quantity
        total_price += item.price
    db_user_cart.total_items = quantity
    db_user_cart.total_price = total_price
    db.commit()
