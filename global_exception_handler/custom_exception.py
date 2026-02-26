from fastapi import HTTPException


class UniqueValueException(HTTPException):
    def __init__(self, detail: str = "Value already exits"):
        super().__init__(status_code=400,detail=detail)


class IdNotFoundException(HTTPException):
    def __init__(self, detail: str = "ID not found"):
        super().__init__(status_code=400, detail= detail)



class InvalidRequestException(HTTPException):
    def __init__(self, detail: str = "ID not found"):
        super().__init__(status_code=400, detail= detail)


class AccessDeniedException(HTTPException):
    def __init__(self, session_expired: bool = False, detail: str = "Access denied"):
        self.session_expired = session_expired
        super().__init__(status_code=401, detail=detail)