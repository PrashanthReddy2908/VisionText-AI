import os
import ssl
from email.message import EmailMessage

from aiosmtplib import SMTP
from dotenv import load_dotenv


# Load environment variables
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../..")
)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


async def send_email(
    recipient_email: str,
    subject: str,
    body: str
):
    """Send an email using the configured SMTP server."""

    smtp_host = os.getenv("SMTP_SERVER")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    sender_name = os.getenv("SMTP_SENDER_NAME", "VisionText AI")

    if not all([smtp_host, smtp_username, smtp_password]):
        raise RuntimeError("Email SMTP configuration is incomplete.")

    if smtp_port not in (465, 587):
        raise RuntimeError("Unsupported Gmail SMTP port.")

    message = EmailMessage()

    message["From"] = f"{sender_name} <{smtp_username}>"
    message["To"] = recipient_email
    message["Subject"] = subject

    message.set_content(body)

    tls_context = ssl.create_default_context()

    smtp = SMTP(
        hostname=smtp_host,
        port=smtp_port,
        use_tls=(smtp_port == 465),
        start_tls=(smtp_port == 587),
        tls_context=tls_context
    )

    await smtp.connect()

    try:
        await smtp.login(smtp_username, smtp_password)
        await smtp.send_message(message)

    finally:
        if smtp.is_connected:
            await smtp.quit()


async def send_otp_email(recipient_email: str, otp: str):

    subject = "Your VisionText AI verification code"

    body = f"""Hello,

Your VisionText AI verification code is:

{otp}

This code expires in 5 minutes.

If you did not request this code, please ignore this email.

VisionText AI Team
"""

    await send_email(
        recipient_email,
        subject,
        body
    )


async def send_welcome_email(
    recipient_email: str,
    full_name: str
):

    subject = "Welcome to VisionText AI!"

    body = f"""Dear {full_name},

Welcome to VisionText AI!

Your email address has been successfully verified,
and your account registration is complete.

We're excited to have you on board. You can now upload
images, extract text, and generate meaningful AI-powered
insights from your images.

Thank you for joining us!

Best regards,
The VisionText AI Team
"""

    await send_email(
        recipient_email,
        subject,
        body
    )
