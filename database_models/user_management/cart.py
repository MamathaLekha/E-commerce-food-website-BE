from sqlalchemy import Column, String, ForeignKey, Integer, Float, desc, NUMERIC
from sqlalchemy.orm import relationship

from database_models.base_entity import BaseEntity
from enums.table_name import TableName

class CartItem(BaseEntity):
    __tablename__ = TableName.CART_ITEM
    cart_id = Column('cart_id', String, ForeignKey('cart.id'))
    cart = relationship('Cart',back_populates='items')  # MANY TO ONE
    sku_id = Column('sku_id', String, ForeignKey('sku.id'))
    sku = relationship('SKU')  # MANY TO ONE
    quantity = Column(Integer)
    price = Column(NUMERIC(20, 2), index=True)
    order_id = Column('order_id', String, ForeignKey('order.id'))
    order = relationship('Order', back_populates='items')  # MANY TO ONE
    temporary_order_id = Column(String(255))
    temporary_cart_id = Column(String(255))


class Cart(BaseEntity):
    __tablename__ = TableName.CART
    user_id = Column('user_id', String, ForeignKey('app_user.id'))
    user = relationship('AppUser')  # MANY TO ONE
    total_items = Column(Integer)
    total_price = Column(NUMERIC(20, 2), index=True)
    items = relationship('CartItem', back_populates='cart',
                         order_by=desc(CartItem.created_at))  # ONE TO MANY


class TemporaryCart(BaseEntity):
    __tablename__ = TableName.TEMPORARY_CART
    session_token=Column(String(255),unique=True)
    total_items=Column(Integer)
    total_price=Column(NUMERIC(20, 2), index=True)
