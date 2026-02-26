from db_connection.connection import engine
from sqlalchemy import text
import logging
import sys

logging.basicConfig(stream=sys.stdout, level=logging.INFO)

db_engine = engine


def alter_tables():
    try:

        sql_add = """
    ALTER TABLE app_user
    ALTER COLUMN reset_uuid TYPE VARCHAR(50);
        """

        with db_engine.connect() as conn:
            conn.execute(text(sql_add))
            conn.commit()
        print("Successfully altered the table.")
    except Exception as e:
        print(f"An error occurred: {e}")
