from sqlalchemy import Column, String, ForeignKey, Float, NUMERIC
from sqlalchemy.orm import relationship

from database_models.base_entity import BaseEntity
from db_connection.connection import Base, engine
from enums.table_name import TableName
from sqlalchemy.types import JSON

# Base.metadata.create_all(bind=engine)


class SKU(BaseEntity):
    __tablename__ = TableName.SKU
    category = Column(String, nullable=False, index=True)
    product_id = Column(String, ForeignKey('products.id'), nullable=False, index=True)
    product = relationship('Product')  # MANY TO ONE
    name = Column(String(255), nullable=False, index=True)
    weight = Column(Float(50) , index=True)
    unit = Column(String(50),  index=True)
    price = Column(NUMERIC(20,2),index=True)
    currency = Column(String(30), index=True)
    keywords = Column(String)
    manufacturer = Column(String)
    upload_cover_image = Column(String(50), index=True)
    other_images = Column(JSON, default=list)
    sku_id = Column(String, index=True)
