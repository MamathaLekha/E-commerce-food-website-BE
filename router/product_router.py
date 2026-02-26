from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.app_user_dto import UserInformation
from schemas.product_dto import ProductRequestDto, UpdateProductDto
from security.jwt_role_security import HasRole
from service import product_service

product_router = APIRouter()


@product_router.post("/save-products")
async def save_product(dto: ProductRequestDto, db: Session = Depends(get_db),
                       token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.save_product(dto, db)
    return response


@product_router.get("/get-by-product/{product_id}")
async def get_by_id(product_id: str, db: Session = Depends(get_db),
                    token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.get_by_id(product_id, db)
    return response


@product_router.delete("/delete-product/{product_id}")
async def delete_product(product_id: str, db: Session = Depends(get_db),
                         token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.delete_product(product_id, db)
    return response


@product_router.put("/soft-delete-product/{product_id}")
async def soft_delete(product_id: str, db: Session = Depends(get_db),
                      token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.soft_delete(product_id, db)
    return response


@product_router.get('/products')
async def get_all_products(db: Session = Depends(get_db),
                           token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.get_all_products(db)
    return response


@product_router.get('/category')
async def get_all_category(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.get_categories()
    return response


@product_router.get('/product-by-category/{category}')
async def product_by_category(category: str, db: Session = Depends(get_db),
                              token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.product_by_category(category, db)
    return response


@product_router.put('/update-products')
async def update_products(dto: UpdateProductDto, db: Session = Depends(get_db),
                          token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await product_service.update_products(dto, db)
    return response
