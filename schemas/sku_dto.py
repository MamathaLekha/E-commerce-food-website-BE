from typing import List, Optional

from pydantic import BaseModel, Field

from database_models.core.product import Product
from database_models.core.sku import SKU
from schemas.product_dto import ProductResponseDto
from service.file_meta_data_service import get_file_by_id


class SkuRequestDto(BaseModel):
    id: str = Field(None)
    category: str = Field(..., min_length=1, description="category can't be Null/Empty")
    product_id: str = Field(..., min_length=1, description="product_id can't be Null/Empty")
    name: str = Field(..., min_length=1, description="name can't be Null/Empty")
    weight: float = Field(None)
    unit: str = Field(None)
    price: float = Field(None)
    currency: str = Field(None)
    keywords: str = Field(None)
    manufacturer: str = Field(None)
    upload_cover_image: str = Field(..., min_length=1, description="upload_cover_image can't be Null/Empty")
    other_images: List[str] = Field(None)


class OtherImageDto(BaseModel):
    file_id: str
    file_url: str


class SkuResponseDto(BaseModel):
    id: str
    sku_id: str
    product_dto: Optional[ProductResponseDto] = Field(None)
    category: Optional[str] = Field(None)
    name: Optional[str] = Field(None)
    unit: Optional[str] = Field(None)
    currency: Optional[str] = Field(None)
    weight: Optional[float] = Field(None)
    price: Optional[float] = Field(None)
    keywords: Optional[str] = Field(None)
    description: Optional[str] = Field(None)
    upload_cover_image: Optional[OtherImageDto] = Field(None)
    other_images: Optional[List[OtherImageDto]] = Field(None)
    manufacturer: Optional[str] = Field(None)

    is_active: bool = False


def model_to_dto(sku: SKU):
    upload_cover_image = None
    upload_cover = get_file_by_id(sku.upload_cover_image) if sku.upload_cover_image else None
    other_images = []
    if sku.other_images:
        for file_id in sku.other_images:
            file = get_file_by_id(file_id)
            if file is not None:
                dto = OtherImageDto(
                    file_id=file.file_id,
                    file_url=file.file_view_url
                )
                other_images.append(dto)

    if upload_cover is not None:
        upload_cover_image = OtherImageDto(
            file_id=upload_cover.file_id,
            file_url=upload_cover.file_view_url
        )
    product_dto = product_to_dto(sku)
    dto = SkuResponseDto(
        product_dto=product_dto if sku.product else None,
        name=sku.name,
        sku_id=sku.sku_id,
        unit=sku.unit,
        currency=sku.currency,
        manufacturer=sku.manufacturer,
        upload_cover_image=upload_cover_image if upload_cover else None,
        id=sku.id,
        weight=sku.weight,
        category=sku.category,
        price=sku.price,
        keywords=sku.keywords,
        description=sku.product.description if sku.product.description else None,
        other_images=other_images,
        is_active=sku.is_active
    )
    return dto.model_dump(exclude_none=True)


def product_to_dto(sku):
    product = sku.product
    product_dto = ProductResponseDto(
        id=product.id,
        name=product.name,
        is_active=product.is_active

    )
    return product_dto


def sku_to_dto(sku: SKU):
    dto = SkuResponseDto(
        product_dto=product_to_dto(sku) if sku.product else None,
        name=sku.name,
        sku_id=sku.sku_id,
        unit=sku.unit,
        currency=sku.currency,
        id=sku.id,
        weight=sku.weight,
        category=sku.category,
        price=sku.price,
        is_active=sku.is_active
    )
    return dto.model_dump(exclude_none=True)


def sku_dto_user(sku: SKU):
    upload_cover = get_file_by_id(sku.upload_cover_image) if sku.upload_cover_image else None
    upload_cover_image = None
    if upload_cover is not None:
        upload_cover_image = OtherImageDto(
            file_id=upload_cover.file_id,
            file_url=upload_cover.file_view_url
        )
    dto = SkuResponseDto(id=sku.id,
                         sku_id=sku.sku_id,
                         name=sku.name,
                         category=sku.category,
                         product_dto=product_to_dto(sku) if sku.product else None,
                         unit=sku.unit,
                         currency=sku.currency,
                         weight=sku.weight,
                         price=sku.price,
                         description=sku.product.description if sku.product.description else None,
                         upload_cover_image=upload_cover_image if upload_cover else None,
                         is_active=sku.is_active

                         )
    return dto.model_dump(exclude_none=True)


class ProductSkuDto(BaseModel):
    id: str
    name: str
    description: Optional[str] = Field(None)
    ingredients: Optional[str] = Field(None)
    sku_list: List[SkuResponseDto] = Field(None)


def sku_dto_list(sku: SKU, other_image_there: bool):
    upload_cover = get_file_by_id(sku.upload_cover_image) if sku.upload_cover_image else None
    upload_cover_image=None
    if upload_cover is not None:
        upload_cover_image = OtherImageDto(
            file_id=upload_cover.file_id,
            file_url=upload_cover.file_view_url
        )
    other_images = []
    if other_image_there and sku.other_images:
        for file_id in sku.other_images:
            file = get_file_by_id(file_id)
            if file:
                dto = OtherImageDto(
                    file_id=file.file_id,
                    file_url=file.file_view_url
                )
                other_images.append(dto)
    dto = SkuResponseDto(id=sku.id,
                         sku_id=sku.sku_id,
                         unit=sku.unit,
                         currency=sku.currency,
                         weight=sku.weight,
                         price=sku.price,
                         upload_cover_image=upload_cover_image if upload_cover else None,
                         other_images=other_images,
                         is_active=sku.is_active
                         )
    return dto.model_dump(exclude_none=True)


def product_to_dto_with_sku(product: Product, sku_list: List[SKU]):
    dto = ProductSkuDto(
        id=product.id,
        name=product.name,
        description=product.description,
        ingredients=product.ingredients,
    )
    sku_dtos = []
    if sku_list:
        for sku in sku_list:
            sku_dtos.append(sku_dto_list(sku, True))
    dto.sku_list = sku_dtos
    return dto


class FilterDto(BaseModel):
    category: str = Field(..., min_length=1, description="category can't be Null/Empty")
    sort_by: Optional[str] = Field(None)
    price_from: float = Field(None)
    price_to: float = Field(None)
