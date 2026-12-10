import sqlite3
from pathlib import Path

# Define the database file location
DATABASE_PATH = Path(__file__).resolve().parents[2] / "visiontext.db"

def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)
    return connection

def create_images_table():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
                CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL UNIQUE,
                image_format TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                size_bytes INTEGER NOT NULL,
                sha256_hash TEXT NOT NULL UNIQUE,
                uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
    connection.commit()
    connection.close()


def insert_image_record(
        original_filename,
        stored_filename,
        image_format,
        width,
        height,
        size_bytes,
        sha256_hash
):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
        INSERT INTO images (
            original_filename,
            stored_filename,
            image_format,
            width,
            height,
            size_bytes, 
            sha256_hash
        )
        VALUES(?, ?, ?, ?, ?, ?, ?)
        """,(
            original_filename,
            stored_filename,
            image_format,
            width,
            height,
            size_bytes,
            sha256_hash
        )
        )

        connection.commit()

        return cursor.lastrowid
    
    finally:
        connection.close()


def get_all_images():

    connection = get_connection()

    try:

        cursor = connection.cursor()
        cursor.execute("""
            SELECT
                id,
                original_filename,
                stored_filename,
                image_format,
                width,
                height,
                size_bytes, 
                sha256_hash,
                uploaded_at
            FROM images
            ORDER BY id DESC
            """)

        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
        images = [
            dict(zip(columns, row))
            for row in rows
        ]
        return images

    finally:
        connection.close()



def create_users_table():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE COLLATE NOCASE,
                phone TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                is_verified INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CHECK (email IS NOT NULL OR phone IS NOT NULL)
            )
        """)

        connection.commit()

    finally:
        connection.close()

def create_user(full_name, email, phone, password_hash):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users (
                full_name,
                email,
                phone,
                password_hash
            )
            VALUES (?, ?, ?, ?)
        """, (
            full_name,
            email,
            phone,
            password_hash
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()

def get_user_by_email_or_phone(identifier):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
        SELECT
            id,
            full_name,
            email,
            phone,
            password_hash,
            is_verified
        FROM users
        where email = ? COLLATE NOCASE
        OR phone = ?
        Limit 1 
    """, (identifier, identifier))
        row =  cursor.fetchone()
        if row is None:
            return None

        columns = [column[0] for column in cursor.description]

        return dict(zip(columns, row))

    finally:
        connection.close()


def create_otp_table():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS otp_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                identifier TEXT NOT NULL,
                otp_hash TEXT NOT NULL,
                purpose TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                consumed_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()

def save_otp(user_id, identifier, otp_hash, purpose, expires_at):
    connection = get_connection()

    try:

        cursor = connection.cursor()

        # Invalidate any previous unused OTP for this purpose

        cursor.execute("""
            UPDATE otp_verifications
            SET consumed_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            AND purpose = ?
            AND consumed_at IS NULL
        """, (user_id, purpose))

        # store the new OTP hash
        cursor.execute("""
            INSERT INTO otp_verifications (
            user_id, identifier,
            otp_hash,
            purpose,
            expires_at
            )
            VALUES (?, ?, ?, ?, ?)
        """,(
         user_id,
         identifier,
         otp_hash,
         purpose,
         expires_at
        ))

        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()

def get_latest_otp(user_id, purpose):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT 
            id, 
            user_id,
            identifier,
            otp_hash,
            purpose,
            expires_at,
            attempts,
            consumed_at,
            created_at
            FROM otp_verifications
            WHERE user_id = ?
            AND purpose = ?
            AND consumed_at IS NULL
            ORDER BY id DESC
            LIMIT 1
        """, (user_id, purpose))

        row = cursor.fetchone()

        if row is None:
            return None
        
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))

    finally:
        connection.close()

def increment_otp_attempts(otp_id):
    connection = get_connection()
    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE otp_verifications
            SET attempts = attempts + 1
            WHERE id = ?
                AND consumed_at is NULL 
        """, (otp_id,))

        connection.commit()
    finally:
        connection.close()

def consume_otp(otp_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE otp_verifications
            SET consumed_at = CURRENT_TIMESTAMP
            WHERE id = ?
             AND consumed_at IS NULL
        """, (otp_id,))
        connection.commit()

    finally:
        connection.close()
        


def initialize_database():
    create_images_table()
    create_users_table()
    create_otp_table()