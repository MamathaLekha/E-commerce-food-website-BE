from sqlalchemy import Column, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from database_models.base_entity import BaseEntity
from enums.table_name import TableName


class UserAddress(BaseEntity):
    __tablename__ = TableName.USER_ADDRESS
    name = Column(String(255))
    phone_number = Column(String(40), index=True)
    state = Column(String(50), index=True)
    city = Column(String(50), index=True)
    pincode = Column(String(50))
    address = Column(String)
    default = Column(Boolean)
    user_id = Column(String, ForeignKey('app_user.id'), nullable=False, index=True)
    user = relationship('AppUser',back_populates='my_address')  # MANY TO ONE