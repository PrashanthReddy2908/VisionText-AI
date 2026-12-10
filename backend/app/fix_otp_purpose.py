import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parents[2] / "visiontext.db"

connection = sqlite3.connect(DATABASE_PATH)

try:
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE otp_verifications
        SET purpose = ?
        WHERE purpose = ?
        AND consumed_at IS NULL
    """, ("registration", "registartion"))

    connection.commit()

    print("Corrected OTP records:", cursor.rowcount)

finally:
    connection.close()