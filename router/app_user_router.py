from typing import Optional

from fastapi import APIRouter, Depends, Form
from sqlalchemy.orm import Session
from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.app_user_dto import ResetPasswordDto
from schemas.app_user_dto import AppUserRequestDto, UserInformation
from schemas.user_address_dto import UserAddressRequestDto
from security import session_token
from security.jwt_role_security import HasRole
from service import app_user_service, user_address_service
from fastapi import  Request, Response

user_router = APIRouter()
service = app_user_service
address_service = user_address_service
session_service = session_token


@user_router.get('/session-token')
async def generate_token(request: Request, response: Response):
    response = await session_service.get_token(request, response)
    return response


@user_router.post('/save')
async def save_user(dto: AppUserRequestDto, db: Session = Depends(get_db)):
    response = await service.save_app_user(dto, db)
    return response

@user_router.get("/get-user-list-by-email/{email}")
async def get_user_list_by_email(email: str, db: Session = Depends(get_db)):
    response = await service.get_user_list_by_email(email, db)
    return response
@user_router.delete('/delete/{user_id}')
async def delete_user(user_id: str, db: Session = Depends(get_db)):
    response = await service.delete_user(user_id, db)
    return response


@user_router.get('/get-all')
async def get_all_users(db: Session = Depends(get_db)):
    response = await service.get_all_users(db)
    return response


@user_router.post('/login')
async def login(username: str = Form(...), password: str = Form(...), session_token: Optional[str] = Form(None),
                db: Session = Depends(get_db)):
    response = await service.login_and_session_token(username, password, session_token, db)
    return response


@user_router.post("/log-out")
async def logout(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER])),
                 db: Session = Depends(get_db)):
    response = await service.logout(token.username, db)
    return response


@user_router.put('/forgot-password')
async def forget_password(dto: ResetPasswordDto, db: Session = Depends(get_db)):
    response = await service.forget_password(dto, db)
    return response


@user_router.put('/reset_password')
async def rest_password(dto: ResetPasswordDto, db: Session = Depends(get_db)):
    response = await service.rest_password(dto, db)
    return response


@user_router.post('/save-address')
async def save_address(dto: UserAddressRequestDto, db: Session = Depends(get_db),
                       token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await address_service.save_address(dto, token.username, db)
    return response


@user_router.get('/my-address')
async def get_my_address(db: Session = Depends(get_db),
                         token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await address_service.get_my_address(token.username, db)
    return response


@user_router.delete('/delete-address/{address_id}')
async def delete_address(address_id: str, db: Session = Depends(get_db),
                         token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await address_service.delete_address(address_id, token.username, db)
    return response


@user_router.put('/update_address_default/{address_id}')
async def update_address_default(address_id: str, db: Session = Depends(get_db),
                                 token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await address_service.update_address_default(address_id, db)
    return response
