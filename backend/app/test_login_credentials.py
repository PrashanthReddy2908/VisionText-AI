from getpass import getpass

from backend.app.database import get_user_by_email_or_phone
from backend.app.auth_service import verify_password

identifier = input("Enter your registered email or phone: ").strip()

if "@" in identifier:
    identifier = identifier.lower()

password = getpass("Enter your registration password: ")

user = get_user_by_email_or_phone(identifier)

if user is None:
    print("RESULT: User account not found.")

else:
    print("RESULT: User account found.")
    print("User ID:", user["id"])

    password_valid = verify_password(
        password,
        user["password_hash"]
    )

    print("Password matches:", password_valid)
    print("Account verified:", bool(user["is_verified"]))