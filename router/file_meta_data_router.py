from fastapi import APIRouter, UploadFile, File
from service import file_meta_data_service

file_meta_router = APIRouter()


@file_meta_router.post("/upload-file-mata")
async def upload_file(file: UploadFile = File(...)):
    response = await file_meta_data_service.upload_file(file)
    return response


@file_meta_router.get("/view_file/{file_id}")
async def view_file(file_id: str):
    response = await file_meta_data_service.view_file(file_id)
    return response


@file_meta_router.get("/download_file/{file_id}")
async def down_load_files(file_id: str):
    response = await file_meta_data_service.down_load_files(file_id)
    return response


@file_meta_router.get("/get_file/{file_id}")
async def get_file(file_id: str):
    response = await file_meta_data_service.get_file(file_id)
    return response


@file_meta_router.delete("/delete_file/{file_id}")
async def delete_file(file_id: str):
    response = await file_meta_data_service.delete_file(file_id)
    return response


@file_meta_router.get("/all-files")
async def get_all_files():
    response = await file_meta_data_service.get_all_files()
    return response
