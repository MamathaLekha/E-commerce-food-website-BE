import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

from properties.dotenv import config

sender_email = config['EMAIL_USERNAME']
sender_password = config['EMAIL_APP_PASSWORD']
email_host = config['EMAIL_HOST']
email_port = config['EMAIL_PORT']

ADMIN_EMAIL = "admin@email"
SMTP_USERNAME = "SMTP_USERNAME"
SMTP_PASSWORD = "SMTP_PASSWORD"
SMTP_HOST = "SMTP_HOST"
SMTP_PORT = 587


def send_email(receiver_email, subject, body):
    # Set up the server
    server = smtplib.SMTP(host=email_host, port=email_port)
    server.starttls()

    # Log in to the server
    server.login(sender_email, sender_password)

    # Create the email
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'html'))

    # Send the email
    server.send_message(msg)

    # Terminate the SMTP session
    server.quit()
    return "Email sent successfully"


def send_mail_aws(to_email: str, subject: str, html_body: str):
    # Create a message object
    message = MIMEMultipart()
    message['From'] = formataddr(('Admin', ADMIN_EMAIL))
    message['To'] = to_email
    message['Subject'] = subject
    message.attach(MIMEText(html_body, 'html'))

    # Connect to the SMTP server and send the email
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(message)
        return "Email sent successfully"
    except Exception as e:
        print(f"Failed to send email: {e}")
        raise
