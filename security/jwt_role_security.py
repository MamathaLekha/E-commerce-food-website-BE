from datetime import timedelta, datetime, timezone
from typing import List

from database_models.app_user import AppUser
from db_connection.connection import SessionLocal
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException, \
    AccessDeniedException
from properties.dotenv import config
from fastapi.security import OAuth2PasswordBearer
import jwt
from fastapi import Depends, HTTPException
from jwt import PyJWTError

from schemas.app_user_dto import UserInformation

SECRET_KEY = config["SECRET_KEY"]
ALGORITHM = config["ALGORITHM"]
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="user/login")

credentials_error = "Invalid Credentials OR Token expired"


def create_tokens(data: dict):
    to_encode = data.copy()
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_token(data: dict, expires_delta: timedelta):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def validate_with_phone_number(user_name: str):
    db = SessionLocal()
    try:
        db_user = db.query(AppUser).where(AppUser.phone_number_country_code == user_name).first()
        if db_user is None:
            db_user = db.query(AppUser).where(AppUser.email == user_name).first()
            if db_user is None:
                raise IdNotFoundException("User not found")
        if not db_user.is_login:
            raise InvalidRequestException(credentials_error)
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        decode_token = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = decode_token.get('username')
        validate_with_phone_number(username)
        role = decode_token.get('role')
        expires_datetime: datetime = datetime.fromtimestamp(decode_token['exp'], tz=timezone.utc)
        if datetime.now(timezone.utc) > expires_datetime:
            raise AccessDeniedException(session_expired=True, detail=credentials_error)
        else:
            return UserInformation(username=username, role=role)
    except PyJWTError:
        raise AccessDeniedException(session_expired=True, detail=credentials_error)


def get_current_user_token(token: str):
    try:
        decode_token = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = decode_token.get('username')
        validate_with_phone_number(username)
        role = decode_token.get('role')
        expires_datetime: datetime = datetime.fromtimestamp(decode_token['exp'], tz=timezone.utc)
        if datetime.now(timezone.utc) > expires_datetime:
            raise AccessDeniedException(session_expired=True, detail=credentials_error)
        else:
            return UserInformation(username=username, role=role)
    except PyJWTError:
        raise AccessDeniedException(session_expired=True, detail=credentials_error)


class HasRole:
    def __init__(self, required_role: List):
        self.required_role = required_role

    def __call__(self, user_info: UserInformation = Depends(get_current_user)):
        if user_info.role not in self.required_role:
            raise HTTPException(status_code=403, detail="Forbidden: You don't have permission to access this resource")
        return user_info
