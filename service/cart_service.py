from typing import Optional, Any

from fastapi import Depends
from sqlalchemy.orm import Session

from database_models.app_user import AppUser
from database_models.core.sku import SKU
from database_models.user_management.cart import Cart, CartItem, TemporaryCart
from db_connection.connection import get_db
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException
from schemas.cart_dto import CartRequestDto, cart_to_dto, CartResponseDto, SKUResponseDto, \
    CartItemIdsDto, temp_cart_to_dto, temp_cart_to_dto_with_items
from schemas.generic_response import GenericResponse
from schemas.sku_dto import sku_dto_user
from decimal import Decimal

from security.jwt_role_security import get_current_user_token

cart_item_not_found = 'Cart item not found'


def find_by_email_phone_number(user_name: str, db: Session):
    db_user = db.query(AppUser).where(AppUser.phone_number_country_code == user_name).first()
    if not db_user:
        db_user = db.query(AppUser).where(AppUser.email == user_name).first()
    if db_user:
        return db_user
    else:
        raise IdNotFoundException("User not found")


def find_sku_by_id(sku_id: str, db: Session):
    db_sku: Optional[SKU] = db.query(SKU).filter(SKU.id == sku_id).first()
    if db_sku:
        if db_sku.is_active == False:
            raise InvalidRequestException("Product is not available")
        return db_sku
    else:
        raise IdNotFoundException("SKU not found")


def save_cart_items(dto: CartRequestDto, cart_id: str, is_buy_now: bool, db: Session = Depends(get_db)):
    db_sku = find_sku_by_id(dto.sku_id, db)
    if(db_sku.is_active==False):
        raise InvalidRequestException("Product is not available")
    db_item: Optional[CartItem] = db.query(CartItem).filter(CartItem.cart_id == cart_id,
                                                            CartItem.sku_id == dto.sku_id).first()
    if is_buy_now and db_item:
        db_item.quantity +=dto.quantity
        db_item.price = db_item.quantity * db_sku.price
    elif dto.id:
        db_cart_item = db.query(CartItem).filter(CartItem.id == dto.id).first()
        if not db_cart_item:
            raise IdNotFoundException(cart_item_not_found)
        db_cart_item.quantity = dto.quantity
        db_cart_item.price = dto.quantity * db_sku.price
    elif db_item:
        db_item.quantity += dto.quantity
        db_item.price = db_item.quantity * db_sku.price
    else:
        db_cart_item = CartItem(
            cart_id=cart_id,
            sku_id=dto.sku_id,
            quantity=dto.quantity,
            price=dto.quantity * db_sku.price
        )
        db.add(db_cart_item)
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


async def save_to_cart(user_name: str, dto: CartRequestDto, is_buy_now: bool, db: Session = Depends(get_db)):
    db_user = find_by_email_phone_number(user_name, db)
    db_user_id: str = db_user.id
    db_user_cart = db.query(Cart).filter(Cart.user_id == db_user_id).first()
    msg = "Cart Updated Successfully"
    if not db_user_cart:
        msg = "Cart Saved Successfully"
        db_user_cart = Cart(user_id=db_user_id)
        db.add(db_user_cart)
        db.commit()
    db_user_cart_id: str = db_user_cart.id
    save_cart_items(dto, db_user_cart_id, is_buy_now, db)
    update_cart_price(db, db_user_cart)

    return GenericResponse(code=200, message=msg, payload=cart_to_dto(db_user_cart))


async def save_to_cart_session_token(dto: CartRequestDto, is_buy_now: bool, db: Session = Depends(get_db)):
    db_temp_cart = db.query(TemporaryCart).filter(TemporaryCart.session_token == dto.session_token).first()
    msg = "Cart Updated Successfully"
    if not db_temp_cart:
        msg = "Cart Saved Successfully"

        db_temp_cart = TemporaryCart(session_token=dto.session_token)
        db.add(db_temp_cart)
        db.commit()
    save_cart_items_session_token(dto, db_temp_cart.id, is_buy_now, db)
    update_cart_price_session(db, db_temp_cart)
    return GenericResponse(code=200, message=msg, payload=temp_cart_to_dto(db_temp_cart))


def save_cart_items_session_token(dto: CartRequestDto, temp_cart_id: str, is_buy_now: bool,
                                  db: Session = Depends(get_db)):
    db_sku = find_sku_by_id(dto.sku_id, db)
    if (db_sku.is_active == False):
        raise InvalidRequestException("Product is not available")
    db_item = db.query(CartItem).filter(CartItem.temporary_cart_id == temp_cart_id,
                                        CartItem.sku_id == dto.sku_id).first()
    if is_buy_now and db_item:
        db_item.quantity += dto.quantity
        db_item.price = db_item.quantity * db_sku.price
    elif dto.id:
        db_cart_item = db.query(CartItem).filter(CartItem.id == dto.id).first()
        if not db_cart_item:
            raise IdNotFoundException(cart_item_not_found)
        db_cart_item.quantity = dto.quantity
        db_cart_item.price = dto.quantity * db_sku.price
    elif db_item:
        db_item.quantity += dto.quantity
        db_item.price = db_item.quantity * db_sku.price
    else:
        db_cart_item = CartItem(
            temporary_cart_id=temp_cart_id,
            sku_id=dto.sku_id,
            quantity=dto.quantity,
            price=dto.quantity * db_sku.price
        )
        db.add(db_cart_item)
    db.commit()


def update_cart_price_session(db, temp_cart):
    db_items_list = db.query(CartItem).filter(CartItem.temporary_cart_id == temp_cart.id).all()
    quantity = 0
    total_price = 0
    for item in db_items_list:
        quantity += item.quantity
        total_price += Decimal(item.price)
    temp_cart.total_items = quantity
    temp_cart.total_price = total_price
    db.commit()


async def delete_cart_item(cart_item_id: str, db: Session = Depends(get_db)):
    db_cart_item = db.query(CartItem).filter(CartItem.id == cart_item_id).first()
    if not db_cart_item:
        raise IdNotFoundException(cart_item_not_found)
    db_cart = None
    temp_cart = None
    if db_cart_item.cart_id:
        db_cart = db_cart_item.cart
    if db_cart_item.temporary_cart_id:
        temp_id: str = db_cart_item.temporary_cart_id
        temp_cart = db.query(TemporaryCart).filter(TemporaryCart.id == temp_id).first()
    db.delete(db_cart_item)
    db.commit()
    if db_cart:
        update_cart_price(db, db_cart)
    if temp_cart:
        update_cart_price_session(db, temp_cart)
    return GenericResponse(code=200, message="Cart item deleted successfully")


async def view_cart(user_name: str, db: Session = Depends(get_db)):
    db_user = find_by_email_phone_number(user_name, db)
    db_user_id: str = db_user.id
    db_user_cart: Optional[Cart] = db.query(Cart).filter(Cart.user_id == db_user_id).first()
    if db_user_cart:
        return GenericResponse(code=200, payload=cart_to_dto(db_user_cart))
    else:
        return GenericResponse(code=200, payload=[])


async def view_cart_session_token(session_token: str, db: Session = Depends(get_db)):
    db_temp_cart: Optional[TemporaryCart] = db.query(TemporaryCart).filter(
        TemporaryCart.session_token == session_token).first()
    if db_temp_cart:
        db_temp_cart_id: str = db_temp_cart.id
        db_items: Any = db.query(CartItem).filter(CartItem.temporary_cart_id == db_temp_cart_id).order_by(
            CartItem.created_at.desc()).all()
        return GenericResponse(code=200, payload=temp_cart_to_dto_with_items(db_temp_cart, db_items))
    else:
        return GenericResponse(code=200, payload=[])


async def item_summary(request: CartItemIdsDto, db: Session = Depends(get_db)):
    db_items_list = db.query(CartItem).filter(CartItem.id.in_(request.item_ids)).order_by(
        CartItem.created_at.desc()).all()

    items = []
    items_quantity = 0
    total_price = 0
    for item in db_items_list:
        if request.is_login:
            if item.cart_id is None:
                raise IdNotFoundException("Some selected items are unavailable. Please try again.")
        elif item.temporary_cart_id is None:
            raise IdNotFoundException("Some selected items are unavailable. Please try again.")
        if item.sku.is_active==True:
            items_quantity += item.quantity
            total_price += item.price
            items.append(SKUResponseDto(
                id=item.id,
                sku_id=item.sku_id,
                quantity=item.quantity,
                price=item.price,
                sku_dto=sku_dto_user(item.sku))
            )
    if len(items) == 0:
        raise IdNotFoundException("Some selected items are unavailable. Please try again.")
    dto = CartResponseDto(
        items=items,
        total_items=items_quantity,
        total_price=total_price
    )

    return GenericResponse(code=200, payload=dto.model_dump(exclude_none=True))


async def buy_now(dto: CartRequestDto, db: Session = Depends(get_db)):
    if dto.auth_token:
        username: str = get_current_user_token(dto.auth_token).username
        await save_to_cart(username, dto, True, db)
        user_id: str = find_by_email_phone_number(username, db).id
        db_cart = db.query(Cart).filter(Cart.user_id == user_id).first()
        if db_cart:
            cart_id: str = db_cart.id
            db_item = db.query(CartItem).filter(CartItem.cart_id == cart_id, CartItem.sku_id == dto.sku_id).first()
            if db_item:
                return set_item_summary(db_item)
    elif dto.session_token:
        await save_to_cart_session_token(dto, True, db)
        temp_cart = db.query(TemporaryCart).filter(TemporaryCart.session_token == dto.session_token).first()
        if temp_cart:
            temp_id: str = temp_cart.id
            db_item = db.query(CartItem).filter(CartItem.temporary_cart_id == temp_id,
                                                CartItem.sku_id == dto.sku_id).first()
            if db_item:
                return set_item_summary(db_item)

    else:
        raise InvalidRequestException("Invalid Token")


def set_item_summary(db_item):
    items = [SKUResponseDto(
        id=db_item.id,
        sku_id=db_item.sku_id,
        quantity=db_item.quantity,
        price=db_item.price,
        sku_dto=sku_dto_user(db_item.sku))]
    dto = CartResponseDto(
        items=items,
        total_items=db_item.quantity,
        total_price=db_item.price
    )
    return GenericResponse(code=200, payload=dto.model_dump(exclude_none=True))
