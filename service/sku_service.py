from operator import and_
from typing import Optional, Any, List

import gridfs
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from database_models.user_management.cart import CartItem, Cart, TemporaryCart
from enums.sku_enums import Unit, Currency
from bson import ObjectId
from fastapi import Depends
from sqlalchemy.orm import Session

from database_models.core.product import Product
from database_models.core.sku import SKU
from db_connection import mongo_db_connection
from db_connection.connection import get_db
from global_exception_handler.custom_exception import IdNotFoundException, InvalidRequestException
from schemas.product_dto import product_to_dto
from schemas.sku_dto import SkuRequestDto, model_to_dto, sku_to_dto, sku_dto_user, product_to_dto_with_sku, FilterDto

from schemas.generic_response import GenericResponse

mongo_db = mongo_db_connection.db
fs = gridfs.GridFS(mongo_db)


def find_by_id(product_id: str, db: Session):
    db_product: Optional[Product] = (db.query(Product).filter(Product.id == product_id).first())
    if db_product:
        return db_product
    else:
        raise IdNotFoundException("Product not found")


def find_by_id_sku(sku_id: str, db: Session):
    db_sku: Optional[SKU] = (db.query(SKU).filter(SKU.id == sku_id).first())
    if db_sku:
        return db_sku
    else:
        raise IdNotFoundException("SKU not found")


def get_file(file_id: str, error: str = None):
    result = mongo_db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=error + " File not found")


async def save_sku(dto: SkuRequestDto, db: Session = Depends(get_db)):
    db_product = find_by_id(dto.product_id, db)
    get_file(dto.upload_cover_image, "Upload cover")
    other_images: List[str]
    if dto.other_images:
        for file_id in dto.other_images:
            get_file(file_id, "other images")
    try:
        is_price_changes=True
        msg = "SKU saved successfully"
        if dto.id:
            db_sku = find_by_id_sku(dto.id, db)
            if db_sku.product_id != dto.product_id:
                db_sku.sku_id = generate_sku_id(db, db_product.name)
            if db_sku.price!=dto.price:
                is_price_changes=True
            db_sku.category = dto.category
            db_sku.product_id = db_product.id
            db_sku.name = dto.name
            db_sku.weight = dto.weight
            db_sku.unit = dto.unit
            db_sku.price = dto.price
            db_sku.currency = dto.currency
            db_sku.keywords = dto.keywords
            db_sku.manufacturer = dto.manufacturer
            db_sku.upload_cover_image = dto.upload_cover_image
            if dto.other_images:
                db_sku.other_images = *dto.other_images,
            else:
                db_sku.other_images = []
            msg = "SKU updated successfully"
        else:
            sku_id = generate_sku_id(db, db_product.name)
            db_sku = SKU(category=dto.category,
                         name=dto.name,
                         weight=dto.weight,
                         unit=dto.unit,
                         price=dto.price,
                         currency=dto.currency,
                         keywords=dto.keywords,
                         manufacturer=dto.manufacturer,
                         upload_cover_image=dto.upload_cover_image,
                         other_images=dto.other_images,
                         product_id=db_product.id,
                         sku_id=sku_id)
            db.add(db_sku)

        db.commit()
        if is_price_changes:
            get_update_cart_items_price(db_sku.id,db_sku.price,db)
        return GenericResponse(code=200, message=msg, payload=model_to_dto(db_sku))
    except SQLAlchemyError:
        raise InvalidRequestException(detail='Price value out of range')

def get_update_cart_items_price(sku_id,price,db:Session):
        cart_items_by_sku = db.query(CartItem).filter(
            and_(
                CartItem.sku_id == sku_id,
                CartItem.cart_id.isnot(None)
            )
        ).all()
        for cart_item in cart_items_by_sku:
            cart_item.price = cart_item.quantity * price
            db_cart = db.query(Cart).filter(Cart.id == cart_item.cart_id).first()
            db.commit()
            if db_cart:
                all_cart_items = db.query(CartItem).filter(CartItem.cart_id == cart_item.cart_id).all()
                db_cart.total_price = sum(item.price for item in all_cart_items)
                db.commit()

        temp_cart_items_by_sku = db.query(CartItem).filter(
            and_(
                CartItem.sku_id == sku_id,
                CartItem.temporary_cart_id.isnot(None)
            )
        ).all()
        for cart_item in temp_cart_items_by_sku:
            cart_item.price = cart_item.quantity * price
            db_cart = db.query(TemporaryCart).filter(TemporaryCart.id == cart_item.temporary_cart_id).first()
            db.commit()
            if db_cart:
                all_cart_items = db.query(CartItem).filter(CartItem.temporary_cart_id == cart_item.temporary_cart_id).all()
                db_cart.total_price = sum(item.price for item in all_cart_items)
                db.commit()

def remove_file(db_file_id: List[str], dto_file_id: List[str]):
    if db_file_id and dto_file_id:
        for db_id in db_file_id:
            if db_id not in dto_file_id:
                fs.delete({"_id": ObjectId(db_id)})


def generate_sku_id(db, product_name):
    # Fetch the highest SKU number for the given product
    existing_skus = db.query(SKU).filter(SKU.product.has(name=product_name)).all()
    if not existing_skus:
        next_number = 1
    else:
        max_sku_id = max(int(sku.sku_id.split('-')[-1]) for sku in existing_skus)
        next_number = max_sku_id + 1

    sku_id = f"{product_name[:2].upper()}-{str(next_number).zfill(3)}"
    return sku_id


async def get_by_sku(sku_id, db: Session = Depends(get_db)):
    return GenericResponse(code=200, payload=model_to_dto(find_by_id_sku(sku_id, db)))


async def soft_delete(sku_id, db: Session = Depends(get_db)):
    db_sku = find_by_id_sku(sku_id, db)
    msg = "SKU de-activated successfully"
    if db_sku.is_active:
        db_sku.is_active = False
    else:
        db_sku.is_active = True
        msg = "SKU activated successfully"
    db.commit()
    return GenericResponse(code=200, message=msg)


async def sku_delete(sku_id, db: Session = Depends(get_db)):
    db_sku = find_by_id_sku(sku_id, db)
    db.delete(db_sku)
    db.commit()
    return GenericResponse(code=200, message="SKU deleted successfully", payload=None)


async def get_all_sku(category: str, db: Session = Depends(get_db)):
    if category == 'All':
        db_skus: Any = db.query(SKU).order_by(SKU.is_active.desc()).order_by(SKU.created_at.desc()).all()
    else:
        db_skus: Any = db.query(SKU).filter(SKU.category == category).order_by(SKU.is_active.desc()).order_by(
            SKU.created_at.desc()).all()

    return GenericResponse(code=200, payload=[model_to_dto(sku) for sku in db_skus])


async def get_all_units():
    units = [value for key, value in Unit.__dict__.items() if not key.startswith('__') and not callable(value)]
    return GenericResponse(code=200, payload=units)


async def get_all_currency():
    currency = [value for key, value in Currency.__dict__.items() if not key.startswith('__') and not callable(value)]
    return GenericResponse(code=200, payload=currency)


async def get_product_and_sku_count(category: str, db: Session = Depends(get_db)):
    if category == 'All':
        all_products: Any = db.query(Product).order_by(Product.is_active.desc()).order_by(
            Product.created_at.desc()).all()
    else:
        all_products: Any = db.query(Product).filter(Product.category == category).order_by(
            Product.is_active.desc()).order_by(
            Product.created_at.desc()).all()
    dtos = []
    for product in all_products:
        dto = product_to_dto(product)
        product_id: str = product.id
        dto.total_sku = db.query(func.count(SKU.id)).filter(SKU.product_id == product_id).scalar()
        dtos.append(dto)

    return GenericResponse(code=200, payload=dtos)


async def get_skus_by_product(product_id: str, db: Session = Depends(get_db)):
    skus: Any = db.query(SKU).filter(SKU.product_id == product_id).order_by(SKU.weight).all()
    sku_count = len(skus)
    return GenericResponse(code=200, message="SKU count " + str(sku_count), payload=[sku_to_dto(sku) for sku in skus])


# // USER API'S
async def get_sku_by_category(category: str, db: Session = Depends(get_db)):
    all_product = db.query(Product).filter(Product.category == category, Product.is_active).all()
    if not all_product:
        return GenericResponse(code=200, message='No Products created')

    dtos = []
    sku_count = 0
    for product in all_product:
        product_id: str = product.id
        sku: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.is_active).order_by(
            SKU.weight).first()
        if sku:
            dtos.append(sku_dto_user(sku))
            sku_count += 1

    return GenericResponse(code=200, message=str(sku_count) + ' Products', payload=dtos)


async def get_product_details_with_sku(product_id: str, db: Session = Depends(get_db)):
    product: Optional[Product] = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return GenericResponse(code=404, message='Product not found')
    skus = []
    skus_grams: Any = db.query(SKU).filter(SKU.product_id == product_id, SKU.unit == 'grams', SKU.is_active).order_by(
        SKU.weight).all()
    skus.extend(skus_grams)
    skus_kgs: Any = db.query(SKU).filter(SKU.product_id == product_id, SKU.unit == 'kg', SKU.is_active).order_by(
        SKU.weight).all()
    skus.extend(skus_kgs)

    return GenericResponse(code=200, payload=product_to_dto_with_sku(product, skus))


async def get_filters_sort_products(dto: FilterDto, db: Session = Depends(get_db)):
    query = db.query(Product).filter(
        Product.category == dto.category,
        Product.is_active
    )

    # Apply sorting based on `sort_by` parameter
    if dto.sort_by == 'desc':
        query = query.order_by(Product.name.desc())
    else:
        query = query.order_by(Product.name)

    all_product = query.all()

    skus = []
    for product in all_product:
        product_id: str = product.id
        get_sku_by_filters(db, dto, product_id, skus)

    if dto.sort_by == 'price_low_to_high':
        skus.sort(key=lambda x: x.price)
    elif dto.sort_by == 'price_high_to_low':
        skus.sort(key=lambda x: x.price, reverse=True)

    sku_count = 0
    dtos = []
    for sku in skus:
        dtos.append(sku_dto_user(sku))
        sku_count += 1

    return GenericResponse(code=200, message=str(sku_count) + ' Products', payload=dtos)


def get_sku_by_filters(db, dto, product_id, skus):
    if dto.price_from and dto.price_to:
        sku_list = db.query(SKU).filter(
            SKU.product_id == product_id,
            SKU.is_active,
            SKU.price.between(dto.price_from, dto.price_to)
        ).all()
        skus.extend(sku_list)
    else:
        sku: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.is_active).order_by(
            SKU.weight).first()
        if sku:
            if sku.unit == Unit.KG:
                sku_gram: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.unit == 'grams',
                                                               SKU.is_active).order_by(
                    SKU.weight).first()
                if sku_gram:
                    skus.append(sku_gram)
                else:
                    skus.append(sku)
            else:
                skus.append(sku)


async def get_featured_products(db: Session = Depends(get_db)):
    all_product = db.query(Product).filter(Product.featured_products , Product.is_active).order_by(Product.created_at.desc())
    dtos = []
    for product in all_product:
        product_id: str = product.id

        sku: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.is_active).order_by(
            SKU.weight).first()
        if sku:
            if sku.unit == Unit.KG:
                sku_gram: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.unit == 'grams',
                                                               SKU.is_active).order_by(SKU.weight).first()
                if sku_gram:
                    dtos.append(sku_dto_user(sku_gram))
                else:
                    dtos.append(sku_dto_user(sku))
            else:
                dtos.append(sku_dto_user(sku))
    return GenericResponse(code=200, payload=dtos)


async def get_popular_products(db: Session = Depends(get_db)):
    all_product = db.query(Product).filter(Product.popular_products, Product.is_active).order_by(Product.created_at.desc())
    dtos = []
    for product in all_product:
        product_id: str = product.id

        sku: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.is_active).order_by(
            SKU.weight).first()
        if sku:
            if sku.unit == Unit.KG:
                sku_gram: Optional[SKU] = db.query(SKU).filter(SKU.product_id == product_id, SKU.unit == 'grams',
                                                               SKU.is_active).order_by(SKU.weight).first()
                if sku_gram:
                    dtos.append(sku_dto_user(sku_gram))
                else:
                    dtos.append(sku_dto_user(sku))
            else:
                dtos.append(sku_dto_user(sku))
    return GenericResponse(code=200, payload=dtos)
