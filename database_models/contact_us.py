from sqlalchemy import String, Column, Boolean

from database_models.base_entity import BaseEntity
from enums.table_name import TableName


class ContactUs(BaseEntity):
    __tablename__ = TableName.CONTACT_US
    name=Column(String(255))
    email=Column(String(255))
    phone_number = Column(String(20), index=True)
    country_code = Column(String(20), index=True)
    message=Column(String)
    privacy_policy_selected=Column(Boolean)

