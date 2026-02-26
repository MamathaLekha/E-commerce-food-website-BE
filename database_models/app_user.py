
from sqlalchemy import Column, String, Boolean
from sqlalchemy.orm import relationship

from database_models.base_entity import BaseEntity
from enums.table_name import TableName
from enums.user_role import AppUserRole


class AppUser(BaseEntity):
    __tablename__ =TableName.APP_USER
    role = Column(String, default=AppUserRole.CUSTOMER, index=True)
    name = Column(String(255))
    email = Column(String(255),index=True)
    password = Column(String(255))
    phone_number = Column(String(20), index=True)
    country_code = Column(String(20), index=True)
    phone_number_country_code = Column(String, index=True)
    is_login=Column(Boolean, default=False)
    my_address = relationship('UserAddress', back_populates='user')  # ONE TO MANY
    reset_uuid=Column(String(50), index=True)
    uuid_used = Column(Boolean, default=False)
    is_first_login=Column(Boolean)