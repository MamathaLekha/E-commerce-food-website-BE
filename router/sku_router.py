from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db_connection.connection import get_db
from enums.user_role import AppUserRole
from schemas.app_user_dto import UserInformation
from schemas.sku_dto import SkuRequestDto, FilterDto
from security.jwt_role_security import HasRole
from service import sku_service

sku_router = APIRouter()
service = sku_service


@sku_router.post("/save")
async def save_sku(dto: SkuRequestDto, db: Session = Depends(get_db),
                   token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.save_sku(dto, db)
    return response


@sku_router.get("/get-by-id/{sku_id}")
async def get_by_sku(sku_id: str, db: Session = Depends(get_db),
                     token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_by_sku(sku_id, db)
    return response


@sku_router.put("/soft_delete/{sku_id}")
async def soft_delete(sku_id: str, db: Session = Depends(get_db),
                      token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.soft_delete(sku_id, db)
    return response


@sku_router.delete("/delete/{sku_id}")
async def sku_delete(sku_id: str, db: Session = Depends(get_db),
                     token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.sku_delete(sku_id, db)
    return response


@sku_router.get("/get-all/{category}")
async def get_all_sku(category: str, db: Session = Depends(get_db),
                      token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_all_sku(category, db)
    return response


@sku_router.get("/get-all-units")
async def get_all_units(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_all_units()
    return response


@sku_router.get("/get-all-currency")
async def get_all_currency(token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_all_currency()
    return response


@sku_router.get("/get-product-with-sku-count/{category}")
async def get_product_and_sku_count(category: str, db: Session = Depends(get_db),
                                    token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_product_and_sku_count(category, db)
    return response


@sku_router.get("/get-sku-by-product/{product_id}")
async def get_skus_by_product(product_id: str, db: Session = Depends(get_db),
                              token: UserInformation = Depends(HasRole([AppUserRole.ADMIN]))):
    response = await service.get_skus_by_product(product_id, db)
    return response


# // USER API'S
@sku_router.get("/get-sku-by-category/{category}")
async def get_sku_by_category(category: str, db: Session = Depends(get_db)):
    response = await service.get_sku_by_category(category, db)
    return response


@sku_router.get('/get_product_details_with_sku/{product_id}')
async def get_product_details_with_sku(product_id: str, db: Session = Depends(get_db)):
    response = await service.get_product_details_with_sku(product_id, db)
    return response


@sku_router.post('/get-filters-sort-products')
async def get_filters_sort_products(dto: FilterDto, db: Session = Depends(get_db)):
    response = await service.get_filters_sort_products(dto, db)
    return response


@sku_router.get('/featured-products')
async def get_featured_products(db: Session = Depends(get_db)):
    response = await service.get_featured_products(db)
    return response


@sku_router.get('/popular-products')
async def get_popular_products(db: Session = Depends(get_db)):
    response = await service.get_popular_products(db)
    return response
