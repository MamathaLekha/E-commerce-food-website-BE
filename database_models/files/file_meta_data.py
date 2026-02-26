from typing import Optional

from pydantic import BaseModel


class FileMetadata(BaseModel):
    id: Optional[str] = None  # MongoDB will generate this automatically
    filename: str
    fileType: str
    fileSize: str
    file: bytes