from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# ==================================
# 1. USER REGISTRATION
# ==================================

class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


# ==================================
# 2. USER LOGIN
# ==================================

class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ==================================
# 3. USER RESPONSE
# ==================================

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


# ==================================
# 4. TOKEN RESPONSE
# ==================================

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ==================================
# 5. TOKEN DATA
# ==================================

class TokenData(BaseModel):
    user_id: int