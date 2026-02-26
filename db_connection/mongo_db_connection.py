from pymongo import MongoClient
from pymongo.collection import Collection
import gridfs

from properties.dotenv import config

MONGO_HOST = config["MONGO_HOST"]
MONGO_PORT = int(config["MONGO_PORT"])
MONGO_DB = config["MONGO_DB"]


client = MongoClient(
    host=MONGO_HOST,
    port=MONGO_PORT,
)
db = client[MONGO_DB]
fs = gridfs.GridFS(db)


def mongo_db_collection(table_name):
    db_collection: Collection = db[table_name]
    return db_collection


