from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.contact_us_dto import ContactUsDto
from security.jwt_role_security import HasRole
from service import contact_us_service

contact_us_router = APIRouter()


@contact_us_router.post("/save")
async def save_contact_us(dto: ContactUsDto, db: Session = Depends(get_db)):
    response = await contact_us_service.save_contact_us(dto, db)
    return response


@contact_us_router.delete("/delete/{contact_us_id}")
async def delete_contact_us(contact_us_id: str, db: Session = Depends(get_db)):
    response = await contact_us_service.delete_contact_us(contact_us_id, db)
    return response


@contact_us_router.get('/get-all')
async def get_all_contact_us(db: Session = Depends(get_db), token: AppUserRole = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await contact_us_service.get_all_contact_us(db)
    return response
