from pydantic import BaseModel, Field


class FileUploadResponse(BaseModel):
    file_id: str
    file_name: str = Field(None)
    file_type: str = Field(None)
    file_size: str = Field(None)
    file_view_url: str = Field(None)
    file_download_url: str = Field(None)
