from http.client import HTTPException
from fastapi import Request, HTTPException, APIRouter
import razorpay
from properties.dotenv import config

KEY_ID = config['RAZOR_PAY_KEY_ID']
SECRET_KEY = config['RAZOR_PAY_SECRET_KEY']
payment_router = APIRouter()


@payment_router.post("/payment_success")
async def payment_success(request: Request):
    try:
        client = razorpay.Client(auth=(KEY_ID, SECRET_KEY))

        # Parse the form data from the request
        form_data = await request.form()
        payment_id = form_data.get('razorpay_payment_id')
        order_id = form_data.get('razorpay_order_id')
        signature = form_data.get('razorpay_signature')

        if not all([payment_id, order_id, signature]):
            raise HTTPException(status_code=400, detail="Missing required parameters")

        # Verify the payment signature
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }

        client.utility.verify_payment_signature(params_dict)

        # Fetch the payment details
        payment = client.payment.fetch(payment_id)

        # Process the payment details as needed
        # For example, update your database, send a confirmation email, etc.

        return {"status": "success", "payment": payment}
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Payment verification failed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
