import uvicorn
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from fastapi.middleware.cors import CORSMiddleware
from db_connection.connection import Base, engine
from global_exception_handler.custom_exception import UniqueValueException, IdNotFoundException, \
    InvalidRequestException, AccessDeniedException
from global_exception_handler.exception_handler import generic_unique_exception_handler, \
    id_not_found_exception_handler, http_exception_handler, integrity_error_exception_handler, \
    sql_alchemy_exception_handler, generic_exception_handler, validation_exception_handler, \
    invalid_request_exception_handler, access_denied_exception_handler
from properties.dotenv import config
from router.app_user_router import user_router
from router.cart_router import cart_router
from router.contact_us_router import contact_us_router
from router.order_router import order_router
from router.product_router import product_router
from router.file_meta_data_router import file_meta_router
from router.payment_router import  payment_router
from router.sku_router import sku_router
from validations.table_changes import alter_tables

app = FastAPI()
Base.metadata.create_all(bind=engine)

app.exception_handler(UniqueValueException)(generic_unique_exception_handler)
app.exception_handler(IdNotFoundException)(id_not_found_exception_handler)
app.exception_handler(StarletteHTTPException)(http_exception_handler)
app.exception_handler(IntegrityError)(integrity_error_exception_handler)
app.exception_handler(SQLAlchemyError)(sql_alchemy_exception_handler)
app.exception_handler(InvalidRequestException)(invalid_request_exception_handler)
app.exception_handler(RequestValidationError)(validation_exception_handler)
app.exception_handler(AccessDeniedException)(access_denied_exception_handler)
app.exception_handler(Exception)(generic_exception_handler)

app.include_router(product_router, prefix="/product",tags=["product_router"])
app.include_router(sku_router, prefix="/sku",tags=["sku_router"])
app.include_router(file_meta_router, prefix="/file_upload",tags=["file_meta_router"])
app.include_router(user_router, prefix="/user",tags=["user_router"])
app.include_router(cart_router, prefix="/cart",tags=["cart_router"])
app.include_router(contact_us_router, prefix="/contact_us",tags=["contact_us_router"])
app.include_router(order_router, prefix="/order",tags=["order_router"])
app.include_router(payment_router, prefix="/payment",tags=["payment_router"])
alter_tables()
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")


app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if __name__ == "__main__":
    uvicorn.run(app, host=config['APPLICATION_RUN_HOST'], port=config['port'])
