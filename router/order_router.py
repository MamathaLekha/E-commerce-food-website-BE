from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.app_user_dto import UserInformation
from schemas.order_dto import OrderItemRequestDto, PaymentDto, CheckOutDto, OrderFilterDto
from security.jwt_role_security import HasRole
from service import order_service

order_router = APIRouter()
service = order_service


@order_router.post("/save-order")
async def save_order(dto: OrderItemRequestDto, db: Session = Depends(get_db),
                     token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await service.save_order(dto, token.username, False, db)
    return response


@order_router.get("/my-orders")
async def get_my_orders(db: Session = Depends(get_db),
                        token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await service.get_my_orders(token.username, db)
    return response


@order_router.get("/get-order/{order_id}")
async def get_order_by_id(order_id: str, db: Session = Depends(get_db)):
    response = await service.get_order_by_id(order_id, db)
    return response


@order_router.get("/order-management/{page_no}/{page_size}")
async def order_management(page_no: int, page_size: int, db: Session = Depends(get_db),
                           token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.order_management(page_no, page_size, db)
    return response


@order_router.post("/order-management-filter")
async def order_filter(dto: OrderFilterDto, db: Session = Depends(get_db),
                       token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.order_filter(dto, db)
    return response


@order_router.put("/status-management/{order_id}/{status}")
async def status_management(order_id: str, status: str, db: Session = Depends(get_db),
                            token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.status_management(order_id, status, db)
    return response


@order_router.get("/all-status")
async def get_all_status(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_all_status()
    return response


@order_router.get("/payment-status")
async def get_all_payment_status(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_all_payment_status()
    return response


@order_router.put('/find_payment_details')
async def find_payment_details_in_payment(dto: PaymentDto, db: Session = Depends(get_db)):
    response = await service.find_payment_details_in_payment(dto, db)
    return response


@order_router.post('/save-order-session-token')
async def save_order_session_token(dto: CheckOutDto, db: Session = Depends(get_db)):
    response = await service.save_order_session_token(dto, db)
    return response

@order_router.put('/send-emails/{id}')
def generate_order_confirmation_email(id: str, db: Session = Depends(get_db)):
    return service.generate_order_confirmation_email(id, db)

@order_router.put('/send-sms/{number}')
def generate_order_confirmation_email(number: str):
    return service.send_sms_for_order(number)
