from datetime import date

from sqlalchemy import Column, String, ForeignKey, NUMERIC, Date, Integer
from sqlalchemy.orm import relationship

from database_models.base_entity import BaseEntity
from enums.table_name import TableName


class Order(BaseEntity):
    __tablename__ = TableName.ORDER
    order_id = Column(String,index=True)
    total_amount = Column(NUMERIC(20, 2), index=True)
    total_items = Column(Integer)
    order_date = Column(Date, default=date.today)
    order_status = Column(String(50))
    items = relationship('CartItem', back_populates='order')  # ONE TO MANY
    user_id = Column('user_id', String, ForeignKey('app_user.id'))
    user = relationship('AppUser')  # MANY TO ONE
    # address_id = Column('address_id', String, ForeignKey('user_address.id'))
    # address = relationship('UserAddress')  # MANY TO ONE
    user_address =Column(String)
    delivery_city=Column(String(255))
    payment_id=Column(String,index=True)
    payment_status=Column(String,index=True)

class TemporaryOrder(BaseEntity):
    __tablename__ = TableName.TEMPORARY_ORDER
    order_id = Column(String,index=True)
    total_amount = Column(NUMERIC(20, 2), index=True)
    total_items = Column(Integer)
    user_id = Column(String(255))
    address_id = Column(String(255))

