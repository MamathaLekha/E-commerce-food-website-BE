from typing import Optional

from pydantic import BaseModel, Field

from database_models.core.product import Product


class ProductRequestDto(BaseModel):
    id: str = Field(None)
    name: str = Field(..., min_length=1, description="name can't be Null/Empty")
    category: str = Field(..., min_length=1, description="category can't be Null/Empty")
    ingredients: str = Field(None)
    description: str = Field(None)


def model_dto_to(product: Product):
    dto = ProductRequestDto(id=product.id,
                            name=product.name,
                            category=product.category,
                            description=product.description
                            )

    return dto


class ProductResponseDto(BaseModel):
    id: str
    name: str
    category: Optional[str] = Field(None)
    is_active: bool = False
    total_sku: int = 0
    ingredients: Optional[str] = Field(None)
    description: Optional[str] = Field(None)
    featured_products: bool = False
    popular_products: bool = False


def product_to_dto(product: Product):
    dto = ProductResponseDto(id=product.id,
                             name=product.name,
                             category=product.category,
                             is_active=product.is_active,
                             description=product.description,
                             ingredients=product.ingredients,
                             featured_products=product.featured_products,
                             popular_products=product.popular_products,
                             )

    return dto


class UpdateProductDto(BaseModel):
    product_id: str
    featured_products: bool
    popular_products: bool
