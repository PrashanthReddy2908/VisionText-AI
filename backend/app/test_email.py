
import os
import ssl
import smtplib
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=True)

username = os.getenv("SMTP_USERNAME")
password = os.getenv("SMTP_PASSWORD")

if not username or not password:
    raise RuntimeError("SMTP credentials are missing.")

try:
    context = ssl.create_default_context()

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        context=context,
        timeout=20
    ) as server:

        
        server.login(username, password)

    print("Gmail SSL authentication successful!")

except Exception as error:
    print("SMTP SSL test failed:", type(error).__name__)
    print("Details:", str(error))
