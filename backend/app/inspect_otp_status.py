import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DATABASE_PATH = Path(__file__).resolve().parents[2] / "visiontext.db"

connection = sqlite3.connect(DATABASE_PATH)
connection.row_factory = sqlite3.Row

try:
    print("CURRENT UTC TIME:")
    print(datetime.now(timezone.utc).isoformat())

    print("\nREGISTERED USERS:")

    users = connection.execute("""
        SELECT id, full_name, email, is_verified
        FROM users
        ORDER BY id DESC
    """).fetchall()

    for user in users:
        print(dict(user))

    print("\nLATEST OTP RECORDS:")

    records = connection.execute("""
        SELECT id, user_id, purpose, expires_at,
               attempts, consumed_at, created_at
        FROM otp_verifications
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    for record in records:
        print(dict(record))

finally:
    connection.close()