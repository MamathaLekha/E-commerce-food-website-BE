import datetime
import uuid
from sqlalchemy import Column, DateTime, String,Boolean
#
from db_connection.connection import engine, Base


def create_tables():
    Base.metadata.crate_all(engine)


class BaseEntity(Base):
    __abstract__ = True
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4().hex))
    created_at = Column(DateTime, default=datetime.datetime.now)
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    is_active=Column(Boolean, default=True)