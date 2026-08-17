"""
Pydantic schemas dùng cho request / response của API MedCare.
"""
from enum import Enum

from pydantic import BaseModel, Field


class Role(str, Enum):
    DOCTOR = "doctor"
    PHARMACIST = "pharmacist"


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    role: Role


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # số giây token còn hạn
    role: Role


class MessageResponse(BaseModel):
    message: str


class PrescriptionRequest(BaseModel):
    patient_name: str = Field(..., min_length=1, max_length=100)
    medicine: str = Field(..., min_length=1, max_length=200)
    dosage: str = Field(..., min_length=1, max_length=200)


class PrescriptionResponse(BaseModel):
    id: int
    patient_name: str
    medicine: str
    dosage: str
    created_by: str  # username của bác sĩ đã tạo đơn
