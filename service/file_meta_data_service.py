from bson import ObjectId
from fastapi import File, UploadFile
import gridfs
from db_connection.mongo_db_connection import mongo_db_collection, db
from enums.table_name import TableName
from global_exception_handler.custom_exception import IdNotFoundException
from properties.dotenv import config
from schemas.file_response_dto import FileUploadResponse
from schemas.generic_response import GenericResponse
from fastapi.responses import Response

file_upload_collection = mongo_db_collection(TableName.FILE_MATA_DATA)
fs = gridfs.GridFS(db)
SERVER_URL = config["SERVER_URL"]

file_not_found = "File not found"


async def upload_file(file: UploadFile = File(...)):
    contents = await file.read()
    file_id = fs.put(contents, filename=file.filename, contentType=file.content_type, fileSize=len(contents))
    return GenericResponse(code=200, message="File Saved Successfully ", payload=get_file_by_ids(file_id))


async def view_files(file_id: str):
    from bson import ObjectId
    from gridfs import GridFS
    # Assume db is your MongoDB database connection
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=file_not_found)
    fs = GridFS(db)
    file_obj = fs.get(ObjectId(file_id))
    file_content = file_obj.read()

    response = Response(content=file_content, media_type=file_obj.content_type)
    response.headers["Content-Disposition"] = f'inline; filename="{file_obj.filename}"'
    return response


async def view_file(file_id: str):
    # Assume db is your MongoDB database connection
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=file_not_found)

    fs = gridfs.GridFS(db)
    file_obj = fs.get(ObjectId(file_id))
    file_content = file_obj.read()

    # Determine the correct media type (MIME type) for the file
    media_type = file_obj.content_type if file_obj.content_type else "application/octet-stream"

    response = Response(content=file_content, media_type=media_type)
    response.headers["Content-Disposition"] = f'inline; filename="{file_obj.filename}"'
    return response


async def down_load_files(file_id: str):
    from bson import ObjectId
    from gridfs import GridFS
    # Assume db is your MongoDB database connection
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=file_not_found)
    fs = GridFS(db)
    file_obj = fs.get(ObjectId(file_id))
    file_content = file_obj.read()

    response = Response(content=file_content, media_type=file_obj.content_type)
    response.headers["Content-Disposition"] = f'attachment; filename="{file_obj.filename}"'
    return response


def map_to_dto(result) -> FileUploadResponse:
    file_id = str(result["_id"])
    file_name = result["filename"]
    file_type = result["contentType"]
    file_size = str(result["fileSize"])  # Convert file size to string
    file_view_url = SERVER_URL + "file_upload/view_file/" + file_id
    file_download_url = SERVER_URL + "file_upload/download_file/" + file_id

    return FileUploadResponse(
        file_id=file_id,
        file_name=file_name,
        file_type=file_type,
        file_size=file_size,
        file_view_url=file_view_url,
        file_download_url=file_download_url
    )


def get_file_by_id(file_id: str):
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        return None
    return map_to_dto(result)


def get_file_by_ids(file_id: str):
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=file_not_found)
    return map_to_dto(result)


async def get_file(file_id: str):
    result = db.fs.files.find_one({"_id": ObjectId(file_id)})
    if not result:
        raise IdNotFoundException(detail=file_not_found)
    return map_to_dto(result)


async def delete_file(file_id: str):
    # Convert the string ID to an ObjectId
    object_id = ObjectId(file_id)
    # Check if the file exists
    if fs.exists({"_id": object_id}):
        # Delete the file from GridFS
        fs.delete(object_id)
        return GenericResponse(code=200, message="File deleted successfully")
    else:
        raise IdNotFoundException(detail=file_not_found)


async def get_all_files():
    files_cursor = db.fs.files.find()
    files = [map_to_dto(file) for file in files_cursor]
    count = len(files)
    return GenericResponse(code=200, message=f"All Files Count {count}", payload=files)
