import secrets
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash

# Initialize secure password hashing 
password_hasher = PasswordHash.recommended()

def hash_password(password: str) -> str:
    """convert a plain password into a secure hash."""
    return password_hasher.hash(password)

def verify_password(password:str, password_hash: str) -> bool:
    """verify a password against its stored hash."""
    return password_hasher.verify(password, password_hash)
# OTP generation
def generate_otp() -> str:
    """Generate a cryptographically secure 6-digit OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


# OTP hashing
def hash_otp(otp: str) -> str:
    """Securely hash an OTP before database storage."""
    return password_hasher.hash(otp)


# OTP verification
def verify_otp(otp: str, otp_hash: str) -> bool:
    """Verify an OTP against its stored hash."""
    return password_hasher.verify(otp, otp_hash)


# OTP expiration
def get_otp_expiry() -> str:
    """Return an expiry timestamp 5 minutes from now in UTC."""
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    return expiry.isoformat()
