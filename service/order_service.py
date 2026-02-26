import json
from decimal import Decimal
from typing import Optional, Any, List, Dict
from jinja2 import Environment, FileSystemLoader

from fastapi import Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from database_models.app_user import AppUser
from database_models.core.sku import SKU
from database_models.user_address import UserAddress
from database_models.user_management.cart import CartItem, TemporaryCart, Cart
from database_models.user_management.orders import Order, TemporaryOrder
from database_models.user_management.payment import Payment
from db_connection.connection import get_db, SessionLocal
from enums.order_status import OrderStatus
from enums.payment_status import PaymentStatus
from enums.user_role import AppUserRole
from global_exception_handler.custom_exception import IdNotFoundException
from properties.dotenv import config, active_env
from router.sms_service import send_sms
from schemas.cart_dto import CartRequestDto
from schemas.generic_response import GenericResponse
from schemas.order_dto import OrderItemRequestDto, order_to_dto, order_management_dto, PaymentDto, \
    temporary_order_to_dto, CheckOutDto, OrderFilterDto
import razorpay

from schemas.user_address_dto import address_to_dto
from service.file_meta_data_service import get_file_by_id
from service.mail_service import send_email
from validations.validator import convert_str_to_date

KEY_ID = config['RAZOR_PAY_KEY_ID']
SECRET_KEY = config['RAZOR_PAY_SECRET_KEY']
BASE_URL = config['BASE_URL']
order_not_found = "Order not found"


def find_cart_item_by_id(cart_item_id: str, db: Session):
    db_item: Optional[CartItem] = db.query(CartItem).filter(CartItem.id == cart_item_id).first()
    if db_item:
        return db_item
    else:
        raise IdNotFoundException("Cart item not found")


def find_user_by_email(email: str, db: Session):
    db_user: Optional[AppUser] = db.query(AppUser).filter(AppUser.email == email).first()
    if db_user:
        return db_user
    else:
        raise IdNotFoundException("User not found")


async def save_order(dto: OrderItemRequestDto, email: str, is_temp_cart=bool, db: Session = Depends(get_db)):
    db_items = []
    total_price = 0
    total_items = 0
    for cart_item in dto.cart_item_id:
        db_item = find_cart_item_by_id(cart_item, db)
        if is_temp_cart:
            if db_item.temporary_cart_id is None:
                raise IdNotFoundException("Please add items in  cart")
        elif db_item.cart_id is None:
            raise IdNotFoundException("Please add items in cart")
        if db_item.sku.is_active == False:
            raise IdNotFoundException("Some selected items are unavailable. Please try again.")
        total_price += db_item.price
        total_items += db_item.quantity
        db_items.append(db_item)
    db_user = find_user_by_email(email, db)
    new_order = TemporaryOrder(
        total_amount=total_price,
        total_items=total_items,
        user_id=db_user.id,
        address_id=dto.user_address_id,
    )
    db.add(new_order)
    db.commit()
    for item in db_items:
        item.temporary_order_id = new_order.id
        db.commit()
    db_user_id: str = db_user.id
    order_count = db.query(func.count(Order.id)).filter(Order.user_id == db_user_id).scalar()
    order_id = create_order_in_razor_pay(new_order.total_amount, order_count)
    new_order.order_id = order_id
    db.commit()
    user_address: Optional[UserAddress] = db.query(UserAddress).filter(UserAddress.id == dto.user_address_id).first()
    dto = temporary_order_to_dto(new_order)
    dto['user_address'] = address_to_dto(user_address)
    return GenericResponse(code=200, message="Order Processing", payload=dto)


def update_cart_price(db, db_user_cart):
    db_items_list = db.query(CartItem).filter(CartItem.cart_id == db_user_cart.id).all()
    quantity = 0
    total_price = 0
    for item in db_items_list:
        quantity += item.quantity
        total_price += item.price
    db_user_cart.total_items = quantity
    db_user_cart.total_price = total_price
    db.commit()


def update_cart_price_session(db, temp_cart):
    db_items_list = db.query(CartItem).filter(CartItem.temporary_cart_id == temp_cart.id).all()
    quantity = 0
    total_price = 0
    for item in db_items_list:
        quantity += item.quantity
        total_price += Decimal(item.price)
    temp_cart.total_items = quantity
    temp_cart.total_price = total_price
    db.commit()


async def get_my_orders(email: str, db: Session = Depends(get_db)):
    db_user_id: str = find_user_by_email(email, db).id
    db_orders: Any = db.query(Order).filter(Order.user_id == db_user_id).order_by(Order.created_at.desc()).all()
    dtos = []
    for order in db_orders:
        dtos.append(order_to_dto(order))
    return GenericResponse(code=200, payload=dtos)


async def get_order_by_id(order_id: str, db: Session = Depends(get_db)):
    db_order: Optional[Order] = db.query(Order).filter(Order.id == order_id).first()
    if db_order:
        return GenericResponse(code=200, payload=order_to_dto(db_order))
    else:
        raise IdNotFoundException(order_not_found)


async def save_order_in_buy_now(dto: CartRequestDto, email: str, db: Session = Depends(get_db)):
    db_sku = db.query(SKU).filter(SKU.id == dto.sku_id).first()
    if not db_sku:
        raise IdNotFoundException("SKU not found")
    db_user = find_user_by_email(email, db)
    new_order = Order(
        total_amount=db_sku.price * dto.quantity,
        total_items=dto.quantity,
        order_status=OrderStatus.PENDING,
        user_id=db_user.id,
        address_id=dto.user_address_id,
    )
    db.add(new_order)
    db.commit()
    new_cart_item = CartItem(
        order_id=new_order.id,
        sku_id=dto.sku_id,
        quantity=dto.quantity,
        price=db_sku.price * dto.quantity,
    )
    db.add(new_cart_item)
    db.commit()
    db.refresh(new_order)
    return GenericResponse(code=200, message="Order confirmed", payload=order_to_dto(new_order))


def paginate_records(records: List[Dict[str, Any]], page: int, page_size: int) -> Dict[str, Any]:
    start_index = page * page_size
    total_records = len(records)
    end_index = min(start_index + page_size, total_records)  # Ensure end_index does not exceed total_records
    paginated_records = records[start_index:end_index]
    return {
        "content": paginated_records,
        "empty": len(paginated_records) == 0,
        "first": page == 0,
        "last": end_index >= total_records,
        "page_num": page,
        "size": page_size,
        "numberOfElements": len(paginated_records),
        "totalElements": total_records,
        "totalPages": (total_records + page_size - 1) // page_size - 1,
    }


async def order_management(page_no: int, page_size: int, db: Session = Depends(get_db)):
    db_all_order_id: Any = db.query(Order.id).order_by(Order.created_at.desc()).all()
    db_all_order_id = [id_tuple[0] for id_tuple in db_all_order_id]
    pagination = paginate_records(db_all_order_id, page_no, page_size)
    db_all_order: Any = db.query(Order).filter(Order.id.in_(pagination['content'])).all()
    dtos = []
    for order in db_all_order:
        dtos.append(order_management_dto(order))
        # delete_temporary_order(order.order_id, db)
    return GenericResponse(code=200, payload=dtos)


def delete_temporary_order(razor_order_id: str, db: Session = Depends(get_db)):
    db_order: Optional[TemporaryOrder] = db.query(TemporaryOrder).filter(
        TemporaryOrder.order_id == razor_order_id).first()
    if db_order:
        db.delete(db_order)
        db.commit()


async def order_filters(dto: OrderFilterDto, db: Session = Depends(get_db)):
    orders = None
    if dto.order_status == 'None' and dto.payment_status == 'None' and dto.from_date == 'None' and dto.to_date == 'None'and dto.search_key == 'None':
        orders: Any = db.query(Order.id).order_by(Order.created_at.desc()).all()
    else:
        if dto.order_status != 'None':
            orders: Any = db.query(Order.id).filter(Order.order_status == dto.order_status).all()
        elif dto.payment_status != 'None':
            orders: Any = db.query(Order.id).filter(Order.payment_status == dto.payment_status).all()
        elif dto.from_date != 'None' and dto.to_date != 'None':
            from_date = convert_str_to_date(dto.from_date)
            to_date = convert_str_to_date(dto.to_date)
            orders: Any = db.query(Order.id).filter(Order.order_date.between(from_date, to_date))
        elif dto.order_status != 'None' and dto.payment_status != 'None':
            orders: Any = db.query(Order).filter(Order.order_status == dto.order_status,
                                                 Order.payment_status == dto.payment_status).all()
        elif dto.order_status != 'None' and dto.from_date != 'None' and dto.to_date != 'None':
            from_date = convert_str_to_date(dto.from_date)
            to_date = convert_str_to_date(dto.to_date)
            orders: Any = db.query(Order.id).filter(Order.order_status == dto.order_status,
                                                    Order.order_date.between(from_date, to_date)).all()
        elif dto.payment_status and dto.payment_status != 'None' and dto.from_date and dto.to_date and dto.from_date != 'None' and dto.to_date != 'None':
            from_date = convert_str_to_date(dto.from_date)
            to_date = convert_str_to_date(dto.to_date)
            orders: Any = db.query(Order.id).filter(Order.payment_status == dto.payment_status,
                                                    Order.order_date.between(from_date, to_date)).all()
        elif (
                dto.order_status and dto.order_status != 'None' and dto.payment_status and dto.payment_status != 'None' and
                dto.from_date and dto.to_date and dto.from_date != 'None' and dto.to_date != 'None'):
            from_date = convert_str_to_date(dto.from_date)
            to_date = convert_str_to_date(dto.to_date)
            orders: Any = db.query(Order.id).filter(Order.order_status == dto.order_status,
                                                    Order.payment_status == dto.payment_status,
                                                    Order.order_date.between(from_date, to_date)).all()
        if dto.search_key and dto.search_key != "None":
            search_key = f"%{dto.search_key}%"
            orders: Any = db.query(Order.id).filter(
                Order.order_id.contains(search_key) |
                Order.payment_id.contains(search_key) |
                Order.user_address.contains(search_key)
            )

    if orders:

        db_all_order_id = [id_tuple[0] for id_tuple in orders]
        pagination = paginate_records(db_all_order_id, dto.page_no, dto.page_size)
        db_all_order: Any = db.query(Order).filter(Order.id.in_(pagination['content'])).all()
        dtos = []
        for order in db_all_order:
            dtos.append(order_management_dto(order))
            # delete_temporary_order(order.order_id, db)
        pagination['content'] = dtos
        return GenericResponse(code=200, payload=pagination)

    else:
        return GenericResponse(code=200, message="No orders found")


async def order_filter(dto: OrderFilterDto, db: Session = Depends(get_db)):
    orders_query = db.query(Order.id).order_by(Order.created_at.desc())

    # Apply filters based on dto values
    if dto.order_status != 'None':
        orders_query = orders_query.filter(Order.order_status == dto.order_status)

    if dto.payment_status != 'None':
        orders_query = orders_query.filter(Order.payment_status == dto.payment_status)

    if dto.from_date != 'None' and dto.to_date != 'None':
        orders_query = orders_query.filter(Order.order_date.between(dto.from_date, dto.to_date))

    if dto.search_key and dto.search_key != "None":
        orders_query = orders_query.filter(
            (Order.order_id == dto.search_key) |
            (Order.payment_id == dto.search_key) |
            (Order.user_address.contains(dto.search_key))
        )

    # Execute the query and get the results
    orders = orders_query.all()
    if orders:

        db_all_order_id = [id_tuple[0] for id_tuple in orders]
        pagination = paginate_records(db_all_order_id, dto.page_no, dto.page_size)
        db_all_order: Any = db.query(Order).filter(Order.id.in_(pagination['content'])).all()
        dtos = []
        for order in db_all_order:
            dtos.append(order_management_dto(order))
            # delete_temporary_order(order.order_id, db)
        pagination['content'] = dtos
        return GenericResponse(code=200, payload=pagination)

    else:
        return GenericResponse(code=200, message="No orders found")


async def status_management(order_id: str, status: str, db: Session = Depends(get_db)):
    db_order: Optional[Order] = db.query(Order).filter(Order.id == order_id).first()
    if db_order:
        db_order.order_status = status
        db.commit()
        return GenericResponse(code=200, message="Status updated successfully", payload=order_to_dto(db_order))
    else:
        raise IdNotFoundException(order_not_found)


async def get_all_status():
    units = [value for key, value in OrderStatus.__dict__.items() if not key.startswith('__') and not callable(value)]
    return GenericResponse(code=200, payload=units)


async def get_all_payment_status():
    units = [value for key, value in PaymentStatus.__dict__.items() if not key.startswith('__') and not callable(value)]
    return GenericResponse(code=200, payload=units)


#  RAZORPAY METHODS
def create_order_in_razor_pay(order_amount, order_count):
    client = razorpay.Client(auth=(KEY_ID, SECRET_KEY))
    order_amount_in_paise = int(Decimal(order_amount) * 100)
    order_currency = 'INR'
    order_receipt = 'order_rcptid_' + str(order_count)

    response = client.order.create(dict(amount=order_amount_in_paise, currency=order_currency, receipt=order_receipt))
    order_id = response['id']  # Extract the order ID from the response
    return order_id


async def find_payment_details_in_payment(dto: PaymentDto, db: Session = Depends(get_db)):
    try:
        client = razorpay.Client(auth=(KEY_ID, SECRET_KEY))
        # Fetch the payment details using the payment ID
        payment = client.payment.fetch(dto.razorpay_payment_id)
        if payment is None:
            raise IdNotFoundException("Failed to fetch payment details.")
        actual_order_id = payment.get('order_id')
        if actual_order_id != dto.razorpay_order_id:
            raise IdNotFoundException("Payment details do not match the order.")
        db_order: Optional[TemporaryOrder] = db.query(TemporaryOrder).filter(
            TemporaryOrder.order_id == dto.razorpay_order_id).first()           # type: ignore
        if db_order:
            status = payment['status']
            if status == 'captured':
                new_order = save_order_in_main_table(db_order, dto.razorpay_payment_id, status, db)
                db.delete(db_order)
                save_payment_details(payment, dto.razorpay_signature, db)
                if active_env=='prod':
                    generate_order_confirmation_email(new_order.order_id,db)
                return GenericResponse(code=200, message="Payment status updated as a " + str(status),
                                       payload=order_to_dto(new_order))

            else:
                return GenericResponse(code=200, message="Payment statu is not captured, Please try again")

    except Exception as e:
        db.rollback()
        print("Exception caught ",str(e))
        raise IdNotFoundException(str(e))


def generate_order_confirmation_email(order_id: str, db: Session = Depends(get_db)):
    # Fetch the order from the database
    db_order = db.query(Order).filter(Order.order_id == order_id).first()
    if not db_order:
        raise IdNotFoundException(order_not_found)

    # Setup the Jinja2 environment
    env = Environment(loader=FileSystemLoader(''))

    # Load the template file
    template = env.get_template('order_confirmation_template_table.html')
    is_logged_in = db_order.user.is_login
    target_url = f"{BASE_URL}order_history" if is_logged_in else f"{BASE_URL}login"
    lines = db_order.user_address.strip().split('\n')
    db_payment=db.query(Payment).filter(Payment.razor_pay_order_id==order_id).first()
    payment_method='Not Available'
    shipping_method='Standard (Estimated ship time of 5-6 days)'
    if db_payment:
        payment_method=db_payment.payment_method

    order_details = {
        'order_id': db_order.order_id,
        'customer_name': db_order.user_address.split('\n')[0].split(': ')[1],
        'cart_items': [{
            'name': item.sku.product.name,
            'weight': item.sku.weight,
            'unit':item.sku.unit,
            'price': item.price,

            'image': find_file(item.sku.upload_cover_image)
        } for item in db_order.items],
        'subtotal': db_order.total_amount,
        'shipping': 'Free',
        'tax': '-',
        'total': db_order.total_amount,
        'address': f"{lines[1].split(':')[1].strip()}, India",
        'phone_number':f"{lines[2].split(':')[1].strip()}",
        'shipping_method': shipping_method,
        'payment_method': payment_method,
        'target_url':target_url

    }

    # Render the HTML with the order details
    context = {
        'data': order_details
    }
    rendered_html = template.render(context)
    # send_email('lekha.m436@gmail.com', "Testing", rendered_html)
    send_email(db_order.user.email, "Order Confirmed", rendered_html)       # SEND EMAIL
    send_sms(order_details.get('phone_number'), order_details.get('order_id'))     # SEND SMS

    return "Email sent successfully"
def send_sms_for_order(number:str):
    return send_sms(number, "order_PgvzbZofrhFVfd")



def find_file(id):
    upload_cover = get_file_by_id(id) if id else None

    if upload_cover != None:
        return upload_cover.file_view_url


# def send_email(db_order:Order):
#     order_details = {
#         'orderNumber': db_order.order_number,
#         'customerName': db_order.address.name,
#         'orderItems': [
#             for item in db_order.items:
#             {'name': item.sku.product.name, 'size': item.sku.weight, 'price': item.sku.price,'Rs.'}
#
#         ],
#         'subtotal': db_order.total_amount,
#         'shipping': 'Free',
#         'tax': '-',
#         'total': 'db_order.total_amount,
#         'shippingAddress': '12 Waldo Point Road, Mishawken, NY 11200, United States',
#         'shippingMethod': 'Standard (Estimated ship time of 3-6 days)',
#         'paymentMethod': 'Visa Ending in 3217',
#         'paymentAmount': '$23.60'
#     }


def save_order_in_main_table(db_order: TemporaryOrder, razorpay_payment_id, status, db: Session = Depends(get_db)):
    try:
        db_cart: Optional[Cart] = None
        temp_id: Optional[str] = None
        new_order = Order(
            total_amount=db_order.total_amount,
            total_items=db_order.total_items,
            order_status=OrderStatus.PENDING,
            user_id=db_order.user_id,
            order_id=db_order.order_id,
            payment_id=razorpay_payment_id,
            payment_status=status
        )
        db.add(new_order)
        db.commit()
        db_order_id: str = db_order.id
        db_items = db.query(CartItem).filter(CartItem.temporary_order_id == db_order_id).all()
        for item in db_items:
            db_cart = item.cart
            temp_id = item.temporary_cart_id
            item.order_id = new_order.id
            item.temporary_order_id = None
            item.temporary_cart_id = None
            item.cart_id = None
            item.cart = None
            db.commit()
        if db_cart:
            update_cart_price(db, db_cart)
        if temp_id:
            temp_cart = db.query(TemporaryCart).filter(TemporaryCart.id == temp_id).first()
            update_cart_price_session(db, temp_cart)
        db_order_address_id: str = db_order.address_id
        db_address = db.query(UserAddress).filter(UserAddress.id == db_order_address_id).first()
        if db_address:
            db_address.is_active = True
            formatted_string = f"Name : {db_address.name}\n" \
                               f"Address : {db_address.address}, {db_address.city}, {db_address.state}, {db_address.pincode}\n" \
                               f"Phone Number : {db_address.phone_number}"
            new_order.user_address = formatted_string
            new_order.delivery_city = db_address.city
            db.commit()
        return new_order

    except Exception as e:
        db.rollback()
        raise IdNotFoundException(str(e))


def save_payment_details(payment: str, signature: str, db: Session = Depends(get_db)):
    payment_id = payment.get('id')
    order_id = payment.get('order_id')
    payment_status = payment.get('status')
    method = payment.get('method')
    card_id = payment.get('card_id', None)
    bank = payment.get('bank', None)
    wallet = payment.get('wallet', None)
    vpa = payment.get('vpa', None)
    card_payload = json.dumps(payment.get('card', {}))
    payment_payload_json = json.dumps(payment)

    new_payment = Payment(
        signature=signature,
        razor_pay__payment_id=payment_id,
        razor_pay_order_id=order_id,
        payment_status=payment_status,
        payment_method=method,
        card_id=card_id if card_id != 'None' else None,
        bank=bank if bank != 'None' else None,
        wallet=wallet if wallet != 'None' else None,
        vpa=vpa if vpa != 'None' else None,
        card_payload=card_payload,
        payment_payload=payment_payload_json  # Save the JSON string
    )
    db.add(new_payment)
    db.commit()


async def save_order_session_token(dto: CheckOutDto, db: Session = Depends(get_db)):
    db_user = db.query(AppUser).where(AppUser.email == dto.email).first()
    phone_number_country_code = dto.country_code + " " + dto.phone_number
    if not db_user:
        db_user = AppUser(
            email=dto.email,
            phone_number=dto.phone_number,
            country_code=dto.country_code,
            role=AppUserRole.CUSTOMER,
            phone_number_country_code=phone_number_country_code,
            is_active=False
        )
        db.add(db_user)
        db.commit()
    db_address = UserAddress(
        name=dto.name,
        phone_number=dto.phone_number,
        state=dto.state,
        city=dto.city,
        pincode=dto.pincode,
        address=dto.address,
        user_id=db_user.id,
        is_active=False,
        default=False)
    db.add(db_address)
    db.commit()
    order_dto = OrderItemRequestDto(
        user_address_id=db_address.id,
        cart_item_id=dto.cart_item_id
    )
    return await save_order(order_dto, dto.email, True, db)


def update_order_status():
    # Implementation to update order status based on payment status from Razorpay
    db = SessionLocal()
    try:
        db_payment_status = db.query(Order).filter(Order.payment_status != PaymentStatus.CAPTURED).all()
        if db_payment_status:
            client = razorpay.Client(auth=(KEY_ID, SECRET_KEY))
        for payment in db_payment_status:
            payment = client.payment.fetch(payment.razorpay_payment_id)
            if payment and payment['status']:
                status = payment['status']
                if status == 'captured':
                    save_payment_details(payment, payment.razorpay_signature, db)


    finally:
        db.close()
