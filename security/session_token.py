import hmac
import hashlib
import uuid

from global_exception_handler.custom_exception import AccessDeniedException
from properties.dotenv import config
from schemas.generic_response import GenericResponse
from fastapi import  Request, Response

SECRET_KEY = config["SECRET_KEY"]
ALGORITHM = config["ALGORITHM"]


async def generate_token():
    # Use a fixed message (could be anything constant or a fixed string)

    # Create an HMAC object with the secret key and message
    hmac_object = hmac.new(SECRET_KEY.encode(), ALGORITHM.encode(), hashlib.sha256)

    # Generate the HMAC token
    token = hmac_object.hexdigest()

    return GenericResponse(code=200, payload=token)


async def get_token(request: Request, response: Response):
    # Try to retrieve the token from the cookie
    token = request.cookies.get("session_token")

    # If the token does not exist, generate a new one and set it in the cookie
    if not token:
        token = str(uuid.uuid4())
        response.set_cookie(key="session_token", value=token)

    # Return the token in the response
    return GenericResponse(code=200, payload=token)


def verify_token(provided_token):
    # Regenerate the token using the fixed message and the secret key
    hmac_object = hmac.new(SECRET_KEY.encode(), ALGORITHM.encode(), hashlib.sha256)
    regenerated_token = hmac_object.hexdigest()
    verify = hmac.compare_digest(provided_token, regenerated_token)
    if not verify:
        raise AccessDeniedException(detail="Invalid session token")

    # Compare the provided token with the regenerated token
