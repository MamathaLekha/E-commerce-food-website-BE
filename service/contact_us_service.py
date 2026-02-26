from fastapi import Depends
from sqlalchemy.orm import Session
from typing import  Any

from database_models.contact_us import ContactUs
from db_connection.connection import get_db
from schemas.contact_us_dto import ContactUsDto, contact_us_to_dto
from validations.validator import proper_text_case
from schemas.generic_response import GenericResponse
from global_exception_handler.custom_exception import IdNotFoundException


async def save_contact_us(dto: ContactUsDto, db: Session = Depends(get_db)):
    db_contact_us = db.query(ContactUs).filter(ContactUs.id == dto.id).first()
    msg = "Your request has been submitted successfully"
    if db_contact_us:
        db_contact_us.name = proper_text_case(dto.name)
        db_contact_us.email = proper_text_case(dto.email)
        db_contact_us.phone_number = dto.phone_number
        db_contact_us.country_code = dto.country_code
        db_contact_us.message = proper_text_case(dto.message)
        db_contact_us.privacy_policy_selected = dto.privacy_policy_selected
        # msg = "Contact Us updated successfully"

    else:
        db_contact_us = ContactUs(name=proper_text_case(dto.name),
                                  email=proper_text_case(dto.email),
                                  phone_number=dto.phone_number,
                                  country_code=dto.country_code,
                                  message=proper_text_case(dto.message),
                                  privacy_policy_selected=dto.privacy_policy_selected)
        db.add(db_contact_us)
    db.commit()
    return GenericResponse(code=200, message=msg, payload=contact_us_to_dto(db_contact_us))


async def delete_contact_us(contact_us_id: str, db: Session = Depends(get_db)):
    db_contact_us = db.query(ContactUs).filter(ContactUs.id == contact_us_id).first()
    if not db_contact_us:
        raise IdNotFoundException("Contact Us not found")
    db.delete(db_contact_us)
    db.commit()
    return GenericResponse(code=200, message="Contact Us deleted successfully")


async def get_all_contact_us(db: Session = Depends(get_db)):
    contact_us: Any = db.query(ContactUs).all()
    dtos = []
    for contact_us_item in contact_us:
        dtos.append(contact_us_to_dto(contact_us_item))
    return GenericResponse(code=200, payload=dtos)
