
from pydantic import Field
from typing import List, Optional

from pydantic import BaseModel

from database_models.user_management.orders import Order, TemporaryOrder
from schemas.cart_dto import SKUResponseDto
from schemas.sku_dto import sku_dto_user


class OrderItemRequestDto(BaseModel):
    user_address_id: str = Field(..., min_length=1, description="address id can't be Null/Empty")
    cart_item_id: List[str] = Field(..., min_length=1, description="cart item id can't'")


class OrderItemResponseDto(BaseModel):
    id: str
    order_id: Optional[str] = Field(None)
    payment_id: Optional[str] = Field(None)
    payment_status: Optional[str] = Field(None)
    total_amount: float = 0
    total_items: int = 0
    order_date: Optional[str] = Field(None)
    status: Optional[str] = Field(None)
    user_name: Optional[str] = Field(None)
    delivery_city: Optional[str] = Field(None)
    user_address: Optional[str] = Field(None)
    items: List[SKUResponseDto] = Field(None)


def order_to_dto(order: Order):
    items = []

    for item in order.items:
        items.append(SKUResponseDto(
            id=item.id,
            sku_id=item.sku_id,
            quantity=item.quantity,
            price=item.price,
            sku_dto=sku_dto_user(item.sku)
        ))

    dto = OrderItemResponseDto(
        id=order.id,
        order_id=order.order_id,
        payment_id=order.payment_id,
        payment_status=order.payment_status,
        total_amount=order.total_amount,
        total_items=order.total_items,
        order_date=str(order.order_date),
        status=order.order_status,
        user_address=order.user_address,
        delivery_city=order.delivery_city,
        items=items
    )
    return dto.model_dump(exclude_none=True)


def order_management_dto(order: Order):
    user_name = None
    if order.user_address:
        user_name = order.user_address.split('\n')[0].split(': ')[1]
    dto = OrderItemResponseDto(
        id=order.id,
        order_id=order.order_id,
        payment_id=order.payment_id,
        payment_status=order.payment_status,
        total_amount=order.total_amount,
        total_items=order.total_items,
        order_date=str(order.order_date),
        status=order.order_status,
        user_name=user_name,
        delivery_city=order.delivery_city,
    )
    return dto.model_dump(exclude_none=True)


class PaymentDto(BaseModel):
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str


def temporary_order_to_dto(order: TemporaryOrder):
    dto = OrderItemResponseDto(
        id=order.id,
        order_id=order.order_id,
        total_amount=order.total_amount,

    )
    return dto.model_dump(exclude_none=True)


class CheckOutDto(BaseModel):
    email: str = Field(..., min_length=1, description="email id can't be Null/Empty")
    phone_number: str = Field(..., min_length=1, description="phone number can't be Null/Empty")
    country_code: str = Field(..., min_length=1, description="Country code can't be Null/Empty")
    name: str = Field(..., min_length=1, description="name can't be Null/Empty")
    state: str = Field(..., min_length=1, description="state can't be Null'")
    city: str = Field(..., min_length=1, description="city can't be Null'")
    pincode: str = Field(..., min_length=1, description="pincode can't be Null'")
    address: str = Field(..., min_length=1, description="address can't be Null/Empty")
    cart_item_id: List[str] = Field(..., min_length=1, description="cart item id can't'")


class OrderFilterDto(BaseModel):
    page_no: int = 0
    page_size: int = 0
    order_status: str = Field(None)
    payment_status: str = Field(None)
    from_date: Optional[str] = Field(None)
    to_date: Optional[str] = Field(None)
    search_key: Optional[str] = Field(None)
