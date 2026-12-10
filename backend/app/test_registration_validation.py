from backend.app.routes import RegisterRequest
from pydantic import ValidationError

# Test 1: Matching passwords
data = {
    "full_name": "Test User",
    "email": "test@example.com",
    "password": "TestPass123",
    "confirm_password": "TestPass123"
}

try:
    user = RegisterRequest(**data)
    print("Matching passwords: Passed")
except ValidationError:
    print("Matching passwords: Failed")


# Test 2: Mismatching passwords
data["confirm_password"] = "Different123"

try:
    RegisterRequest(**data)
    print("Mismatching passwords: Failed")
except ValidationError:
    print("Mismatching passwords: Rejected successfully")
    