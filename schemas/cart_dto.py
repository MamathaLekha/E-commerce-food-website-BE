from typing import List, Optional

from pydantic import BaseModel, Field

from database_models.user_management.cart import Cart, TemporaryCart, CartItem
from schemas.sku_dto import SkuResponseDto, sku_dto_user


class CartRequestDto(BaseModel):
    id: str = Field(None)
    user_address_id: str = Field(None)
    sku_id: str = Field(..., min_length=1, description='SKU id required')
    quantity: int = Field(..., gt=0, description='quantity should be greater than 0')
    session_token: str = Field(None)
    auth_token: str = Field(None)


class CookiesRequestDto(BaseModel):
    cookies: str = Field(..., min_length=1, description='cookies required')


class SKUResponseDto(BaseModel):
    id: Optional[str] = Field(None)
    sku_id: str = Field
    quantity: int = Field
    price: float = Field
    sku_dto: SkuResponseDto = Field(None)


class CartResponseDto(BaseModel):
    cart_id: Optional[str] = Field(None)
    total_items: int = Field
    total_price: float = Field
    total_products: float = 0
    items: List[SKUResponseDto] = Field(None)


def cart_to_dto(cart: Cart):
    items = []
    total_products = 0
    total_price=0
    for item in cart.items:
        total_products += 1
        if item.sku.is_active==True:
            total_price += item.price
        items.append(SKUResponseDto(
            id=item.id,
            sku_id=item.sku_id,
            quantity=item.quantity,
            price=item.price,
            sku_dto=sku_dto_user(item.sku)
        ))

    dto = CartResponseDto(
        cart_id=cart.id,
        total_items=cart.total_items,
        total_price=total_price,
        total_products=total_products,
        items=items)
    return dto.model_dump(exclude_none=True)


class CartItemIdsDto(BaseModel):
    item_ids: List[str]
    is_login: bool


def temp_cart_to_dto(cart: TemporaryCart):
    dto = CartResponseDto(
        cart_id=cart.id,
        total_items=cart.total_items,
        total_price=cart.total_price)
    return dto.model_dump(exclude_none=True)


def temp_cart_to_dto_with_items(cart: TemporaryCart, items_list: List[CartItem]):
    items = []
    total_products = 0
    total_price = 0
    if items_list:
        for item in items_list:
            total_products += 1
            if item.sku.is_active == True:
                total_price += item.price
            items.append(SKUResponseDto(
                id=item.id,
                sku_id=item.sku_id,
                quantity=item.quantity,
                price=item.price,
                sku_dto=sku_dto_user(item.sku)
            ))
    dto = CartResponseDto(
        cart_id=cart.id,
        total_items=cart.total_items,
        total_price=total_price,
        total_products=total_products,
        items=items)
    return dto.model_dump(exclude_none=True)
