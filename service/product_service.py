from typing import Optional, Any

from fastapi import Depends
from sqlalchemy.orm import Session

from database_models.core.product import Product
from db_connection.connection import get_db
from enums.category import Category
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException
from schemas.generic_response import GenericResponse
from schemas.product_dto import ProductRequestDto, product_to_dto, UpdateProductDto
from validations.validator import proper_text_case


def find_by_id(product_id: str, db: Session):
    db_product: Optional[Product] = (db.query(Product).filter(Product.id == product_id).first())
    if db_product:
        return db_product
    else:
        raise IdNotFoundException("Product not found")


def unique_product_name(dto: ProductRequestDto, db: Session):
    db_product: Optional[Product] = db.query(Product).filter(Product.name == dto.name,
                                                             Product.category == dto.category).first()
    if db_product and (dto.id is None or db_product.id != dto.id):
        raise InvalidRequestException("Product name already exists in " + dto.category)


async def save_product(dto: ProductRequestDto, db: Session = Depends(get_db)):
    msg = "Product saved successfully"
    dto_name = proper_text_case(dto.name)
    unique_product_name(dto, db)
    if dto.id:
        db_product = find_by_id(dto.id, db)
        db_product.name = dto_name
        db_product.category = dto.category
        db_product.description = dto.description
        db_product.ingredients = dto.ingredients
        msg = "Product updated successfully"
    else:
        db_product = Product(name=dto_name,
                             category=dto.category,
                             description=dto.description,
                             ingredients=dto.ingredients)
        db.add(db_product)
    db.commit()
    return GenericResponse(code=200, message=msg, payload=product_to_dto(db_product))


async def get_by_id(product_id: str, db: Session = Depends(get_db)):
    return GenericResponse(code=200, payload=product_to_dto(find_by_id(product_id, db)))


async def delete_product(product_id, db: Session = Depends(get_db)):
    db_product = find_by_id(product_id, db)
    db.delete(db_product)
    db.commit()
    return GenericResponse(code=200, message="Product deleted successfully")


async def get_all_products(db: Session = Depends(get_db)):
    all_products: Any = db.query(Product).order_by(Product.is_active.desc()).order_by(Product.created_at.desc()).all()
    return GenericResponse(code=200, payload=[product_to_dto(product) for product in all_products])


async def get_categories():
    categories = [value for key, value in Category.__dict__.items() if not key.startswith('__') and not callable(value)]
    return GenericResponse(code=200, payload=categories)


async def product_by_category(category: str, db: Session = Depends(get_db)):
    all_products: Any = db.query(Product).filter(Product.category == category).order_by(
        Product.created_at.desc()).all()
    return GenericResponse(code=200, payload=[product_to_dto(product) for product in all_products])


async def soft_delete(product_id, db: Session = Depends(get_db)):
    db_product = find_by_id(product_id, db)
    msg = "Product de-activated successfully"
    if db_product.is_active:
        db_product.is_active = False
    else:
        db_product.is_active = True
        msg = "Product activated successfully"
    db.commit()
    return GenericResponse(code=200, message=msg)


async def update_products(dto: UpdateProductDto, db: Session = Depends(get_db)):
    db_product = find_by_id(dto.product_id, db)
    db_product.featured_products = dto.featured_products
    db_product.popular_products = dto.popular_products
    db.commit()
    return GenericResponse(code=200, message="Product updated successfully", payload=product_to_dto(db_product))
