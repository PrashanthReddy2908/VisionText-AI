from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, model_validator
from typing import Optional
from datetime import datetime, timezone
import sqlite3
import hashlib
import httpx

from .database import( 
    create_user,
    DATABASE_PATH,
    insert_image_record,
    get_all_images,
    get_user_by_email_or_phone,
    get_latest_otp,
    increment_otp_attempts,
    consume_otp,
    save_otp,
    )
from .auth_service import (
    hash_password, 
    verify_password,
    verify_otp,
    generate_otp,
    hash_otp,
    get_otp_expiry,
    )
from .config import (
    APP_NAME,
    MAX_UPLOAD_SIZE_BYTES,
    ALLOWED_IMAGE_FORMATS
)
from .image_service import validate_image, save_image, find_duplicate_image
from .email_service import send_otp_email, send_welcome_email
from .ai_service import analyze_uploaded_image

router = APIRouter()

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, min_length=10, max_length=15)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_contact(self):
        if not self.email and not self.phone:
            raise ValueError(
                "Provide an email address or phone number."
            )

        if self.password != self.confirm_password:
            raise ValueError(
                "Password and confirm password do not match."
            )

        return self


class ForgotPasswordRequest(BaseModel):
    identifier: EmailStr


class ResetPasswordRequest(BaseModel):
    identifier: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_passwords(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        return self
class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

class verifyOTPRequest(BaseModel):
    user_id: int = Field(gt=0)
    otp: str = Field(pattern=r"^\d{6}$")

class ResendOTPRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)

@router.get("/")
def home():
    return {
        "messages": f" wellcome to {APP_NAME}!",
        "status": "Application is running"
    }

@router.get("/health")
def Health_check():
    return {
        "messages": "Healthy",
        "status": APP_NAME,
    }
@router.post("/upload-image")
async def upload_image(file: UploadFile = File()):

    # check content type
    if file.content_type not in ALLOWED_IMAGE_FORMATS.values():
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WEBP images are allowed"
        )
    # read maximum allowed size plus one byte
    contents = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)
    await file.close()

    # check empty file
    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Upload file is empty"
        )
  
    # check file size
    if len(contents) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Image size must not exceed 5 MB"
        )

    try:
        # valid image
        image_details = validate_image(contents, file.content_type)

        # check for duplicate image
        duplicate_filename = find_duplicate_image(contents)

        if duplicate_filename:
            raise HTTPException(
                status_code =409,
                detail = {
                    "message": "This image is already exists",
                    "is_duplicate": True,
                    "existing_filename": duplicate_filename
                }
            )
        # calculate SHA-256 hash
        image_hash = hashlib.sha256(contents).hexdigest()

        # save image
        stored_filename = save_image(
            contents,
            image_details["format"]
        )

        # save image metadata inSQLite
        image_id = insert_image_record(
            original_filename = file.filename or "upload_image",
            stored_filename = stored_filename,
            image_format = image_details["format"],
            width = image_details["width"],
            height = image_details["height"],
            size_bytes = len(contents),
            sha256_hash = image_hash

        )

    except ValueError as error:
        raise HTTPException(
            status_code = 400,
            detail=str(error)
        )
    return {
        "message": "Image uploaded successfully",
        "image_id" : image_id,
        "original_filename": file.filename,
        "stored_filename": stored_filename,
        "format": image_details["format"],
        "width": image_details["width"],
        "height": image_details["height"],
        "size_bytes": len(contents)
    }

@router.get("/images")
def list_images():

    images = get_all_images()

    for image in images:
        image["image_url"] = (
            f"http://127.0.0.1:8000/uploads/{image['stored_filename']}"
        )

    return {
        "total_images": len(images),
        "images": images
    }


@router.post("/auth/register", status_code=201)
async def register_user(user: RegisterRequest):

    # Email registration is enabled while Gmail delivery is pending.
    if not user.email:
        raise HTTPException(
            status_code=501,
            detail="Phone registration will be available after SMS integration."
        )

    email = str(user.email).strip().lower()

    # Check whether the email already exists.
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = ? COLLATE NOCASE",
            (email,)
        )

        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists."
            )

    finally:
        connection.close()

    # Hash the password.
    secured_password = hash_password(user.password)

    try:
        # Create the user.
        user_id = create_user(
            full_name=user.full_name.strip(),
            email=email,
            phone=None,
            password_hash=secured_password
        )

        # Generate and hash the registration OTP.
        otp = generate_otp()
        otp_hash = hash_otp(otp)

        # Save the OTP hash and expiry.
        save_otp(
            user_id=user_id,
            identifier=email,
            otp_hash=otp_hash,
            purpose="registration",
            expires_at=get_otp_expiry()
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    # Attempt actual email delivery
    try:
        await send_otp_email(email, otp)

        delivery_status = "sent"
        message = "Registration successful. OTP sent to your email."

    except Exception:
        delivery_status = "failed"
        message = (
            "Registration successful, but email delivery failed. "
            "A new OTP delivery attempt is required."
        )


    return {
        "message": message,
        "user_id": user_id,
        "verification_required": True,
        "email": email,
        "otp_delivery": delivery_status
    }

@router.post("/auth/login")
def login_user(credentials: LoginRequest, request: Request):

    identifier = credentials.identifier.strip()

    # Nrmalize email addresses
    if "@" in identifier:
        identifier = identifier.lower()

    # find the user
    user = get_user_by_email_or_phone(identifier)

    # check whether the user exists and password is correct
    if user is None or not verify_password(
        credentials.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code = 401,
            detail = "Invalid email/phone number or password."
        )
    # check otp verification status
    if not user["is_verified"]:
        raise HTTPException(
            status_code=403,
            detail = "please verify your email or phone number before logging in."
        )

    # Create the signed login session
    request.session.clear()
    request.session["user_id"] = user["id"]
    
    return {
        "messages": "Credentials verified successfully.",
        "User_id": user["id"],
        "full_name": user["full_name"],
        "authenticated": True
    }


@router.get("/auth/me")
def get_current_user(request: Request):

    # Check whether a user is logged in
    user_id = request.session.get("user_id")

    if user_id is None:
        return {
            "authenticated": False
        }

    # Retrieve the logged-in user's information
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, full_name, email
            FROM users
            WHERE id = ?
        """, (user_id,))

        user = cursor.fetchone()

    finally:
        connection.close()

    if user is None:
        request.session.clear()

        return {
            "authenticated": False
        }

    return {
        "authenticated": True,
        "user": {
            "id": user[0],
            "full_name": user[1],
            "email": user[2]
        }
    }

@router.post("/auth/verify-otp")
async def verify_user_otp(request: verifyOTPRequest):

    # retrieve the latest unused registration OTP
    otp_record = get_latest_otp(
        request.user_id,
        "registration"
    )

    if otp_record is None:
        raise HTTPException(
            status_code=400,
            detail = "No active verification code found."
        )

    # check maximum verification attempts.

    if otp_record["attempts"] >= 5:
        raise HTTPException(
            status_code=429,
            detail = "Too many incorrect attempts. request a new OTP."
        )

    try:
        expiry_time =datetime.fromisoformat(
            otp_record["expires_at"]
        )
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail= "Invalid OTP expiration record."
        )
    if expiry_time.tzinfo is None:
        expiry_time = expiry_time.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) >= expiry_time:
        consume_otp(otp_record["id"])
        raise HTTPException(
            status_code=410,
            detail="verification code has expired."
        )

    # verify submitted OTP.
    if not verify_otp(
        request.otp,
        otp_record["otp_hash"]
    ):
        increment_otp_attempts(otp_record["id"])
        raise HTTPException(
            status_code=400,
            detail = "Invalid verification code."
        )
    # # Mark OTP as consumed
    # consume_otp(otp_record["id"])

    # Mark user account as verified
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()
        
        cursor.execute("""
        SELECT full_name, email
        FROM users
        WHERE id = ?
    """, (request.user_id,))

        user_record = cursor.fetchone()

        if user_record is None:
            raise HTTPException(
                status_code=404,
                detail="User account not found."
            )

        full_name = user_record[0]
        user_email = user_record[1]

        cursor.execute("""
            UPDATE users
            SET is_verified = 1
            WHERE id = ?
        """, (request.user_id,))

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=404,
                detail="User account not found."
            )
        cursor.execute("""
            UPDATE otp_verifications
            SET consumed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND consumed_at IS NULL
        """, (otp_record["id"],))

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=400,
                detail="Verification code is no longer active."
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


    # Send welcome email after successful account verification
    welcome_email_sent = True

    try:
        await send_welcome_email(
            user_email,
            full_name
        )

    except Exception:
        welcome_email_sent = False
    return {
        "message": "Account verified successfully.",
        "user_id": request.user_id,
        "verified": True,
        "welcome_email_sent": welcome_email_sent
    }

@router.post("/auth/resend-otp")
async def resend_otp(request: ResendOTPRequest):
    identifier = request.identifier.strip()

    if "@" in identifier:
        identifier = identifier.lower()


    # Find the exisitng account
    user = get_user_by_email_or_phone(identifier)

    # Donot reveal wether an account exists
    if (
        user is None
        or user["is_verified"]
        or not user["email"]
    ):
        return {
            "message": (
                "if an eligible unverified account exists, "
                "a new verification code will be sent."
            )
        }
    
    # generate a new otp
    otp = generate_otp()

    # Hash the otp before saving it
    otp_hash = hash_otp(otp)

    # generate its expiration time
    expires_at = get_otp_expiry()

    # save the new otp and invalidate the previous active otp.
    otp_id = save_otp(
        user["id"],
        user["email"],
        otp_hash,
        "registration",
        expires_at
    )

    # send the OTP through Gmail

    try:
        await send_otp_email(user["email"], otp)

    except Exception:

        # Invalidate the otp if email delivary fails
        consume_otp(otp_id)

        raise HTTPException(
            status_code = 503,
            detail = "unable to send the verification email. please try again."
        )
    return {
        "message": "A new verification code has been sent to your registered email.",
        "Otp_delivery": "sent"
    }

@router.post("/auth/forgot-password/")
async def forgot_password(request: ForgotPasswordRequest):

    email = str(request.identifier).strip().lower()

    user = get_user_by_email_or_phone(email)

    # Return a genric response to avoid revealing registered accounts
    generic_response = {
        "message": (
            "if an eligible account exists, "
            "a password reset code will be sent."
        )
    }

    if user is None or not user["is_verified"]:
        return generic_response
    # Generate a password-reset OTP
    otp = generate_otp()
    otp_hash = hash_otp(otp)
    expires_at = get_otp_expiry()

    # save OTP with a separate purpose
    otp_id = save_otp(
        user_id = user["id"],
        identifier = email,
        otp_hash = otp_hash,
        purpose = "password_reset",
        expires_at = expires_at
    )
    try:
        await send_otp_email(email, otp)

    except Exception:
        consume_otp(otp_id)


        raise HTTPException(
            status_code=503,
            detail="Unable to send password reset email. Please try again."
        )
    return {
        "message":"Password reset code sent successfully.",
        "otp_delivery":"sent"
    }

@router.post("/auth/reset-password/")
async def reset_password(request: ResetPasswordRequest):
    
    email = str(request.identifier).strip().lower()

    user = get_user_by_email_or_phone(email)

    if user is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid password reset request."
        )

    # Retrieve the latest active password-reset otp.
    otp_record = get_latest_otp(
        user["id"],
        "password_reset"
    )

    if otp_record is None:
        raise HTTPException(
            status_code=400,
            detail = "No active password reset code found."
        )

    if otp_record["attempts"] >= 5:
        raise HTTPException(
            status_code = 429,
            detail = "Too many incorrect attempts. Request a new code."
        )

    # check OTP expiration
    try:
        expiry_time = datetime.fromisoformat(
            otp_record["expires_at"]
        )
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Invalid OTP expiration record."
        )
    if expiry_time.tzinfo is None:
        expiry_time = expiry_time.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) >= expiry_time:
        consume_otp(otp_record["id"])

        raise HTTPException(
            status_code=410,
            detail = "Password reset code has expired."
        )

    # verify OTP
    if not verify_otp(
        request.otp,
        otp_record["otp_hash"]
    ):
        increment_otp_attempts(otp_record["id"])
        raise HTTPException(
            status_code=400,
            detail = "Invalid verification code."
        )
    # Hash the new password
    new_password_hash = hash_password(
        request.new_password
    )

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (new_password_hash, user["id"]))

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=404,
                detail="User account not found."
            )

        # consume OTP in the same transaction.
        cursor.execute("""
                UPDATE otp_verifications
                SET consumed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND consumed_at IS NULL
                """,(otp_record["id"],))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return {
        "message": "Password updated successfully. You can now log in.",
        "password_updated": True
    }


@router.post("/analyze-image")
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    provider: str = "ollama",
    prompt: str | None = None,
):
    contents = await file.read()

    try:
        image_info = validate_image(contents, file.content_type or "")

        result = await analyze_uploaded_image(
        image_bytes=contents,
        content_type=file.content_type or "",
        prompt=prompt,
        provider=provider,
        )

        return {
            "success": True,
            "filename": file.filename,
            "image_info": image_info,
            "result": result,
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except httpx.RequestError as error:
        print("IMAGE ANALYSIS PROVIDER CONNECTION ERROR:", repr(error))
        if provider.strip().lower() == "ollama":
            detail = (
                "Ollama is unavailable at localhost:11434. Install and start "
                "Ollama, then pull the qwen2.5vl:3b model, or select a "
                "configured OpenAI or Claude provider."
            )
        else:
            detail = "The selected AI provider could not be reached."
        raise HTTPException(status_code=503, detail=detail) from error

    except RuntimeError as error:
        if "API_KEY is not configured." in str(error):
            provider_keys = {
                "openai": "OPENAI_API_KEY",
                "claude": "ANTHROPIC_API_KEY",
            }
            required_key = provider_keys.get(provider.strip().lower())
            if required_key:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        f"The {provider.strip()} provider is not configured. "
                        f"Set {required_key} in the project .env file and "
                        "restart the API."
                    ),
                ) from error

        print("IMAGE ANALYSIS ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Image analysis failed. Check the server terminal.",
        ) from error

    except Exception as error:
        print("IMAGE ANALYSIS ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Image analysis failed. Check the server terminal.",
        )
