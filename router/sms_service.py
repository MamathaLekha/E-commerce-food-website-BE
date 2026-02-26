
from global_exception_handler.exception_handler import logger
from properties.dotenv import config
import requests
msg91_api_key = config["MSG_API_KEY"]
msg91template_id = config["TEMPLATE_ID"]

def send_sms(phone_number,order_no):
    url = "https://api.msg91.com/api/v5/flow/"
    country_code_adding ='+91'+ phone_number.replace(" ", "")
    order_no.replace("order_", "")
    if order_no.startswith("order_"):
        order_no = order_no[6:]
    try:
        headers = {
            "authkey": msg91_api_key,
            "content-type": "application/json"
        }
        payload = {
            "flow_id": msg91template_id,  # Approved template ID
            "mobiles": country_code_adding,
            "number": order_no  # Dynamic Order Number value
        }

        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            return "SMS sent successfully"
        else:
            return f"Failed to send SMS: {response.text}"
    except Exception as e:
        logger.error(f"Error occurred while sending OTP: {str(e)}")