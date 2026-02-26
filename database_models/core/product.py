from sqlalchemy import String, Column, Boolean

from database_models.base_entity import BaseEntity
from enums.table_name import TableName




class Product(BaseEntity):
    __tablename__ = TableName.PRODUCTS
    name = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False, index=True)
    description = Column(String)
    ingredients = Column(String)
    featured_products = Column(Boolean,default=False)
    popular_products = Column(Boolean,default=False)
