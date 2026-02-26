from sqlalchemy import String, Column

from database_models.base_entity import BaseEntity
from enums.table_name import TableName
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Payment(BaseEntity):
    __tablename__ = TableName.PAYMENT
    signature=Column(String)
    razor_pay__payment_id=Column(String(255))
    razor_pay_order_id=Column(String(255))
    payment_status=Column(String(50))
    payment_method=Column(String(255))
    bank=Column(String(255))
    wallet=Column(String(255))
    vpa=Column(String(255))
    card_id=Column(String(255))
    card_payload=db.Column(db.Text)
    payment_payload=db.Column(db.Text)

