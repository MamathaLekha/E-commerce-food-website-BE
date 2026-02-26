from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.app_user_dto import UserInformation
from schemas.cart_dto import CartRequestDto,  CartItemIdsDto
from security.jwt_role_security import HasRole
from service import cart_service

cart_router = APIRouter()
service = cart_service


@cart_router.post("/add-to-cart")
async def add_to_cart(dto: CartRequestDto, db: Session = Depends(get_db),
                      token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await service.save_to_cart(token.username, dto, False, db)
    return response


@cart_router.post("/add-to-cart-session-token")
async def save_to_cart_session_token(dto: CartRequestDto, db: Session = Depends(get_db)):
    response = await service.save_to_cart_session_token(dto, False, db)
    return response


@cart_router.delete('/delete-cart/{item_id}')
async def delete_cart_item(item_id: str, db: Session = Depends(get_db)):
    response = await service.delete_cart_item(item_id, db)
    return response


@cart_router.get('/view-cart')
async def view_cart(db: Session = Depends(get_db),
                    token: UserInformation = Depends(HasRole([AppUserRole.ADMIN, AppUserRole.CUSTOMER]))):
    response = await service.view_cart(token.username, db)
    return response


@cart_router.get('/view-cart-session-token/{session_token}')
async def view_cart_session_token(session_token: str, db: Session = Depends(get_db)):
    response = await service.view_cart_session_token(session_token, db)
    return response


@cart_router.post('/item_summary')
async def item_summary(item_id: CartItemIdsDto, db: Session = Depends(get_db)):
    response = await service.item_summary(item_id, db)
    return response


@cart_router.post('/buy-now')
async def buy_now(item_id: CartRequestDto, db: Session = Depends(get_db)):
    response = await service.buy_now(item_id, db)
    return response


@cart_router.get("/items")
async def read_items(session_token: str = Header(None)):
    # Check if the session_token is None
    if session_token is None:
        raise HTTPException(status_code=400, detail="Session token not found")

    return {"session_token": session_token}
