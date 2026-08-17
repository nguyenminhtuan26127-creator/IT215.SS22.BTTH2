"""
MedCare - Hệ thống xác thực Bác sĩ & Cấp quyền ký Đơn thuốc điện tử
Chạy thử:
    uvicorn main:app --reload
Sau đó mở http://127.0.0.1:8000/docs để test bằng Swagger UI.
"""
import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import prescription_db, user_db
from jwt_handler import create_access_token, decode_access_token
from password_hasher import hash_password, verify_password
from schemas import (
    LoginRequest,
    MessageResponse,
    PrescriptionRequest,
    PrescriptionResponse,
    RegisterRequest,
    Role,
    TokenResponse,
)

app = FastAPI(
    title="MedCare E-Prescription Auth Service",
    description=(
        "Xác thực nhân viên y tế (bcrypt) + cấp quyền ký đơn thuốc điện tử "
        "bằng JWT có role-based claims (doctor / pharmacist)."
    ),
    version="1.0.0",
)

bearer_scheme = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Phần 1: Đăng ký tài khoản nhân viên y tế
# ---------------------------------------------------------------------------
@app.post(
    "/api/v1/medical/register",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest):
    if user_db.user_exists(payload.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    hashed = hash_password(payload.password)
    user_db.create_user(payload.username, hashed, payload.role.value)

    return MessageResponse(
        message=f"User '{payload.username}' ({payload.role.value}) registered successfully"
    )


# ---------------------------------------------------------------------------
# Phần 2 + 3: Đăng nhập -> xác thực mật khẩu -> cấp JWT kèm role
# ---------------------------------------------------------------------------
@app.post("/api/v1/medical/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = user_db.get_user(payload.username)

    # Thông báo lỗi CHUNG CHUNG dù username không tồn tại hay password sai,
    # để tránh lộ thông tin (username enumeration).
    invalid_credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Thông tin đăng nhập không chính xác",
    )

    if user is None:
        raise invalid_credentials_error

    if not verify_password(payload.password, user["hashed_password"]):
        raise invalid_credentials_error

    token, expires_in = create_access_token(
        subject=user["username"], role=user["role"]
    )
    return TokenResponse(
        access_token=token, expires_in=expires_in, role=Role(user["role"])
    )


# ---------------------------------------------------------------------------
# Phần 4: Protected routes - kiểm tra JWT + phân quyền theo role
# ---------------------------------------------------------------------------
class CurrentUser:
    def __init__(self, username: str, role: str):
        self.username = username
        self.role = role


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """
    Dependency dùng chung cho mọi route cần bảo vệ:
      - Đọc header Authorization: Bearer <token>
      - Giải mã + xác thực chữ ký + kiểm tra hạn dùng (exp)
      - Trả về username + role lấy từ claims của token
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError:
        # Bao gồm cả trường hợp chữ ký bị giả mạo/sửa đổi
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    username = payload.get("sub")
    role = payload.get("role")
    if username is None or role is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    return CurrentUser(username=username, role=role)


def require_role(*allowed_roles: Role):
    """
    Factory tạo dependency kiểm tra role. Dùng như sau:
        current_user: CurrentUser = Depends(require_role(Role.DOCTOR))
    """

    def checker(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if current_user.role not in {r.value for r in allowed_roles}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Không đủ quyền hạn để thực hiện thao tác này",
            )
        return current_user

    return checker


# --- Endpoint 1: Tạo đơn thuốc - chỉ "doctor" ---
@app.post(
    "/api/v1/prescriptions",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_prescription(
    payload: PrescriptionRequest,
    current_user: CurrentUser = Depends(require_role(Role.DOCTOR)),
):
    prescription = prescription_db.create_prescription(
        patient_name=payload.patient_name,
        medicine=payload.medicine,
        dosage=payload.dosage,
        created_by=current_user.username,
    )
    return PrescriptionResponse(**prescription)


# --- Endpoint 2: Xem đơn thuốc để bốc thuốc - "doctor" và "pharmacist" ---
@app.get("/api/v1/prescriptions/view", response_model=list[PrescriptionResponse])
def view_prescriptions(
    current_user: CurrentUser = Depends(
        require_role(Role.DOCTOR, Role.PHARMACIST)
    ),
):
    prescriptions = prescription_db.list_prescriptions()
    return [PrescriptionResponse(**p) for p in prescriptions]
