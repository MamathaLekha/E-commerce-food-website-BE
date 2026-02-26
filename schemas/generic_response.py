

class GenericResponse:
    def __init__(self, code: int, message: str = None, payload: any = None,session_expired: bool = False):
        self.code = code
        self.message = message
        self.payload = payload
        self.session_expired = session_expired
