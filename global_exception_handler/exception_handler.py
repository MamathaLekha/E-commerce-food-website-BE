from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
from logging.handlers import TimedRotatingFileHandler

from global_exception_handler.custom_exception import UniqueValueException, IdNotFoundException, \
    InvalidRequestException, AccessDeniedException
from schemas.generic_response import GenericResponse

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Create a handler that rotates log files every day
handler = TimedRotatingFileHandler(
    'app.log',  # Log file name
    when='midnight',  # Rotate log at midnight
    interval=1,  # Interval of the rotation
    backupCount=30  # Keep last 30 log files
)

# Define the format for the logs
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

handler.setFormatter(formatter)

# Add the handler to the logger
# logger.addHandler(handler)


# Pre-defined exceptions
def generic_exception_handler(request: Request, exception: Exception):
#logger.error(f"Unexpected error:{exception}")
    logger.error(f"Unexpected error: {request.method} '{request.url.path}' exception: {exception}")

    return JSONResponse(
        status_code=500,
        content=GenericResponse(code=500, message="Internal Server Error", payload=str(exception)).__dict__,
    )


def sql_alchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"Database error occurred: {request.method} '{request.url.path}' exception: {exc}")
    return JSONResponse(
        status_code=500,
        content=GenericResponse(code=500, message="Database error occurred", payload=str(exc)).__dict__,
    )


def integrity_error_exception_handler(request: Request, exc: IntegrityError):
    logger.error(f"Integrity violation: {request.method} '{request.url.path}' exception: {exc}")
    return JSONResponse(
        status_code=400,
        content=GenericResponse(code=400, message="Integrity violation", payload=str(exc)).__dict__,
    )


def http_exception_handler(request: Request, exc: StarletteHTTPException):
    logger.error(f"http_exception_handler: {request.method} '{request.url.path}' exception: {exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content=GenericResponse(code=exc.status_code, message=exc.detail).__dict__,
    )


def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        errors.append({
            "field": error['loc'][-1],
            "message": error['msg']
        })
    return JSONResponse(
        status_code=400,
        content={
            "code": 400,
            "errors": errors
        },
    )


# Custom Exceptions
def generic_unique_exception_handler(request: Request, exception: UniqueValueException):
    return JSONResponse(
        status_code=exception.status_code,
        content=GenericResponse(code=exception.status_code, message=exception.detail).__dict__,
    )


def id_not_found_exception_handler(request: Request, exe: IdNotFoundException):
    return JSONResponse(
        status_code=exe.status_code,
        content=GenericResponse(code=exe.status_code, message=exe.detail).__dict__,
    )


def invalid_request_exception_handler(request: Request, exe: InvalidRequestException):
    return JSONResponse(
        status_code=exe.status_code,
        content=GenericResponse(code=exe.status_code, message=exe.detail).__dict__,
    )
async def access_denied_exception_handler(request, exc: AccessDeniedException):
    return JSONResponse(
        status_code=exc.status_code,
        content=GenericResponse(code=exc.status_code, message=exc.detail,session_expired=exc.session_expired).__dict__,
    )